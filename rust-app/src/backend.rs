use std::{
    collections::HashSet,
    env, fs,
    io::{BufRead, BufReader, Read},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant},
};

pub const WHITE: &str = "#fdfcfc";
pub const RED: &str = "#ff3b30";
pub const GREEN: &str = "#30d158";
pub type Log<'a> = &'a mut dyn FnMut(&'static str, String);

pub struct Job {
    pub queries: Vec<String>,
    pub output: PathBuf,
    pub archive: bool,
}

fn home() -> Option<PathBuf> {
    env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" }).map(PathBuf::from)
}

pub fn expand(text: &str) -> PathBuf {
    if text == "~" {
        return home().unwrap_or_else(|| PathBuf::from(text));
    }
    if let Some(tail) = text.strip_prefix("~/").or_else(|| {
        if cfg!(windows) {
            text.strip_prefix("~\\")
        } else {
            None
        }
    }) {
        return home()
            .map(|p| p.join(tail))
            .unwrap_or_else(|| PathBuf::from(text));
    }
    PathBuf::from(text)
}

pub fn queries(text: &str, links: bool) -> Vec<String> {
    text.lines()
        .map(str::trim)
        .filter(|s| !s.is_empty() && (links || !s.starts_with('#')))
        .map(|s| {
            if !links {
                for separator in [';', '|', ','] {
                    if s.contains(separator) {
                        return s
                            .split(separator)
                            .map(str::trim)
                            .filter(|p| !p.is_empty())
                            .collect::<Vec<_>>()
                            .join(" - ");
                    }
                }
            }
            s.to_owned()
        })
        .filter(|s| !s.is_empty())
        .collect()
}

pub fn prepare(
    mode: &str,
    text: &str,
    input: &str,
    output: &str,
    archive: bool,
) -> Result<Job, String> {
    let links = mode == "links";
    let mut list = queries(text, links);
    if !links && list.is_empty() {
        let path = expand(input);
        let file = fs::read_to_string(&path).map_err(|e| {
            if e.kind() == std::io::ErrorKind::NotFound {
                format!("file non trovato: {}", path.display())
            } else {
                format!("{}: {e}", path.display())
            }
        })?;
        list = queries(&file, false);
    }
    if list.is_empty() {
        return Err("niente brani.".into());
    }
    Ok(Job {
        queries: list,
        output: if output.is_empty() {
            PathBuf::from(".")
        } else {
            expand(output)
        },
        archive,
    })
}

pub fn app_dir() -> PathBuf {
    env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(Path::to_owned))
        .unwrap_or_else(|| PathBuf::from("."))
}

fn exe_name(name: &str) -> String {
    if cfg!(windows) {
        format!("{name}.exe")
    } else {
        name.to_owned()
    }
}

pub fn command(exe: &Path) -> Command {
    let mut command = Command::new(exe);
    command.stdin(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    command
}

fn dirs(path: &Path) -> Vec<PathBuf> {
    let mut list: Vec<_> = fs::read_dir(path)
        .into_iter()
        .flatten()
        .filter_map(Result::ok)
        .filter(|e| e.path().is_dir())
        .map(|e| e.path())
        .collect();
    list.sort_unstable_by_key(|p| {
        std::cmp::Reverse(
            p.file_name()
                .unwrap_or_default()
                .to_string_lossy()
                .to_lowercase(),
        )
    });
    list
}

fn candidates(name: &str, setting: &str, winget: bool) -> Vec<PathBuf> {
    let name = exe_name(name);
    let mut paths = Vec::new();
    if let Ok(p) = env::var(setting) {
        let p = expand(&p);
        paths.push(if p.is_dir() || (!p.is_file() && p.extension().is_none()) {
            p.join(&name)
        } else {
            p
        });
    }
    let dir = app_dir();
    paths.extend([dir.join(&name), dir.join("bin").join(&name)]);
    if let Some(path) = env::var_os("PATH") {
        paths.extend(
            env::split_paths(&path)
                .filter(|p| p.is_absolute())
                .map(|p| p.join(&name)),
        );
    }
    if cfg!(windows)
        && winget
        && let Some(local) = env::var_os("LOCALAPPDATA")
    {
        let base = PathBuf::from(local).join("Microsoft/WinGet/Packages");
        for package in dirs(&base).into_iter().filter(|p| {
            p.file_name()
                .unwrap_or_default()
                .to_string_lossy()
                .starts_with("Gyan.FFmpeg_")
        }) {
            for build in dirs(&package) {
                paths.push(build.join("bin").join(&name));
            }
        }
    }
    let mut seen = HashSet::new();
    paths
        .into_iter()
        .filter(|p| p.is_file())
        .filter_map(|p| {
            let absolute = if p.is_absolute() {
                p
            } else {
                env::current_dir().ok()?.join(p)
            };
            let key = absolute.to_string_lossy();
            seen.insert(if cfg!(windows) {
                key.to_lowercase()
            } else {
                key.into_owned()
            })
            .then_some(absolute)
        })
        .collect()
}

fn probe(executable: &Path, arg: &str) -> Option<String> {
    let mut child = command(executable)
        .arg(arg)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .ok()?;
    let out = child.stdout.take()?;
    let err = child.stderr.take()?;
    let read = |s: &mut dyn Read| {
        let mut bytes = Vec::new();
        s.take(256_000).read_to_end(&mut bytes).ok();
        bytes
    };
    let stdout = thread::spawn(move || read(&mut BufReader::new(out)));
    let stderr = thread::spawn(move || read(&mut BufReader::new(err)));
    let start = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(status)) => {
                let mut bytes = stdout.join().ok()?;
                bytes.extend(stderr.join().ok()?);
                return status
                    .success()
                    .then(|| String::from_utf8_lossy(&bytes).into_owned());
            }
            Ok(None) if start.elapsed() < Duration::from_secs(8) => {
                thread::sleep(Duration::from_millis(5))
            }
            _ => {
                let _ = child.kill();
                let _ = child.wait();
                return None;
            }
        }
    }
}

