"""Render the 60 second LoweeFox film from the screenshots produced by smoke.py."""

import math
import subprocess
import sys
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont
from resvg_py import svg_to_bytes

from music import render

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = ROOT / "dist"
W, H, FPS = 1920, 1080, 30
CUTS = (0, 6, 12, 18, 24, 30, 36, 42, 46, 52, 60)
WHITE, HOT, PALE, BLACK = "#fff9ee", "#ff9149", "#cec5d6", "#140f1d"
BOLD, TEXT, MONO = "seguibl.ttf", "seguisb.ttf", "consolab.ttf"
cv2.setNumThreads(3)


def ease(t):
    p = max(0, min(1, t))
    return p*p*(3-2*p)


def pop(t):
    return 1 - (1 - max(0, min(1, t))) ** 4


def svg(name, width):
    src = (ROOT / "branding" / name).read_text().replace("context-fill #211930", WHITE)
    return Image.open(BytesIO(svg_to_bytes(svg_string=src, width=width))).convert("RGBA")


fox = svg("fox.svg", 1280)
wordmark = svg("wordmark.svg", 1400)
qr = qrcode.make("https://github.com/I114rk", box_size=12, border=4).convert("RGB")


@lru_cache(maxsize=128)
def caption(line, size, color, face):
    font = ImageFont.truetype(face, size)
    left, top, right, bottom = font.getbbox(line)
    layer = Image.new("RGBA", (right-left+4, bottom-top+4))
    ImageDraw.Draw(layer).text((2-left, 2-top), line, color, font)
    return layer


def put(frame, layer, x, y, width=None, alpha=1, anchor="center"):
    if alpha <= 0 or (width is not None and width < 2):
        return
    if width and round(width) != layer.width:
        layer = layer.resize((round(width), round(width*layer.height/layer.width)), Image.Resampling.BILINEAR)
    if anchor == "center":
        x -= layer.width/2
    y -= layer.height/2
    mask = layer.getchannel("A") if layer.mode == "RGBA" else None
    if alpha < 1:
        mask = mask.point(lambda v: v*alpha) if mask else Image.new("L", layer.size, int(255*alpha))
    frame.paste(layer, (round(x), round(y)), mask)


def text(frame, line, x, y, size, color=WHITE, face=BOLD, p=1, anchor="left"):
    if p > 0:
        put(frame, caption(line, size, color, face), x, y+52*(1-p), alpha=p, anchor=anchor)


def center(frame, line, y, size, color=WHITE, face=BOLD, p=1):
    text(frame, line, W/2, y, size, color, face, p, "center")


def panel(pic, radius=28):
    mask = Image.new("L", pic.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pic.width-1, pic.height-1), radius, 255)
    pic = pic.convert("RGBA")
    pic.putalpha(mask)
    ImageDraw.Draw(pic).rounded_rectangle((0, 0, pic.width-1, pic.height-1), radius, outline="#635968", width=2)
    return pic


shots = BUILD / "shots"
tab = Image.open(shots / "newtab.png").convert("RGB")
# Use the tabs and page content; omit the automation-only address bar.
window = Image.new("RGB", (1440, 610))
window.paste(tab.crop((0, 0, 1440, 44)))
window.paste(Image.open(shots / "newtab-content.png").crop((0, 0, 1440, 566)), (0, 44))
window = panel(window)
wizard = panel(Image.open(shots / "migration.png").crop((529, 265, 911, 541)), 10)
import_link = panel(Image.open(shots / "logins-content.png").crop((327, 367, 1387, 632)), 16)
imported = panel(Image.open(shots / "imported.png").crop((0, 145, 1095, 490)), 16)

# Moving bands of ember light, rendered at low resolution below sharp vector lines.
y, x = np.mgrid[0:135, 0:240].astype("f")
x, y = x/240, y/135
stars = np.random.default_rng(42).random((85, 4))
xs = np.arange(-8, W+12, 10)


