#![cfg_attr(all(windows, not(test)), windows_subsystem = "windows")]

mod backend;

use std::{
    collections::VecDeque,
    ffi::{CStr, CString, c_char, c_int, c_void},
    path::Path,
    sync::{
        Arc, Mutex, OnceLock,
        atomic::{AtomicBool, Ordering},
    },
    thread::{self, JoinHandle},
};

type Interp = *mut c_void;
type Obj = *mut c_void;
type ObjCommand = unsafe extern "C" fn(*mut c_void, Interp, c_int, *const Obj) -> c_int;
type Delete = unsafe extern "C" fn(*mut c_void);

// The host targets Tcl/Tk 8.6 specifically: its Tcl_UniChar ABI is u16.
// All Tcl calls are on the GUI thread; only owned Rust data crosses into the worker.
struct Api {
    find_executable: unsafe extern "C" fn(*const c_char),
    create: unsafe extern "C" fn() -> Interp,
    delete: unsafe extern "C" fn(Interp),
    init: unsafe extern "C" fn(Interp) -> c_int,
    eval: unsafe extern "C" fn(Interp, *const c_char, c_int, c_int) -> c_int,
    eval_objects: unsafe extern "C" fn(Interp, c_int, *const Obj, c_int) -> c_int,
    new_unicode: unsafe extern "C" fn(*const u16, c_int) -> Obj,
    get_unicode: unsafe extern "C" fn(Obj, *mut c_int) -> *const u16,
    incr: unsafe extern "C" fn(Obj, *const c_char, c_int),
    decr: unsafe extern "C" fn(Obj, *const c_char, c_int),
    set_result: unsafe extern "C" fn(Interp, Obj),
    get_result: unsafe extern "C" fn(Interp) -> Obj,
    register: unsafe extern "C" fn(
        Interp,
        *const c_char,
        ObjCommand,
        *mut c_void,
        Option<Delete>,
    ) -> *mut c_void,
    tk_init: unsafe extern "C" fn(Interp) -> c_int,
    tk_main_loop: unsafe extern "C" fn(),
}
static API: OnceLock<Api> = OnceLock::new();

#[cfg(windows)]
mod os {
    use super::*;
    use std::os::windows::ffi::OsStrExt;
    use std::ptr;
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn LoadLibraryExW(name: *const u16, file: *mut c_void, flags: u32) -> *mut c_void;
        fn GetProcAddress(module: *mut c_void, name: *const c_char) -> *mut c_void;
    }
    #[link(name = "user32")]
    unsafe extern "system" {
        fn MessageBoxW(hwnd: *mut c_void, text: *const u16, caption: *const u16, kind: u32) -> i32;
    }
    #[link(name = "dwmapi")]
    unsafe extern "system" {
        fn DwmSetWindowAttribute(
            hwnd: *mut c_void,
            attribute: u32,
            value: *const u32,
            size: u32,
        ) -> i32;
    }
    pub fn load(name: &str) -> Result<*mut c_void, String> {
        let path = backend::app_dir().join(name);
        let wide: Vec<_> = path.as_os_str().encode_wide().chain([0]).collect();
        // Search only the DLL's own absolute directory and System32, not the CWD/PATH.
        let module = unsafe { LoadLibraryExW(wide.as_ptr(), ptr::null_mut(), 0x100 | 0x800) };
        if module.is_null() {
            Err(format!(
                "{}: {}",
                path.display(),
                std::io::Error::last_os_error()
            ))
        } else {
            Ok(module)
        }
    }
    pub fn symbol(module: *mut c_void, name: &CStr) -> *mut c_void {
        unsafe { GetProcAddress(module, name.as_ptr()) }
    }
    pub fn report(message: &str) {
        let text: Vec<_> = message.encode_utf16().chain([0]).collect();
        let caption: Vec<_> = "mp3-downloader".encode_utf16().chain([0]).collect();
        unsafe {
            MessageBoxW(ptr::null_mut(), text.as_ptr(), caption.as_ptr(), 0x10);
        }
    }
    pub fn caption(hwnd: usize) {
        if hwnd != 0 {
            unsafe {
                DwmSetWindowAttribute(hwnd as *mut c_void, 35, &0x00fcfcfd, 4);
                DwmSetWindowAttribute(hwnd as *mut c_void, 36, &0x001d1d20, 4);
            }
        }
    }
}

