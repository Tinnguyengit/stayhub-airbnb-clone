"""
Sinh ảnh minh họa phòng bằng Pillow (không cần Internet).
Vẽ ở độ phân giải gấp đôi rồi thu nhỏ (khử răng cưa), có đổ bóng mềm,
ánh sáng từ cửa sổ, chuyển màu và vignette để ảnh trông "có chiều sâu".
"""
import io
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # hệ số siêu lấy mẫu
W, H = 1200, 800           # kích thước ảnh đầu ra

PALETTES = [
    {"wall": (238, 230, 216), "floor": (172, 128, 88), "accent": (44, 96, 104), "bed": (250, 248, 243), "warm": (255, 214, 160)},
    {"wall": (226, 233, 238), "floor": (138, 112, 92), "accent": (196, 96, 72), "bed": (246, 244, 240), "warm": (255, 220, 170)},
    {"wall": (240, 233, 220), "floor": (118, 90, 68), "accent": (80, 120, 84), "bed": (240, 234, 222), "warm": (255, 210, 150)},
    {"wall": (232, 226, 236), "floor": (156, 144, 132), "accent": (88, 80, 140), "bed": (248, 246, 250), "warm": (250, 220, 190)},
    {"wall": (245, 239, 228), "floor": (188, 156, 114), "accent": (198, 146, 58), "bed": (255, 254, 250), "warm": (255, 226, 170)},
    {"wall": (230, 238, 234), "floor": (150, 120, 96), "accent": (32, 110, 140), "bed": (250, 250, 248), "warm": (255, 230, 190)},
]


def s(v):
    return int(v * S)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def vgrad(img, box, top, bottom):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = [s(v) for v in box]
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        d.line([(x0, y), (x1, y)], fill=mix(top, bottom, t))


def hgrad(img, box, left, right):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = [s(v) for v in box]
    for x in range(x0, x1):
        t = (x - x0) / max(1, x1 - x0)
        d.line([(x, y0), (x, y1)], fill=mix(left, right, t))