fn parse_version(output: &str) -> Option<[u32; 3]> {
    let first = output.find(|c: char| c.is_ascii_digit())?;
    let version = &output[first..];
    let mut result = [0; 3];
    for (part, slot) in version.split(['.', '-']).zip(&mut result) {
        let end = part
            .find(|c: char| !c.is_ascii_digit())
            .unwrap_or(part.len());
        *slot = part[..end].parse().ok()?;
        if end != part.len() {
            break;
        }
    }
    Some(result)
}

struct Tools {
    yt_dlp: PathBuf,
    ffmpeg: PathBuf,
    runtime: String,
    cookies: Option<PathBuf>,
    browser: Option<String>,
    address: String,
}

impl Tools {
    fn locate() -> Result<Self, String> {
        let yt_dlp = candidates("yt-dlp", "MP3_DOWNLOADER_YTDLP_PATH", false).into_iter().next()
            .ok_or("yt-dlp is missing. Put the official yt-dlp executable next to the app or add it to PATH.")?;
        let ffmpeg = candidates("ffmpeg", "MP3_DOWNLOADER_FFMPEG_PATH", true).into_iter().find(|p| probe(p, "-version").is_some())
            .ok_or("ffmpeg is missing, and it is required to convert audio to MP3. Install ffmpeg or set MP3_DOWNLOADER_FFMPEG_PATH.")?;
        let mut runtime = None;
        let configured = env::var("MP3_DOWNLOADER_JS_RUNTIME")
            .unwrap_or_default()
            .to_ascii_lowercase();
        let fallback = [configured.as_str(), "deno", "node", "quickjs"];
        let mut seen = HashSet::new();
        'runtime: for name in fallback.into_iter().filter(|n| seen.insert(*n)) {
            let (names, min, max): (&[&str], _, _) = match name {
                "deno" => (&["deno"], [2, 3, 0], None),
                "node" => (&["node"], [22, 0, 0], None),
                "quickjs" => (&["qjs", "quickjs"], [2023, 12, 9], None),
                "bun" => (&["bun"], [1, 2, 11], Some([1, 3, 14])),
                _ => continue,
            };
            for executable in names {
                for path in candidates(
                    executable,
                    &format!("MP3_DOWNLOADER_{}_PATH", name.to_uppercase()),
                    false,
                ) {
                    if let Some(version) = probe(&path, "--version")
                        && parse_version(&version)
                            .is_none_or(|v| v >= min && max.is_none_or(|m| v <= m))
                    {
                        runtime = Some(format!("{name}:{}", path.display()));
                        break 'runtime;
                    }
                }
            }
        }
        let runtime = runtime.ok_or("No supported JavaScript runtime was found. Install Deno 2.3+ or Node.js 22+, then reopen the terminal.")?;
        let cookies = env::var("MP3_DOWNLOADER_COOKIES_FILE")
            .ok()
            .map(|s| expand(&s))
            .into_iter()
            .chain([app_dir().join("cookies.txt"), PathBuf::from("cookies.txt")])
            .find(|p| p.is_file());
        Ok(Self {
            yt_dlp,
            ffmpeg,
            runtime,
            cookies,
            browser: env::var("MP3_DOWNLOADER_COOKIES_BROWSER")
                .ok()
                .filter(|s| !s.is_empty()),
            address: env::var("MP3_DOWNLOADER_SOURCE_ADDRESS").unwrap_or_else(|_| "0.0.0.0".into()),
        })
    }

    fn base(&self, impersonate: bool) -> Command {
        let mut cmd = command(&self.yt_dlp);
        cmd.args([
            "--ignore-config",
            "--no-playlist",
            "--no-warnings",
            "--quiet",
            "--no-colors",
            "--encoding",
            "utf-8",
            "--socket-timeout",
            "20",
            "--retries",
            "3",
            "--fragment-retries",
            "3",
            "--extractor-retries",
            "3",
            "--default-search",
            "ytsearch1",
            "--no-remote-components",
            "--no-js-runtimes",
            "--js-runtimes",
        ])
        .arg(&self.runtime)
        .arg("--source-address")
        .arg(&self.address);
        if let Some(path) = &self.cookies {
            cmd.arg("--cookies").arg(path);
        }
        if let Some(name) = &self.browser {
            cmd.arg("--cookies-from-browser").arg(name);
        }
        if impersonate {
            cmd.args(["--impersonate", "chrome"]);
        }
        cmd
    }
}

