//! Render the sidebar into the browser's XHTML at build time.
use std::fmt::Write;
use std::{env, fs, io};

struct Button {
    action: &'static str,
    title: &'static str,
    path: &'static str,
}

fn group(out: &mut String, title: &str, buttons: &[Button]) {
    write!(out, r#"<html:div role="group" aria-label="{title}">"#).unwrap();
    for Button {
        action,
        title,
        path,
    } in buttons
    {
        write!(
            out,
            r#"<html:button type="button" data-action="{action}" title="{title}" aria-label="{title}">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
                 stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"
                 stroke-width="1.8" aria-hidden="true"><path d="{path}"/></svg>
            <html:span>{title}</html:span></html:button>"#
        ).unwrap();
    }
    out.push_str("</html:div>");
}

fn main() -> io::Result<()> {
    let mut rail = String::from(r#"<html:nav id="lf-rail" aria-label="LoweeFox">"#);
    group(
        &mut rail,
        "Браузер",
        &[
            Button {
                action: "home",
                title: "Новая вкладка",
                path: "M3 10 12 3l9 7v9a2 2 0 0 1-2 2h-4v-7H9v7H5a2 2 0 0 1-2-2Z",
            },
            Button {
                action: "bookmarks",
                title: "Закладки",
                path: "M5 5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16l-7-5-7 5Z",
            },
            Button {
                action: "history",
                title: "История",
                path: "M3 4v5h5M3 9a9 9 0 1 1 0 6M12 7v5l3 2",
            },
            Button {
                action: "downloads",
                title: "Загрузки",
                path: "M12 3v12m-5-5 5 5 5-5M4 16v3q0 2 2 2h12q2 0 2-2v-3",
            },
        ],
    );
    group(&mut rail, "Сервисы", &[
        Button { action: "youtube", title: "YouTube", path: "M2 12C2 4 3 5 12 5s10-1 10 7-1 7-10 7S2 20 2 12ZM10 9l5 3-5 3Z" },
        Button { action: "telegram", title: "Telegram", path: "M2 11 22 3l-4 18-7-6 5-6-8 5Z" },
        Button { action: "discord", title: "Discord", path: "M8 16q4 2 8 0M10 17l-2 3-6-3Q2 10 6 6l4-1 .6 1.6h2.8L14 5l4 1q4 4 4 11l-6 3-2-3M8 12v1m8-1v1" },
        Button { action: "github", title: "GitHub", path: "M9 21v-3c-4 1-4-2-6-2m6 2 1-2c-4-.4-7-2-7-6a6 6 0 0 1 2-4c-.5-2 0-3 0-3l4 2a12 12 0 0 1 6 0l4-2s.5 1 0 3a6 6 0 0 1 2 4c0 4-3 5.6-7 6l1 2v3" },
    ]);
    group(&mut rail, "Управление", &[
        Button { action: "passwords", title: "Пароли", path: "M14 4a6 6 0 1 1-1 11l-2 2H8v3H3v-4l6-6a6 6 0 0 1 5-6ZM16 9h.1" },
        Button { action: "settings", title: "Настройки", path: "M4 6h4m4 0h8M4 12h10m4 0h2M4 18h2m4 0h10M8 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0m6 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M6 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0" },
        Button { action: "expand", title: "Развернуть", path: "m6 7 5 5-5 5m7-10 5 5-5 5" },
    ]);
    rail.push_str("</html:nav>");
    fs::write(env::args_os().nth(1).expect("output path"), rail)
}
