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

    Command::new(app.join("firefox.exe"))
        .env("MOZ_CRASHREPORTER_DISABLE", "1")
        .arg("-profile")
        .arg(profile)
        .args(env::args_os().skip(1))
        .spawn()?;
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