fn url(value: &str) -> bool {
    value.split_once("://").is_some_and(|(scheme, _)| {
        scheme
            .as_bytes()
            .first()
            .is_some_and(u8::is_ascii_alphabetic)
            && scheme
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'+' | b'.' | b'-'))
    })
}

fn replace_ci(query: &str, pattern: &str, replacement: &str, word: bool) -> String {
    let lowercase = query.to_ascii_lowercase();
    let mut output = String::new();
    let mut end = 0;
    for (index, _) in lowercase.match_indices(pattern) {
        let next = index + pattern.len();
        if word {
            let is_word = |c: char| c.is_alphanumeric() || c == '_';
            if query[..index].chars().next_back().is_some_and(is_word)
                || query[next..].chars().next().is_some_and(is_word)
            {
                continue;
            }
        }
        output.push_str(&query[end..index]);
        output.push_str(replacement);
        end = next;
    }
    output.push_str(&query[end..]);
    output
}

fn variants(query: &str) -> Vec<String> {
    let mut list = vec![query.to_owned()];
    if query.to_ascii_lowercase().contains("thasupreme") {
        list.extend(["thasup", "tha supreme"].map(|s| replace_ci(query, "thasupreme", s, false)));
    }
    if replace_ci(query, "fuck ex", "fuck 3x", true) != query {
        let more = list
            .iter()
            .map(|s| replace_ci(s, "fuck ex", "fuck 3x", true))
            .collect::<Vec<_>>();
        list.extend(more);
        list.extend([
            "thasup fuck ex lyrics".to_owned(),
            "fuck ex tha supreme lyrics".to_owned(),
        ]);
    }
    let mut seen = HashSet::new();
    list.retain(|s| seen.insert(s.clone()));
    list
}

fn in_error(s: &str, keys: &[&str]) -> bool {
    let s = s.to_lowercase();
    keys.iter().any(|key| s.contains(key))
}

fn classify(error: &str) -> (&'static str, String) {
    if in_error(error, &["sign in to confirm your age"]) {
        return (
            "AUTH ERROR",
            "video con limite eta/login. esporta cookies.txt e mettilo accanto all'app.".into(),
        );
    }
    let detail = error
        .lines()
        .find(|line| !line.trim().is_empty())
        .unwrap_or("errore sconosciuto")
        .trim()
        .chars()
        .take(240)
        .collect();
    for (kind, keys) in [
        (
            "JAVASCRIPT RUNTIME ERROR",
            &[
                "javascript runtime",
                "js runtime",
                "jsc",
                "ejs",
                "node",
                "deno",
                "quickjs",
                "n challenge",
                "signature",
            ][..],
        ),
        (
            "FFMPEG ERROR",
            &[
                "ffmpeg",
                "ffprobe",
                "postprocess",
                "post-process",
                "unable to convert",
            ],
        ),
        (
            "CONNECTION ERROR",
            &[
                "urlopen",
                "connection",
                "timeout",
                "network",
                "socket",
                "ssl",
                "failed to connect",
                "failed to resolve",
                "getaddrinfo",
                "dns",
                "temporarily unavailable",
            ],
        ),
        (
            "AUTH ERROR",
            &[
                "sign in",
                "login",
                "cookies",
                "not a bot",
                "captcha",
                "dpapi",
            ],
        ),
        (
            "ACCESS ERROR",
            &["http error 403", "403 forbidden", "forbidden"],
        ),
        (
            "API ERROR",
            &["quota", "rate limit", "too many requests", "429"],
        ),
        (
            "NO RESULT",
            &[
                "no downloadable",
                "no video",
                "no result",
                "unable to extract",
                "unsupported url",
            ],
        ),
    ] {
        if in_error(error, keys) {
            return (kind, detail);
        }
    }
    ("DOWNLOAD ERROR", detail)
}