def background(t, scene):
    phase = t*.35
    spot = .68 + .27*math.sin(phase)
    a = np.exp(-((x-spot)**2*6 + (y-.75-.17*math.sin(t*.6))**2*5))
    b = np.exp(-((x-.12)**2*7 + (y-.15)**2*7))
    rgb = np.stack((14+60*a+26*b, 12+10*a+9*b, 24+18*a+31*b), axis=2)
    image = cv2.resize(rgb.astype("uint8"), (W, H), interpolation=cv2.INTER_CUBIC)
    for i in range(34):
        u = i/33
        path = (805 + 137*np.sin(xs*.0034+phase+u*1.6)
                + 72*np.sin(xs*.0047-phase*.7+u*.36) + 204*u)
        if scene in (0, 4, 8):
            path -= 290
        pts = np.stack((xs, path), axis=1).astype("int32")
        amp = math.sin(u*math.pi)**2
        cv2.polylines(image, [pts], False, (int(67+82*amp), int(29+20*amp), int(58+13*amp)), 1, cv2.LINE_AA)
    for sx, sy, speed, bright in stars:
        px = int((W*sx+speed*t*15) % W)
        py = int((H*sy-speed*t*35) % H)
        v = (math.sin(t*1.6+bright*30)+1)*.45
        cv2.circle(image, (px, py), 1 if speed < .8 else 2, (65+165*v, 40+90*v, 50+60*v), -1, cv2.LINE_AA)
    return Image.fromarray(image)


def orbits(im, cx, cy, r, t):
    draw = ImageDraw.Draw(im)
    for i in range(4):
        a = i*.58 + .25*math.sin(t*.45)
        angles = np.linspace(0, math.tau, 220)
        x = r*np.cos(angles)
        y = r*(.4+i*.12)*np.sin(angles)
        path = list(zip(cx+x*math.cos(a)-y*math.sin(a), cy+y*math.cos(a)+x*math.sin(a)))
        draw.line(path, ["#995247", "#834065", "#a1474a", "#633451"][i], 2)
        j = int((t*32+i*51) % 219)
        draw.line((path*2)[j:j+18], HOT, 3)
        px, py = path[(j+17) % 219]
        draw.ellipse((px-7, py-7, px+7, py+7), WHITE)


def label(im, n, name, s):
    text(im, f"0{n}   /   {name}", 124, 112, 30, HOT, MONO, pop(s*2))
    put(im, fox, 1633, 112, 58)
    put(im, wordmark, 1735, 112, 122)


def folder(im, x, y, name, active):
    d = ImageDraw.Draw(im)
    color = "#ff8442" if active else "#645375"
    d.rounded_rectangle((x, y, x+260, y+120), 28, color)
    d.rounded_rectangle((x, y+40, x+553, y+350), 32, color)
    d.rounded_rectangle((x+18, y+72, x+535, y+251), 20, WHITE)
    d.rounded_rectangle((x, y+100, x+553, y+350), 32, "#ffae50" if active else "#463b57")
    if active:
        put(im, fox, x+95, y+219, 108)
    text(im, name, x+(180 if active else 51), y+220, 57, BLACK if active else WHITE)