#[cfg(unix)]
mod os {
    use super::*;
    unsafe extern "C" {
        fn dlopen(name: *const c_char, flags: c_int) -> *mut c_void;
        fn dlsym(module: *mut c_void, name: *const c_char) -> *mut c_void;
    }
    pub fn load(name: &str) -> Result<*mut c_void, String> {
        let name_c = CString::new(name).unwrap();
        let module = unsafe { dlopen(name_c.as_ptr(), 2) };
        if module.is_null() {
            Err(format!("{name}: install Tcl/Tk 8.6."))
        } else {
            Ok(module)
        }
    }
    pub fn symbol(module: *mut c_void, name: &CStr) -> *mut c_void {
        unsafe { dlsym(module, name.as_ptr()) }
    }
    pub fn report(message: &str) {
        eprintln!("{message}");
    }
    pub fn caption(_: usize) {}
}

impl Api {
    #[allow(clippy::missing_transmute_annotations)] // The Api fields declare the exact ABI.
    fn load() -> Result<Self, String> {
        let (tcl_name, tk_name) = if cfg!(windows) {
            ("tcl86t.dll", "tk86t.dll")
        } else if cfg!(target_os = "macos") {
            ("libtcl8.6.dylib", "libtk8.6.dylib")
        } else {
            ("libtcl8.6.so", "libtk8.6.so")
        };
        // Libraries deliberately stay loaded through interpreter destruction.
        let tcl = os::load(tcl_name)?;
        let tk = os::load(tk_name)?;
        macro_rules! sym {
            ($lib:expr, $name:expr) => {{
                let symbol = os::symbol($lib, $name);
                if symbol.is_null() {
                    return Err(format!("Missing Tcl/Tk symbol {:?}", $name));
                }
                // The function pointer type is inferred from Api's corresponding ABI field.
                unsafe { std::mem::transmute::<*mut c_void, _>(symbol) }
            }};
        }
        Ok(Self {
            find_executable: sym!(tcl, c"Tcl_FindExecutable"),
            create: sym!(tcl, c"Tcl_CreateInterp"),
            delete: sym!(tcl, c"Tcl_DeleteInterp"),
            init: sym!(tcl, c"Tcl_Init"),
            eval: sym!(tcl, c"Tcl_EvalEx"),
            eval_objects: sym!(tcl, c"Tcl_EvalObjv"),
            new_unicode: sym!(tcl, c"Tcl_NewUnicodeObj"),
            get_unicode: sym!(tcl, c"Tcl_GetUnicodeFromObj"),
            incr: sym!(tcl, c"Tcl_DbIncrRefCount"),
            decr: sym!(tcl, c"Tcl_DbDecrRefCount"),
            set_result: sym!(tcl, c"Tcl_SetObjResult"),
            get_result: sym!(tcl, c"Tcl_GetObjResult"),
            register: sym!(tcl, c"Tcl_CreateObjCommand"),
            tk_init: sym!(tk, c"Tk_Init"),
            tk_main_loop: sym!(tk, c"Tk_MainLoop"),
        })
    }

    fn result(&self, interp: Interp) -> String {
        self.string(unsafe { (self.get_result)(interp) })
    }

    fn set(&self, interp: Interp, s: &str) {
        unsafe {
            (self.set_result)(interp, self.obj(s));
        }
    }

    fn string(&self, o: Obj) -> String {
        let mut len = 0;
        let s = unsafe { (self.get_unicode)(o, &mut len) };
        if s.is_null() || len <= 0 {
            return String::new();
        }
        String::from_utf16_lossy(unsafe { std::slice::from_raw_parts(s, len as usize) })
    }

    fn obj(&self, string: &str) -> Obj {
        let text: Vec<_> = string.encode_utf16().collect();
        unsafe { (self.new_unicode)(text.as_ptr(), text.len() as c_int) }
    }

    fn script(&self, interp: Interp, code: &str) -> Result<String, String> {
        let status = unsafe { (self.eval)(interp, code.as_ptr().cast(), code.len() as c_int, 0) };
        let result = self.result(interp);
        if status == 0 { Ok(result) } else { Err(result) }
    }