use std::sync::{
    Arc,
    atomic::{AtomicBool, Ordering},
    mpsc,
};

fn stream(
    mut cmd: Command,
    cancelled: &AtomicBool,
    archive_skip: bool,
    mut receive: impl FnMut(&str, bool),
) -> Result<bool, String> {
    if cancelled.load(Ordering::Relaxed) {
        return Err("download interrotto.".into());
    }
    let label = cmd.get_program().to_string_lossy().into_owned();
    let mut child = cmd
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("{label}: {e}"))?;
    let (send, lines) = mpsc::sync_channel(64);
    let send_err = send.clone();
    fn read_lines(
        pipe: impl Read + Send + 'static,
        send: mpsc::SyncSender<(String, bool)>,
        error: bool,
    ) {
        thread::spawn(move || {
            let mut reader = BufReader::new(pipe);
            let mut data = Vec::new();
            while let Ok(size) = reader.read_until(b'\n', &mut data) {
                if size == 0 {
                    break;
                }
                let line = String::from_utf8_lossy(&data)
                    .trim_end_matches(['\r', '\n'])
                    .to_owned();
                if send.send((line, error)).is_err() {
                    break;
                }
                data.clear();
            }
        });
    }
    read_lines(child.stdout.take().unwrap(), send, false);
    read_lines(child.stderr.take().unwrap(), send_err, true);
    let mut status = None;
    let mut connected = true;
    let mut last_error = String::new();
    loop {
        if cancelled.load(Ordering::Relaxed) {
            let _ = child.kill();
            let _ = child.wait();
            return Err("download interrotto.".into());
        }
        if connected {
            match lines.recv_timeout(Duration::from_millis(12)) {
                Ok((line, error)) => {
                    if error
                        && !line.trim().is_empty()
                        && !line.starts_with("MP3-P\t")
                        && (line.starts_with("ERROR:") || !last_error.starts_with("ERROR:"))
                    {
                        last_error = line.chars().take(8192).collect();
                    }
                    receive(&line, error);
                }
                Err(mpsc::RecvTimeoutError::Disconnected) => connected = false,
                Err(mpsc::RecvTimeoutError::Timeout) => (),
            }
        } else if status.is_none() {
            thread::sleep(Duration::from_millis(3));
        }
        if status.is_none() {
            status = child.try_wait().map_err(|e| e.to_string())?;
        }
        if let Some(status) = status
            && !connected
        {
            return if status.success() {
                Ok(false)
            } else if archive_skip && status.code() == Some(101) && last_error.is_empty() {
                // yt-dlp returns 101 for a deliberate DownloadCancelled. The only
                // cancellation switch we pass here is --break-on-existing.
                Ok(true)
            } else if last_error.is_empty() {
                Err(format!("yt-dlp: {status}"))
            } else {
                Err(last_error)
            };
        }
    }
}

fn search(
    tools: &Tools,
    query: &str,
    impersonate: bool,
    cancelled: &AtomicBool,
) -> Result<Vec<String>, String> {
    if url(query) {
        return Ok(vec![query.into()]);
    }
    let mut cmd = tools.base(impersonate);
    cmd.args([
        "--flat-playlist",
        "--simulate",
        "--print",
        "%(webpage_url,url,id)s",
        "--",
    ]);
    cmd.args(variants(query).iter().map(|q| format!("ytsearch8:{q}")));
    let mut candidates = Vec::new();
    let mut seen = HashSet::new();
    stream(cmd, cancelled, false, |line, is_error| {
        if is_error {
            return;
        }
        let value = line.trim();
        let value = if url(value) {
            value.to_owned()
        } else if value.len() == 11
            && value
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_')
        {
            format!("https://www.youtube.com/watch?v={value}")
        } else {
            return;
        };
        if seen.insert(value.clone()) {
            candidates.push(value);
        }
    })?;
    Ok(candidates)
}

