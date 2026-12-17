# Презентация LoweeFox

Ролик длится 60 секунд: 1920 × 1080, 30 кадров/с, H.264 + AAC. Заставка
содержит QR-код профиля GitHub. Оригинальная музыка синтезируется в `music.py`.

После сборки браузера и запуска `smoke.py` из корня проекта в том же
окружении Python:

```powershell
python -m pip install numpy scipy opencv-python qrcode
python promo/render.py --preview
python promo/render.py
```

Для рендера необходим FFmpeg с libx264 в PATH и системные шрифты Windows
Segoe UI и Consolas. Превью: `build/storyboard.jpg`. Готовый ролик:
`dist/LoweeFox-0.1.0-YouTube.mp4`. Обложка: `dist/LoweeFox-0.1.0-cover.jpg`.