def soft_shadow(img, shape_fn, blur=18, alpha=90, offset=(0, 10)):
    """Vẽ bóng mờ: shape_fn(draw) vẽ hình đen lên lớp mask."""
    mask = Image.new("L", img.size, 0)
    shape_fn(ImageDraw.Draw(mask))
    mask = mask.filter(ImageFilter.GaussianBlur(s(blur)))
    mask = mask.point(lambda p: p * alpha // 255)
    shadow = Image.new("RGB", img.size, (30, 22, 16))
    shifted = Image.new("L", img.size, 0)
    shifted.paste(mask, (s(offset[0]), s(offset[1])))
    img.paste(shadow, (0, 0), shifted)


def overlay(img, shape_fn, color, alpha=60, blur=0):
    mask = Image.new("L", img.size, 0)
    shape_fn(ImageDraw.Draw(mask))
    if blur:
        mask = mask.filter(ImageFilter.GaussianBlur(s(blur)))
    mask = mask.point(lambda p: p * alpha // 255)
    img.paste(Image.new("RGB", img.size, color), (0, 0), mask)


def rrect(d, box, r, fill):
    d.rounded_rectangle([s(v) for v in box], s(r), fill=fill)


def sky(img, box, rnd, sunset=False):
    top, bottom = ((250, 150, 110), (255, 222, 176)) if sunset else ((96, 160, 222), (206, 230, 248))
    vgrad(img, box, top, bottom)
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    if sunset:
        cx, cy = x0 + (x1 - x0) * .7, y0 + (y1 - y0) * .62
        overlay(img, lambda m: m.ellipse([s(cx - 60), s(cy - 60), s(cx + 60), s(cy + 60)], fill=255), (255, 240, 200), 200, 25)
    else:
        for _ in range(3):
            cx, cy = rnd.uniform(x0, x1), rnd.uniform(y0, y0 + (y1 - y0) * .4)
            overlay(img, lambda m, cx=cx, cy=cy: [m.ellipse([s(cx - 50 + i * 30), s(cy - 14 + (i % 2) * 6), s(cx + 10 + i * 30), s(cy + 16)], fill=255) for i in range(3)], (255, 255, 255), 200, 4)
    sea = rnd.random() < .6
    if sea:
        vgrad(img, (x0, y0 + (y1 - y0) * .62, x1, y1), (48, 128, 178), (88, 170, 200))
    else:
        d.polygon([(s(x0), s(y1)), (s(x0 + (x1 - x0) * .3), s(y0 + (y1 - y0) * .42)), (s(x0 + (x1 - x0) * .62), s(y1))], fill=(98, 140, 112))
        d.polygon([(s(x0 + (x1 - x0) * .35), s(y1)), (s(x0 + (x1 - x0) * .75), s(y0 + (y1 - y0) * .5)), (s(x1), s(y1))], fill=(122, 160, 128))


def plant(img, x, y, scale=1.0):
    d = ImageDraw.Draw(img)
    soft_shadow(img, lambda m: m.ellipse([s(x - 40 * scale), s(y + 60 * scale), s(x + 40 * scale), s(y + 80 * scale)], fill=255), 8, 80, (0, 0))
    rrect(d, (x - 26 * scale, y, x + 26 * scale, y + 70 * scale), 8, (196, 132, 96))
    for i, (dx, dy, r, c) in enumerate([(-30, -60, 38, (62, 122, 76)), (24, -80, 42, (74, 140, 86)),
                                        (-6, -120, 40, (56, 112, 70)), (34, -30, 30, (86, 150, 96)),
                                        (-36, -10, 28, (70, 132, 82))]):
        d.ellipse([s(x + (dx - r) * scale), s(y + (dy - r) * scale), s(x + (dx + r) * scale), s(y + (dy + r) * scale)], fill=c)


def floor(img, p, horizon):
    vgrad(img, (0, horizon, W, H), shade(p["floor"], 1.08), shade(p["floor"], .82))
    d = ImageDraw.Draw(img)
    for i in range(-6, 30):
        x = i * 90
        d.line([(s(W / 2 + (x - W / 2) * .35), s(horizon)), (s(x - 200), s(H))], fill=shade(p["floor"], .9), width=s(2))


def window_light(img, wx0, wx1, wy1, horizon, p):
    overlay(img, lambda m: m.polygon([(s(wx0), s(wy1)), (s(wx1), s(wy1)), (s(wx1 + 260), s(H)), (s(wx0 + 120), s(H))], fill=255),
            p["warm"], 70, 30)


def vignette(img):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse([s(-200), s(-160), s(W + 200), s(H + 160)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(s(120)))
    dark = Image.new("RGB", img.size, (20, 14, 10))
    inv = mask.point(lambda v: (255 - v) * 110 // 255)
    img.paste(dark, (0, 0), inv)


# ----------------------------------------------------------------------------- cảnh
def bedroom(p, rnd):
    img = Image.new("RGB", (s(W), s(H)))
    horizon = 540
    hgrad(img, (0, 0, W, horizon), shade(p["wall"], 1.03), shade(p["wall"], .9))
    floor(img, p, horizon)
    d = ImageDraw.Draw(img)
    wx = rnd.randint(70, 130)
    sky(img, (wx, 90, wx + 330, 420), rnd, rnd.random() < .35)
    d.rectangle([s(wx), s(90), s(wx + 330), s(420)], outline=(255, 255, 255), width=s(12))
    d.line([(s(wx + 165), s(90)), (s(wx + 165), s(420))], fill=(255, 255, 255), width=s(8))
    for side in (wx - 50, wx + 330):
        vgrad(img, (side, 70, side + 50, 470), shade(p["accent"], 1.15), shade(p["accent"], .85))
    rrect(d, (wx - 70, 62, wx + 400, 76), 6, shade(p["floor"], .55))
    window_light(img, wx, wx + 330, 420, horizon, p)
    # giường
    bx = 480
    soft_shadow(img, lambda m: m.rounded_rectangle([s(bx - 20), s(470), s(bx + 620), s(700)], s(24), fill=255), 22, 120, (0, 18))
    vgrad(img, (bx + 20, 260, bx + 580, 420), shade(p["floor"], .78), shade(p["floor"], .6))
    rrect(d, (bx - 10, 470, bx + 610, 620), 22, p["bed"])
    vgrad(img, (bx - 10, 560, bx + 610, 690), shade(p["accent"], 1.05), shade(p["accent"], .8))
    rrect(d, (bx + 30, 400, bx + 270, 490), 28, (255, 255, 255))
    rrect(d, (bx + 320, 400, bx + 560, 490), 28, (255, 255, 255))
    rrect(d, (bx + 220, 430, bx + 360, 500), 22, shade(p["accent"], 1.25))
    # tranh + đèn ngủ
    rrect(d, (bx + 180, 120, bx + 420, 230), 4, (90, 70, 52))
    vgrad(img, (bx + 190, 130, bx + 410, 220), shade(p["accent"], 1.4), shade(p["warm"], 1))
    tx = bx + 640
    soft_shadow(img, lambda m: m.rectangle([s(tx), s(520), s(tx + 110), s(640)], fill=255), 10, 90, (6, 10))
    rrect(d, (tx, 520, tx + 110, 640), 8, shade(p["floor"], .72))
    d.line([(s(tx + 55), s(440)), (s(tx + 55), s(520))], fill=(70, 60, 50), width=s(5))
    overlay(img, lambda m: m.ellipse([s(tx - 60), s(330), s(tx + 170), s(560)], fill=255), p["warm"], 110, 40)
    d.polygon([(s(tx + 15), s(440)), (s(tx + 95), s(440)), (s(tx + 78), s(380)), (s(tx + 32), s(380))], fill=(255, 236, 196))
    plant(img, 1120, 560, .9)
    return img


def living(p, rnd):
    img = Image.new("RGB", (s(W), s(H)))
    horizon = 520
    hgrad(img, (0, 0, W, horizon), shade(p["wall"], .92), shade(p["wall"], 1.04))
    floor(img, p, horizon)
    d = ImageDraw.Draw(img)
    sky(img, (640, 70, 1140, 470), rnd, rnd.random() < .5)
    for x in (640, 807, 974, 1140):
        d.line([(s(x), s(70)), (s(x), s(470))], fill=(250, 250, 250), width=s(10))
    d.rectangle([s(640), s(70), s(1140), s(470)], outline=(250, 250, 250), width=s(12))
    window_light(img, 640, 1140, 470, horizon, p)
    # thảm
    overlay(img, lambda m: m.ellipse([s(120), s(600), s(860), s(780)], fill=255), shade(p["accent"], 1.5), 200)
    # sofa
    soft_shadow(img, lambda m: m.rounded_rectangle([s(90), s(380), s(640), s(600)], s(30), fill=255), 22, 120, (0, 16))
    vgrad(img, (110, 360, 620, 470), shade(p["accent"], 1.12), shade(p["accent"], .9))
    rrect(d, (80, 450, 650, 590), 28, shade(p["accent"], .85))
    rrect(d, (130, 430, 350, 520), 22, shade(p["accent"], 1.08))
    rrect(d, (380, 430, 600, 520), 22, shade(p["accent"], 1.08))
    rrect(d, (160, 400, 260, 470), 16, p["warm"])
    rrect(d, (480, 405, 570, 470), 16, (245, 240, 230))
    # bàn trà
    soft_shadow(img, lambda m: m.ellipse([s(330), s(640), s(650), s(720)], fill=255), 10, 110, (0, 8))
    d.ellipse([s(330), s(620), s(650), s(700)], fill=shade(p["floor"], .62))
    d.ellipse([s(440), s(612), s(500), s(650)], fill=(250, 250, 250))
    # đèn cây + kệ
    d.line([(s(40), s(280)), (s(40), s(600))], fill=(40, 40, 40), width=s(6))
    overlay(img, lambda m: m.ellipse([s(-60), s(180), s(140), s(380)], fill=255), p["warm"], 120, 40)
    d.polygon([(s(5), s(280)), (s(75), s(280)), (s(60), s(210)), (s(20), s(210))], fill=(255, 232, 186))
    rrect(d, (700, 560, 1140, 620), 8, shade(p["floor"], .5))
    plant(img, 1160, 600, 1.0)
    return img


def bathroom(p, rnd):
    img = Image.new("RGB", (s(W), s(H)))
    horizon = 560
    hgrad(img, (0, 0, W, horizon), (242, 244, 244), (226, 230, 232))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 80):
        d.line([(s(x), 0), (s(x), s(horizon))], fill=(214, 220, 222), width=s(2))
    for y in range(0, horizon, 80):
        d.line([(0, s(y)), (s(W), s(y))], fill=(214, 220, 222), width=s(2))
    vgrad(img, (0, horizon, W, H), shade(p["floor"], 1.15), shade(p["floor"], .9))
    # gương + lavabo
    soft_shadow(img, lambda m: m.rounded_rectangle([s(160), s(110), s(520), s(400)], s(40), fill=255), 14, 70, (0, 8))
    rrect(d, (160, 110, 520, 400), 40, (176, 150, 110))
    vgrad(img, (172, 122, 508, 388), (214, 232, 242), (184, 208, 222))
    overlay(img, lambda m: m.polygon([(s(200), s(130)), (s(260), s(130)), (s(180), s(380)), (s(172), s(380))], fill=255), (255, 255, 255), 120)
    soft_shadow(img, lambda m: m.rectangle([s(130), s(460), s(560), s(640)], fill=255), 16, 110, (0, 12))
    rrect(d, (120, 450, 570, 490), 8, (250, 250, 250))
    vgrad(img, (140, 490, 550, 640), shade(p["floor"], .78), shade(p["floor"], .6))
    d.line([(s(345), s(420)), (s(345), s(450))], fill=(170, 170, 170), width=s(8))
    # bồn tắm + cửa sổ
    sky(img, (700, 90, 1100, 360), rnd, False)
    d.rectangle([s(700), s(90), s(1100), s(360)], outline=(250, 250, 250), width=s(12))
    window_light(img, 700, 1100, 360, horizon, p)
    soft_shadow(img, lambda m: m.rounded_rectangle([s(660), s(470), s(1140), s(660)], s(60), fill=255), 18, 120, (0, 14))
    rrect(d, (660, 460, 1140, 650), 60, (252, 252, 252))
    vgrad(img, (690, 480, 1110, 540), (176, 220, 238), (150, 204, 228))
    plant(img, 600, 650, .7)
    return img


def exterior(p, rnd):
    img = Image.new("RGB", (s(W), s(H)))
    sunset = rnd.random() < .45
    sky(img, (0, 0, W, 560), rnd, sunset)
    vgrad(img, (0, 520, W, H), (118, 168, 104), (86, 136, 78))
    d = ImageDraw.Draw(img)
    # nhà 2 tầng hiện đại
    soft_shadow(img, lambda m: m.rectangle([s(250), s(220), s(960), s(560)], fill=255), 20, 110, (14, 14))
    vgrad(img, (250, 300, 960, 560), shade(p["wall"], 1.05), shade(p["wall"], .9))
    vgrad(img, (380, 200, 860, 300), shade(p["wall"], 1.0), shade(p["wall"], .92))
    rrect(d, (360, 186, 880, 206), 4, shade(p["accent"], .8))
    rrect(d, (230, 288, 980, 306), 4, shade(p["accent"], .8))
    for x in (300, 470, 640, 800):
        vgrad(img, (x, 340, x + 120, 460), (176, 206, 226), (120, 158, 188))
        overlay(img, lambda m, x=x: m.rectangle([s(x), s(340), s(x + 120), s(460)], fill=255), p["warm"], 90 if sunset else 30)
        d.rectangle([s(x), s(340), s(x + 120), s(460)], outline=(255, 255, 255), width=s(5))
    for x in (420, 600):
        vgrad(img, (x, 220, x + 140, 290), (176, 206, 226), (130, 168, 196))
    rrect(d, (720, 470, 800, 560), 4, shade(p["floor"], .6))
    # hồ bơi
    soft_shadow(img, lambda m: m.rounded_rectangle([s(160), s(600), s(1040), s(740)], s(24), fill=255), 10, 80, (0, 6))
    rrect(d, (150, 590, 1050, 730), 24, (240, 240, 236))
    vgrad(img, (170, 606, 1030, 714), (72, 196, 228), (40, 150, 196))
    for i in range(6):
        y = 630 + i * 14
        overlay(img, lambda m, y=y: m.line([(s(200 + i * 20), s(y)), (s(980 - i * 30), s(y + 4))], fill=255, width=s(2)), (255, 255, 255), 70)
    # cây cọ
    for x, h in ((100, 420), (1110, 380)):
        d.line([(s(x), s(600)), (s(x + 20), s(600 - h))], fill=(120, 88, 60), width=s(14))
        cx, cy = x + 20, 600 - h
        for ang in range(0, 360, 45):
            import math
            ex, ey = cx + 120 * math.cos(math.radians(ang)), cy + 70 * math.sin(math.radians(ang)) + 30
            d.line([(s(cx), s(cy)), (s(ex), s(ey))], fill=(58, 118, 66), width=s(16))
    return img


SCENES = [exterior, bedroom, living, bathroom, bedroom]


def render(scene, p, rnd):
    img = scene(p, rnd)
    vignette(img)
    img = img.resize((W, H), Image.LANCZOS)
    return img.filter(ImageFilter.SMOOTH)


def generate_room_images(seed: int, count=4):
    """Trả về danh sách (tên file, bytes JPEG)."""
    rnd = random.Random(seed)
    p = PALETTES[seed % len(PALETTES)]
    cover = [exterior, bedroom, living][seed % 3]          # ảnh bìa không dùng phòng tắm
    order = [cover] + [sc for sc in SCENES if sc is not cover]
    out = []
    for i in range(count):
        img = render(order[i % len(order)], p, rnd)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=86)
        out.append((f"room{seed}_{i + 1}.jpg", buf.getvalue()))
    return out


def generate_hero(seed=7):
    """Ảnh lớn cho banner trang chủ."""
    rnd = random.Random(seed)
    img = render(exterior, PALETTES[5], rnd)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    return buf.getvalue()