fn title(value: &str, fallback: &str) -> String {
    let (author, title) = value.split_once('\t').unwrap_or(("", value));
    let present = |s: &str| !s.is_empty() && s != "NA";
    if !present(title) {
        return fallback.into();
    }
    if present(author) {
        format!("{author} - {title}")
    } else {
        title.into()
    }
}

fn progress(percent: f64) -> String {
    let filled = ((percent / 100.0) * 24.0).round_ties_even() as usize;
    format!(
        "[{}{}] {:3.0}%",
        "#".repeat(filled),
        ".".repeat(24 - filled),
        percent
    )
}

#[derive(Debug, PartialEq, Eq)]
enum DownloadOutcome {
    Converted(String),
    AlreadyArchived,
}

fn download(
    tools: &Tools,
    job: &Job,
    candidate: &str,
    query: &str,
    mode: (bool, bool),
    cancelled: &AtomicBool,
    log: Log<'_>,
) -> Result<DownloadOutcome, String> {
    let (impersonate, fallback) = mode;
    let mut cmd = tools.base(impersonate);
    cmd.args(["--abort-on-error", "--no-simulate", "--extract-audio", "--audio-format", "mp3",
        "--audio-quality", "192K", "--no-mtime", "--progress", "--newline",
        "--progress-template", "download:MP3-P\t%(progress.status)s\t%(progress.downloaded_bytes)s\t%(progress.total_bytes,progress.total_bytes_estimate)s\t%(info.uploader,info.artist)s\t%(info.title)s",
        "--print", "video:MP3-T\t%(uploader,artist)s\t%(title)s",
        "--print", "after_move:MP3-OUT\t%(filepath)s",
        "--format", if fallback { "bestaudio/best" } else { "bestaudio[ext=m4a]/bestaudio/best" },
        "--ffmpeg-location"])
        .arg(&tools.ffmpeg)
        .arg("-P").arg(&job.output)
        .args(["-o", "%(artist,uploader|Unknown)s - %(title)s.%(ext)s"]);
    if fallback {
        cmd.args(["--extractor-args", "youtube:player_client=android"]);
    }
    if job.archive {
        cmd.arg("--break-on-existing")
            .arg("--download-archive")
            .arg(job.output.join("downloaded.txt"));
    }
    cmd.arg("--").arg(candidate);
    let mut resolved = query.to_owned();
    let mut last = None;
    let mut mp3_found = false;
    let archived = stream(cmd, cancelled, job.archive, |line, _| {
        if let Some(value) = line.strip_prefix("MP3-OUT\t") {
            let path = Path::new(value);
            mp3_found |= path.is_file()
                && path
                    .extension()
                    .is_some_and(|ext| ext.eq_ignore_ascii_case("mp3"));
        }
        if let Some(value) = line.strip_prefix("MP3-T\t") {
            resolved = title(value, query);
        }
        if let Some(value) = line.strip_prefix("MP3-P\tdownloading\t") {
            let mut fields = value.splitn(3, '\t');
            let downloaded = fields.next().and_then(|s| s.parse::<f64>().ok());
            let total = fields.next().and_then(|s| s.parse::<f64>().ok());
            let percent = match (downloaded, total) {
                (Some(d), Some(t)) if d.is_finite() && t.is_finite() && t > 0.0 => {
                    (100.0 * d / t).clamp(0.0, 100.0)
                }
                _ => 0.0,
            };
            let name = title(fields.next().unwrap_or(""), query);
            let bucket = (percent / 5.0) as u8;
            if last.as_ref() != Some(&(name.clone(), bucket)) {
                log(WHITE, format!("{} {name}", progress(percent)));
                last = Some((name, bucket));
            }
        }
    })?;
    if mp3_found {
        Ok(DownloadOutcome::Converted(resolved))
    } else if archived {
        Ok(DownloadOutcome::AlreadyArchived)
    } else {
        Err("Nessun file MP3 prodotto.".into())
    }
}

fn restricts_access(error: &str) -> bool {
    in_error(
        error,
        &["not a bot", "sign in", "login", "captcha", "age restricted"],
    )
}

fn youtube_link(value: &str) -> bool {
    let Some((_, rest)) = value.split_once("://") else {
        return false;
    };
    let host = rest
        .split(['/', '?', '#'])
        .next()
        .unwrap_or("")
        .to_ascii_lowercase();
    host == "youtu.be" || host == "youtube.com" || host.ends_with(".youtube.com")
}

