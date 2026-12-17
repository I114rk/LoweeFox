#![windows_subsystem = "windows"]

use std::{env, fs, io, process::Command};

fn launch() -> io::Result<()> {
    let exe = env::current_exe()?;
    let app = exe.with_file_name("app");
    let home = env::var_os("LOCALAPPDATA")
        .ok_or_else(|| io::Error::other("Не найдена папка LOCALAPPDATA"))?;
    let profile = std::path::PathBuf::from(home)
        .join("LoweeFox")
        .join("Profile");
    fs::create_dir_all(&profile)?;

    // Two LoweeFox releases can share a Gecko build ID. Invalidate the UI
    // startup cache once when changing versions, including ZIP upgrades.
    let version = include_str!("../VERSION").trim();
    let marker = profile.join("loweefox-version");
    let changed = fs::read_to_string(&marker).unwrap_or_default() != version;
    let mut command = Command::new(app.join("firefox.exe"));
    if changed {
        command.env("MOZ_PURGE_CACHES", "1");
    }
    command
        .env("MOZ_CRASHREPORTER_DISABLE", "1")
        .arg("-profile")
        .arg(profile)
        .args(env::args_os().skip(1))
        .spawn()?;
    if changed {
        let _ = fs::write(marker, version);
    }
    Ok(())
}

#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(hwnd: isize, text: *const u16, title: *const u16, flags: u32) -> i32;
}

fn main() {
    if let Err(error) = launch() {
        let text: Vec<u16> = format!("Не удалось запустить LoweeFox:\n{error}\0")
            .encode_utf16()
            .collect();
        let title: Vec<u16> = "LoweeFox\0".encode_utf16().collect();
        // Both UTF-16 buffers live until the dialog closes.
        unsafe { MessageBoxW(0, text.as_ptr(), title.as_ptr(), 0x10) };
        std::process::exit(1);
    }
}