def frame(t):
    scene = max(i for i, cut in enumerate(CUTS) if t >= cut)
    s = t-CUTS[scene]
    left = CUTS[scene+1]-t
    im = background(t, scene)
    d = ImageDraw.Draw(im)
    p = lambda delay=0: pop((s-delay)/.88)
    drift = math.sin(2*t)*9
    if scene == 0:
        move = ease((s-1.6)/1.1)
        orbits(im, 960, 519, 470*p()*(1-move), t)
        put(im, fox, 960-472*move, 524+drift-62*move, (525-241*move)*p(), p())
        put(im, wordmark, 1137, 461+50*(1-move), 934, move)
        center(im, "Б Р А У З Е Р    /    0 . 1 . 0", 697, 34, WHITE, TEXT, p(2.6))
        center(im, "WINDOWS   x64", 948, 26, HOT, MONO, p(3.2))
    elif scene == 1:
        label(im, scene, "ДВИЖОК", s)
        text(im, "На базе", 130, 394, 115, p=p(.1))
        text(im, "Firefox ESR", 125, 537, 129, HOT, p=p(.37))
        text(im, "Запуск через лаунчер на Rust", 134, 707, 43, PALE, TEXT, p(.9))
        orbits(im, 1380, 540, (400+drift)*p(.32), t)
        text(im, "Gecko", 1380, 540, 102, WHITE, BOLD, p(.55), "center")
    elif scene == 2:
        label(im, scene, "ИНТЕРФЕЙС", s)
        center(im, "Новая вкладка", 236, 84, p=p())
        zoom = ease((s-1)/5)
        put(im, window, 960, 685+280*(1-p(.25))+61*zoom, 1380+395*zoom, p(.25))
    elif scene == 3:
        label(im, scene, "ДАННЫЕ", s)
        text(im, "Отдельный", 130, 360, 113, p=p())
        text(im, "профиль", 130, 497, 119, HOT, p=p(.25))
        text(im, "Перенеси закладки и историю", 134, 655, 45, WHITE, TEXT, p(1.7))
        text(im, "при первом запуске", 134, 715, 45, WHITE, TEXT, p(1.92))
        slide = 1020*ease((s-1.6)/.78)
        folder(im, 1240+int(820*(1-p(.12)))+slide, 235+drift, "Firefox", False)
        folder(im, 1000+int(1050*(1-p(.7)))+slide, 475-drift, "LoweeFox", True)
        put(im, wizard, 1385, 550+120*(1-p(2.07)), 715+56*ease((s-2)/4), p(2.07))
    elif scene == 4:
        label(im, scene, "ПАРОЛИ", s)
        center(im, "Пароли под рукой", 316, 110, p=p(.1))
        y = 554+140*(1-p(.28))
        d.rounded_rectangle((352, y-88, 1568, y+88), 88, "#201a2a", HOT, 3)
        d.ellipse((435,y-38,508,y+35), outline=HOT, width=13)
        d.line([(500,y), (570,y), (570,y+30)], HOT, 13)
        d.line([(542,y), (542,y+20)], HOT, 12)
        for i in range(13):
            r = 17*pop((s-.85-i*.126)/.25)
            cx = 662+i*65
            d.ellipse((cx-r,y-r,cx+r,y+r), WHITE)
        center(im, "Генерация   /   Сохранение   /   Автозаполнение", 769, 46, WHITE, TEXT, p(2.35))
    elif scene == 5:
        label(im, scene, "ИМПОРТ", s)
        text(im, "Перенеси", 130, 410, 106, p=p())
        text(im, "пароли", 130, 545, 120, HOT, p=p(.2))
        text(im, "через CSV", 135, 682, 75, WHITE, TEXT, p(.55))
        for i, name in enumerate(("Chrome", "Edge", "Яндекс Браузер", "Firefox")):
            a = p(.45+i*.36)
            cy = 307+i*151
            text(im, name, 887+85*(1-a), cy, 47, WHITE, TEXT, a)
            if a > .02:
                pts = [(1300+292*u,cy+(534-cy)*ease(u)) for u in np.linspace(0,a,81)]
                d.line(pts, "#a3534b", 3)
                mx,my = pts[int((s*.74+i*.22)%1*80)]
                d.ellipse((mx-7,my-7,mx+7,my+7),HOT)
        put(im, fox, 1675, 534+drift, 228*p(.18))
    elif scene == 6:
        label(im, scene, "ПЕРЕНОС", s)
        center(im, "Открой about:logins", 261, 83, p=p())
        width = 1510+140*ease(s/5)
        put(im, import_link, 960, 565+100*(1-p(.3)), width, p(.3))
        center(im, "Выбери CSV-файл из своего браузера", 881, 48, WHITE, TEXT, p(.86))
        a = ease((s-1.5)/1.85)
        cx, cy = 1500-594*a, 783-108*a
        if s > 1.5:
            r = ((s-3.5) % 1.65)*57
            if s > 3.5 and r < 66:
                d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=HOT,width=4)
            arrow = [(cx+u,cy+v) for u,v in [(0,0),(3,54),(17,42),(29,65),(42,58),(29,36),(48,32)]]
            d.polygon(arrow, WHITE, BLACK, 3)
    elif scene == 7:
        label(im, scene, "МЕНЕДЖЕР ПАРОЛЕЙ", s)
        center(im, "Все записи в одном месте", 256, 83, p=p())
        put(im, imported, 960, 587+100*(1-p(.2)), 1500+75*ease(s/4), p(.2))
        center(im, "После переноса удали CSV с паролями", 929, 40, WHITE, TEXT, p(.67))
    elif scene == 8:
        orbits(im, 960, 312, 243*p(), t)
        put(im, fox, 960, 308+drift, 254*p())
        center(im, "Установи LoweeFox", 645, 105, p=p(.22))
        center(im, "Новая версия ставится поверх старой", 789, 58, HOT, TEXT, p(.7))
        center(im, "WINDOWS   /   64 BIT", 954, 30, WHITE, MONO, p(1.17))
    else:
        put(im, fox, 243, 265+drift, 198, p())
        put(im, wordmark, 742, 262, 745, p(.1))
        for i,(network, handle) in enumerate([("GitHub", "github.com/I114rk"), ("Telegram", "@i114rk"), ("Discord", "@i114rk")]):
            a = p(.4+i*.22)
            cy = 525+i*130
            d.line((160,cy-65,160+930*a,cy-65), "#754855", 2)
            text(im, network, 160, cy, 43, HOT, TEXT, a)
            text(im, handle, 482, cy, 54, WHITE, MONO, a)
        put(im, qr, 1524, 515, alpha=p(.58))
        text(im, "Профиль на GitHub", 1524, 782, 36, WHITE, TEXT, p(.9), "center")
    if t < .32 or t > 59.35:
        im = Image.blend(Image.new("RGB", im.size, "#08060d"), im, min(ease(t/.32),ease(left/.65)))
    elif left < .27 or (scene and s < .27):
        k = (.27-left)/.54 if left < .27 else .5+s/.54
        x = -300 + 4660*ease(k)
        for offset, color in [(110, "#fb4752"), (0, HOT), (-145, "#ffcb79")]:
            l, r = x+offset-2220, x+offset
            d.polygon([(l,0),(r,0),(r-185,H),(l-185,H)], color)
    return im