    // Pass Tcl objects, never interpolate paths, search strings or logs as source code.
    fn call(&self, interp: Interp, args: &[&str]) -> Result<String, String> {
        let args: Vec<_> = args.iter().map(|s| self.obj(s)).collect();
        for &arg in &args {
            unsafe { (self.incr)(arg, c"rust".as_ptr(), 0) };
        }
        let status =
            unsafe { (self.eval_objects)(interp, args.len() as c_int, args.as_ptr(), 0x20000) };
        let result = self.result(interp);
        for &arg in &args {
            unsafe { (self.decr)(arg, c"rust".as_ptr(), 0) };
        }
        if status == 0 { Ok(result) } else { Err(result) }
    }
}

type Queue = Mutex<VecDeque<(&'static str, String)>>;
struct State {
    queue: Arc<Queue>,
    cancelled: Arc<AtomicBool>,
    worker: Option<JoinHandle<()>>,
}

impl State {
    fn new() -> Self {
        Self {
            queue: Arc::new(Mutex::new(VecDeque::new())),
            cancelled: Arc::new(AtomicBool::new(false)),
            worker: None,
        }
    }

    fn start(&mut self, job: backend::Job) -> Result<(), String> {
        if self.worker.is_some() {
            return Err("attendi fine download.".into());
        }
        let queue = self.queue.clone();
        let cancelled = self.cancelled.clone();
        let worker = thread::Builder::new()
            .name("mp3-worker".into())
            .spawn(move || {
                backend::run(job, cancelled, &mut |color, message| {
                    let mut queue = queue.lock().unwrap();
                    if queue.len() == 800 {
                        queue.pop_front();
                    }
                    let message = if message.chars().nth(1199).is_some()
                        && message.chars().nth(1200).is_some()
                    {
                        message.chars().take(1199).chain(['…']).collect()
                    } else {
                        message
                    };
                    queue.push_back((color, message));
                });
            })
            .map_err(|e| e.to_string())?;
        self.worker = Some(worker);
        Ok(())
    }

    fn close(&mut self) {
        self.cancelled.store(true, Ordering::Relaxed);
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

unsafe extern "C" fn rust_start(
    state: *mut c_void,
    interp: Interp,
    argc: c_int,
    argv: *const Obj,
) -> c_int {
    callback(interp, || {
        let api = API.get().unwrap();
        if argc != 6 {
            return Err("rust_start mode text inputFile outputDir useArchive".into());
        }
        let args: Vec<_> = unsafe { std::slice::from_raw_parts(argv, argc as usize) }[1..]
            .iter()
            .map(|&o| api.string(o))
            .collect();
        let state = unsafe { &mut *state.cast::<State>() };
        state.start(backend::prepare(
            &args[0],
            &args[1],
            &args[2],
            &args[3],
            args[4] == "1",
        )?)?;
        Ok(String::new())
    })
}

unsafe extern "C" fn rust_poll(
    state: *mut c_void,
    interp: Interp,
    _: c_int,
    _: *const Obj,
) -> c_int {
    callback(interp, || {
        let (batch, more, done) = {
            let state = unsafe { &mut *state.cast::<State>() };
            let mut queue = state.queue.lock().unwrap();
            let count = queue.len().min(64);
            let batch: Vec<_> = queue.drain(..count).collect();
            let more = !queue.is_empty();
            let done = !more
                && state
                    .worker
                    .as_ref()
                    .is_some_and(|handle| handle.is_finished());
            (batch, more, done)
        };
        let api = API.get().unwrap();
        for (color, message) in batch {
            api.call(interp, &["receive_log", color, &message])?;
        }
        if done {
            let state = unsafe { &mut *state.cast::<State>() };
            if state.worker.take().unwrap().join().is_err() {
                api.call(
                    interp,
                    &[
                        "receive_log",
                        backend::RED,
                        "[!] errore interno del download.",
                    ],
                )?;
            }
            api.call(interp, &["download_done"])?;
        }
        Ok(if more { "1".into() } else { "0".into() })
    })
}

unsafe extern "C" fn rust_caption(
    _: *mut c_void,
    interp: Interp,
    argc: c_int,
    argv: *const Obj,
) -> c_int {
    callback(interp, || {
        if argc == 2 {
            let s = API.get().unwrap().string(unsafe { *argv.add(1) });
            let window = if let Some(hex) = s.strip_prefix("0x") {
                usize::from_str_radix(hex, 16)
            } else {
                s.parse::<usize>()
            };
            if let Ok(window) = window {
                os::caption(window);
            }
        }
        Ok(String::new())
    })
}

fn callback(interp: Interp, f: impl FnOnce() -> Result<String, String>) -> c_int {
    let (status, message) = match std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)) {
        Ok(Ok(message)) => (0, message),
        Ok(Err(message)) => (1, message),
        Err(_) => (1, "errore interno di mp3-downloader".into()),
    };
    API.get().unwrap().set(interp, &message);
    status
}

struct Interpreter(Interp);
impl Drop for Interpreter {
    fn drop(&mut self) {
        unsafe { (API.get().unwrap().delete)(self.0) };
    }
}

fn display_path(path: &Path) -> String {
    #[cfg(windows)]
    {
        // Tcl is happiest with forward slashes; show native paths in the actual GUI fields.
        path.to_string_lossy().replace('\\', "/")
    }
    #[cfg(not(windows))]
    path.to_string_lossy().into_owned()
}

fn run() -> Result<(), String> {
    let _ = API.set(Api::load()?);
    let api = API.get().unwrap();
    let exe = CString::new(display_path(
        &std::env::current_exe().map_err(|e| e.to_string())?,
    ))
    .map_err(|e| e.to_string())?;
    unsafe {
        (api.find_executable)(exe.as_ptr());
    }
    let mut state = State::new(); // outlives Interpreter and its command client data
    let interp = Interpreter(unsafe { (api.create)() });
    let interp = &interp;
    let raw = interp.0;
    let app = backend::app_dir();
    if cfg!(windows) {
        let tcl = display_path(&app.join("lib/tcl8.6"));
        api.call(raw, &["set", "tcl_library", &tcl])?;
        // init.tcl consults env(TCL_LIBRARY) before falling back to its compiled-in paths.
        api.call(raw, &["set", "env(TCL_LIBRARY)", &tcl])?;
        let tk = display_path(&app.join("lib/tk8.6"));
        api.call(raw, &["set", "env(TK_LIBRARY)", &tk])?;
    }
    if unsafe { (api.init)(raw) } != 0 {
        return Err(api.result(raw));
    }
    if unsafe { (api.tk_init)(raw) } != 0 {
        return Err(api.result(raw));
    }
    let state_ptr: *mut c_void = (&mut state as *mut State).cast();
    for (name, callback) in [
        (c"rust_start", rust_start as ObjCommand),
        (c"rust_poll", rust_poll),
        (c"rust_caption", rust_caption),
    ] {
        unsafe {
            (api.register)(raw, name.as_ptr(), callback, state_ptr, None);
        }
    }
    let icons = [
        app.join("Images/icon.png"),
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../Images/icon.png"),
    ];
    let icon = icons
        .iter()
        .find(|p| p.is_file())
        .map(|p| display_path(p))
        .unwrap_or_default();
    api.call(raw, &["set", "app_icon", &icon])?;
    // Tcl_EvalEx does not normalize CRLF like Tcl source does.
    let source = include_str!("ui.tcl");
    let normalized;
    let source = if source.contains("\r\n") {
        normalized = source.replace("\r\n", "\n");
        &normalized
    } else {
        source
    };
    api.script(raw, source).map_err(|e| {
        let details = api.call(raw, &["set", "errorInfo"]).unwrap_or_default();
        format!("GUI: {e}\n{details}")
    })?;
    #[cfg(feature = "gui-test-hook")]
    if let Some(path) = std::env::var_os("MP3_GUI_TEST_SCRIPT") {
        // Explicit opt-in for CI: same widget tree and real production callbacks.
        api.call(raw, &["source", &display_path(Path::new(&path))])?;
    }
    unsafe {
        (api.tk_main_loop)();
    }
    state.close();
    Ok(())
}

fn main() {
    if let Err(message) = run() {
        #[cfg(feature = "gui-test-hook")]
        if let Some(report) = std::env::var_os("MP3_GUI_TEST_RESULT") {
            let _ = std::fs::write(report, message);
            std::process::exit(1);
        }
        os::report(&message);
        std::process::exit(1);
    }
}
