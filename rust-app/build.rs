use std::{env, fs, path::PathBuf};

fn u16_bytes(out: &mut Vec<u8>, value: u16) {
    out.extend(value.to_le_bytes());
}
fn u32_bytes(out: &mut Vec<u8>, value: u32) {
    out.extend(value.to_le_bytes());
}
fn align(out: &mut Vec<u8>) {
    while !out.len().is_multiple_of(4) {
        out.push(0);
    }
}
fn entry(out: &mut Vec<u8>, kind: u16, name: u16, data: &[u8], flags: u16) {
    u32_bytes(out, data.len().try_into().unwrap());
    u32_bytes(out, 32);
    for id in [kind, name] {
        u16_bytes(out, 0xffff); // Numeric resource identifier rather than UTF-16 name.
        u16_bytes(out, id);
    }
    u32_bytes(out, 0);
    u16_bytes(out, flags);
    u16_bytes(out, 0); // Language neutral.
    u32_bytes(out, 0);
    u32_bytes(out, 0);
    out.extend(data);
    align(out);
}

fn main() {
    println!("cargo:rerun-if-changed=../Images/icon.ico");
    println!("cargo:rerun-if-changed=windows.manifest");
    if env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("windows")
        || env::var("CARGO_CFG_TARGET_ENV").as_deref() != Ok("msvc")
    {
        return;
    }
    let file = fs::read("../Images/icon.ico").expect("read app icon");
    assert_eq!(&file[..4], &[0, 0, 1, 0]);
    let read = |s: &[u8]| u32::from_le_bytes(s.try_into().unwrap()) as usize;
    let count = u16::from_le_bytes(file[4..6].try_into().unwrap());
    let mut group = file[..6].to_vec();
    let mut res = Vec::new();
    entry(&mut res, 0, 0, &[], 0); // Required .res file signature.
    for index in 0..count {
        let start = 6 + usize::from(index) * 16;
        let item = &file[start..start + 16];
        let length = read(&item[8..12]);
        let offset = read(&item[12..16]);
        let id = index + 1;
        group.extend(&item[..12]);
        u16_bytes(&mut group, id);
        entry(&mut res, 3, id, &file[offset..offset + length], 0x1030); // RT_ICON
    }
    entry(&mut res, 14, 1, &group, 0x1030); // RT_GROUP_ICON
    entry(&mut res, 24, 1, include_bytes!("windows.manifest"), 0x1030); // RT_MANIFEST
    let path = PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("mp3-icon.res");
    fs::write(&path, res).expect("write resources");
    println!("cargo:rustc-link-arg-bins=/MANIFEST:NO"); // Resource 24 already supplies it.
    println!("cargo:rustc-link-arg-bins={}", path.display());
}