def thumbnail():
    im = background(7, 8)
    orbits(im, 1430, 525, 458, 4)
    put(im, fox, 1430, 530, 666)
    text(im, "ПЕРВАЯ ВЕРСИЯ    /    0.1.0", 128, 269, 42, HOT, MONO)
    put(im, wordmark, 559, 471, 879)
    text(im, "Браузер на Gecko", 124, 666, 83)
    text(im, "Windows   /   x64", 131, 840, 44, PALE, TEXT)
    im.save(OUT / "LoweeFox-0.1.0-cover.jpg", quality=96, subsampling=0)


def main():
    thumbnail()
    if "--cover" in sys.argv:
        return
    if "--preview" in sys.argv:
        board = Image.new("RGB", (960, 5*270))
        for i, time in enumerate([4, 9, 15, 21, 28, 34, 40, 44, 49, 56]):
            board.paste(frame(time).resize((480,270)), (480*(i%2),270*(i//2)))
        board.save(BUILD / "storyboard.jpg", quality=94)
        return
    score = BUILD / "score.wav"
    render(score)
    target = OUT / "LoweeFox-0.1.0-YouTube.mp4"
    with subprocess.Popen([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-i", str(score),
        "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "16", "-g", "60", "-threads", "6",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(target)
    ], stdin=subprocess.PIPE) as encoder:
        for i in range(60*FPS):
            encoder.stdin.write(frame(i/FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed")
    print(target)


if __name__ == "__main__":
    main()