pub fn run(job: Job, cancelled: Arc<AtomicBool>, log: Log<'_>) {
    let result = (|| -> Result<(), String> {
        let tools = Tools::locate()?;
        fs::create_dir_all(&job.output).map_err(|e| format!("{}: {e}", job.output.display()))?;
        let mut impersonate = true;
        let mut completed = HashSet::new();
        for query in &job.queries {
            if cancelled.load(Ordering::Relaxed) {
                break;
            }
            log(WHITE, format!("[+] {query}"));
            if job.archive && completed.contains(query) {
                log(WHITE, format!("[=] gia scaricato: {query}"));
                continue;
            }
            let mut attempt = |allow: bool| -> Result<DownloadOutcome, String> {
                let try_candidates = |log: Log<'_>| -> Result<DownloadOutcome, String> {
                    let urls = search(&tools, query, allow, &cancelled)?;
                    let mut age_error = None;
                    for url in urls {
                        match download(&tools, &job, &url, query, (allow, false), &cancelled, log) {
                            Err(e) if in_error(&e, &["confirm your age"]) => age_error = Some(e),
                            value => return value,
                        }
                    }
                    Err(age_error.unwrap_or_else(|| "No downloadable result was found.".into()))
                };
                match try_candidates(log) {
                    Err(e)
                        if (!url(query) || youtube_link(query))
                            && !restricts_access(&e)
                            && in_error(&e, &["403", "forbidden"]) =>
                    {
                        download(&tools, &job, query, query, (allow, true), &cancelled, log)
                    }
                    value => value,
                }
            };
            let result = match attempt(impersonate) {
                Err(e)
                    if impersonate
                        && in_error(
                            &e,
                            &[
                                "impersonate target",
                                "impersonation target",
                                "impersonation is not available",
                            ],
                        ) =>
                {
                    impersonate = false;
                    attempt(false)
                }
                value => value,
            };
            if cancelled.load(Ordering::Relaxed) {
                break;
            }
            match result {
                Ok(DownloadOutcome::Converted(title)) => {
                    if job.archive {
                        completed.insert(query.clone());
                    }
                    log(GREEN, format!("[ok] {title}"));
                }
                Ok(DownloadOutcome::AlreadyArchived) => {
                    completed.insert(query.clone());
                    log(WHITE, format!("[=] gia scaricato: {query}"));
                }
                Err(error) => {
                    let (category, detail) = classify(&error);
                    log(RED, format!("[x] {query} -> {category}: {detail}"));
                }
            }
        }
        Ok(())
    })();
    if let Err(message) = result {
        log(RED, format!("[!] {message}"));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn normalization_and_links_are_distinct() {
        assert_eq!(
            queries("# comment\n Èva ; Città \n\n | ; , ", false),
            ["Èva - Città", "| - ,"]
        );
        assert_eq!(
            queries(" https://you.test/?a=x,y \n #value", true),
            ["https://you.test/?a=x,y", "#value"]
        );
        assert!(queries("  ; ; \n# ", false).is_empty());
    }
    #[test]
    fn manual_precedence_and_empty_links() {
        assert_eq!(
            prepare("songs", "Artist|Title", "does-not-exist", "", true)
                .unwrap()
                .queries,
            ["Artist - Title"]
        );
        assert!(prepare("links", "", "", ".", false).is_err());
    }
    #[test]
    fn versions_and_search_variants() {
        assert_eq!(parse_version("deno 2.3.0 (release)"), Some([2, 3, 0]));
        assert_eq!(
            parse_version("QuickJS version 2024-01-13"),
            Some([2024, 1, 13])
        );
        assert_eq!(
            variants("THASUPREME title"),
            ["THASUPREME title", "thasup title", "tha supreme title"]
        );
        assert!(url("https://example.net"));
        assert!(!url("a song with ://"));
    }
    #[test]
    fn title_progress_and_errors() {
        assert_eq!(progress(50.0), "[############............]  50%");
        assert_eq!(title("Title", "fallback"), "Title");
        assert_eq!(title("Èva\tCittà", "fallback"), "Èva - Città");
        assert_eq!(classify("ERROR: unable to extract").0, "NO RESULT");
        assert_eq!(
            classify("ERROR: unable to download video data: HTTP Error 403: Forbidden").0,
            "ACCESS ERROR"
        );
        assert_eq!(
            classify("ERROR: Sign in to confirm your age").0,
            "AUTH ERROR"
        );
    }
}
