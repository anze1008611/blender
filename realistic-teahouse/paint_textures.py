"""画自建件用的贴图：青花纹样（盖碗、盖、碟）和「茶」字挂轴。需要 Pillow 和 numpy。
青花图是灰度的「青料浓度」，颜色在 Blender 材质里给。横向是绕一圈，纵向是从底到口。"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'textures')
FONT = os.path.join(OUT, 'MaShanZheng-tea.ttf')      # 马善政楷书（OFL），只含挂轴用到的字


def noise(w, h, cell, seed, octaves=4):
    """横向可循环的平滑噪声，0..1。"""
    rng, out, amp, tot = np.random.default_rng(seed), np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gx, gy = max(2, w // cell), max(2, h // cell + 1)
        g = rng.random((gy, gx)).astype(np.float32)
        g = np.concatenate([g[:, -2:], g, g[:, :2]], 1)
        pad = int(2 * w / gx)
        im = Image.fromarray(g).resize((w + 2 * pad, h), Image.BICUBIC).crop((pad, 0, pad + w, h))
        out += amp * np.asarray(im)
        tot += amp
        amp, cell = amp * 0.5, max(2, cell // 2)
    return out / tot


class Brush:
    """在 k 倍画布上画，最后缩小抗锯齿；x 方向循环。"""

    def __init__(self, w, h, k=2):
        self.w, self.h, self.k = w, h, k
        self.im = Image.new('L', (w * k, h * k), 0)
        self.d = ImageDraw.Draw(self.im)

    def dot(self, x, y, r, v):
        k = self.k
        for dx in (-self.w, 0, self.w):
            self.d.ellipse([(x + dx - r) * k, (y - r) * k, (x + dx + r) * k, (y + r) * k], fill=int(v))

    def stroke(self, pts, r0, r1=None, v=230, swell=0.0):
        """沿折线画一笔，粗细从 r0 到 r1，中段可鼓起。"""
        r1 = r0 if r1 is None else r1
        seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        L, acc = sum(seg) or 1, 0
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            n = max(1, int(s / 0.8))
            for i in range(n):
                t = (acc + s * i / n) / L
                r = r0 + (r1 - r0) * t + swell * math.sin(math.pi * t)
                self.dot(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, max(0.4, r), v)
            acc += s

    def band(self, y, t, v=235):
        k = self.k
        self.d.rectangle([0, (y - t / 2) * k, self.w * k, (y + t / 2) * k], fill=int(v))

    def leaf(self, x, y, ang, L, W, v=170):
        """勾边、填淡料、一条叶脉。"""
        c, s = math.cos(ang), math.sin(ang)

        def P(u, w):
            bend = 0.18 * L * (u ** 2)
            return x + c * u * L - s * (w + bend), y + s * u * L + c * (w + bend)
        up = [P(t / 14, W * math.sin(math.pi * (t / 14) ** 0.8)) for t in range(15)]
        dn = [P(t / 14, -W * math.sin(math.pi * (t / 14) ** 0.8)) for t in range(15)]
        k = self.k
        for dx in (-self.w, 0, self.w):
            self.d.polygon([((a + dx) * k, b * k) for a, b in up + dn[::-1]], fill=int(v * 0.62))
        self.stroke(up, 1.6, 1.0, v + 60)
        self.stroke(dn, 1.6, 1.0, v + 60)
        self.stroke([P(0, 0), P(.5, 0), P(.92, 0)], 1.3, 0.6, v + 60)

    def flower(self, x, y, R, v=175, n=8, seed=0):
        """缠枝莲花头：两层花瓣加花心。"""
        r = random.Random(seed)
        for ring, (rad, m, off) in enumerate(((1.0, n, 0), (0.62, n - 2, 0.35))):
            for i in range(m):
                a = off + 2 * math.pi * i / m + r.uniform(-.05, .05)
                self.leaf(x + math.cos(a) * R * 0.18, y + math.sin(a) * R * 0.18, a, R * rad * 0.82,
                          R * (0.24 if ring == 0 else 0.17), v + 15 * ring)
        self.dot(x, y, R * 0.17, 235)
        self.dot(x, y, R * 0.09, 40)

    def curl(self, x, y, a0, R, turns, sgn, r0, v=225):
        """卷须。"""
        pts, a, n = [], a0, int(46 * turns)
        cx, cy = x - math.cos(a0) * R, y - math.sin(a0) * R
        for i in range(n):
            t = i / n
            rr = R * (1 - 0.86 * t)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
            a += sgn * 2 * math.pi * turns / n
        self.stroke(pts, r0, r0 * 0.6, v)
        self.dot(*pts[-1], r0 * 1.7, v)

    def save(self, name, seed):
        im = self.im.resize((self.w, self.h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.1))
        a = np.asarray(im, np.float32) / 255
        # 青料晕散：边缘微晕，浓淡不匀，偶有深点
        halo = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
        nz, fine = noise(self.w, self.h, 90, seed), noise(self.w, self.h, 9, seed + 1, 2)
        a = a * (0.62 + 0.62 * nz) + 0.10 * halo + a * (fine > 0.66) * 0.18
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)


def petals(b, y0, y1, n, up=True, v=200):
    """莲瓣边饰。"""
    w = b.w / n
    for i in range(n):
        x = (i + .5) * w
        for k, vv in ((0.46, v + 30), (0.27, v - 20)):
            pts = []
            for t in range(21):
                u = t / 20
                xx = x + (u - .5) * 2 * k * w
                h = (1 - abs(2 * u - 1) ** 2.6) * (y1 - y0) * (0.95 if k > .4 else 0.6)
                pts.append((xx, y1 - h if up else y0 + h))
            b.stroke(pts, 1.7, 1.7, vv)


def vine(b, yc, amp, waves, R, seed, leafL=60):
    """缠枝：正弦主枝，每个弯里一朵花，枝上生叶和卷须。"""
    r = random.Random(seed)
    f = lambda x: yc + amp * math.sin(2 * math.pi * waves * x / b.w)
    b.stroke([(x, f(x)) for x in range(0, b.w + 6, 6)], 3.6, 3.6, 225)
    lam = b.w / waves
    for i in range(waves * 2):
        xc = lam * (i / 2 + 0.25)
        s = 1 if i % 2 == 0 else -1              # 主枝在这里弯向 s，花开在另一侧
        fy = yc - s * amp * 0.28
        b.flower(xc, fy, R, seed=seed + i)
        x0 = xc - lam * 0.21
        b.stroke([(x0, f(x0)), (xc - lam * .13, (f(x0) + fy) / 2 + s * 5), (xc - R * .8, fy)], 2.0, 1.6, 220)
        for u in (-0.24, -0.18, -0.12, -0.05, 0.03, 0.09, 0.15, 0.21):
            x = xc + lam * u + r.uniform(-6, 6)
            side = s if abs(u) < 0.12 else r.choice((-1, 1))
            b.leaf(x, f(x), side * r.uniform(0.7, 1.25) + (0 if r.random() < .6 else math.pi - side * 1.6),
                   leafL * r.uniform(.7, 1.05), leafL * .20)
        b.curl(xc + lam * .24, f(xc + lam * .24), r.uniform(-.5, .5), leafL * .33, 1.35, s, 2.4)
        b.curl(xc - lam * .02, f(xc) + s * 6, r.uniform(1, 2) * s, leafL * .26, 1.2, -s, 2.2)
        b.curl(xc + lam * .13, fy - s * R * 1.0, r.uniform(-1, 1), leafL * .24, 1.2, s, 2.2)


def bowl():
    b = Brush(4096, 1040)          # y=0 是口沿
    b.band(26, 13), b.band(52, 5)
    b.band(812, 5), b.band(830, 9)
    petals(b, 842, 962, 26)
    b.band(975, 6)
    vine(b, 432, 205, 5, 172, 5, 150)
    b.save('qinghua_bowl.png', 3)


def lid():
    b = Brush(3072, 960)           # y=0 是盖钮，y=底 是盖沿
    b.band(930, 14), b.band(900, 5)
    vine(b, 645, 135, 5, 122, 9, 105)
    b.band(385, 5), b.band(368, 9)
    petals(b, 250, 360, 16, up=False)
    b.band(70, 16)
    b.save('qinghua_lid.png', 6)


def plate():
    b = Brush(4096, 780)          # 内面：y=0 是口沿，向下到盘心
    b.band(22, 12), b.band(48, 5)
    vine(b, 212, 92, 10, 78, 21, 66)
    b.band(372, 5), b.band(390, 10)
    b.save('qinghua_plate.png', 8)


def scroll():
    """挂轴：绫边 + 宣纸 + 大字「茶」+ 小字「一盅两件」+ 朱印。"""
    W, H = 1500, 3600
    rng = np.random.default_rng(4)
    px0, px1, py0, py1 = 165, W - 165, 620, H - 560
    base = np.zeros((H, W, 3), np.float32)
    # 绫：细斜纹
    yy, xx = np.mgrid[0:H, 0:W]
    twill = 0.5 + 0.5 * np.sin((xx + yy) * 0.9)
    base[:] = np.array([146, 132, 104]) * 1.0
    base *= (0.93 + 0.05 * twill + 0.09 * noise(W, H, 300, 1))[..., None]
    # 宣纸：纤维、发黄、霉点
    ph, pw = py1 - py0, px1 - px0
    paper = np.array([222, 207, 173], np.float32) * np.ones((ph, pw, 1), np.float32)
    paper *= (0.90 + 0.16 * noise(pw, ph, 420, 2))[..., None]
    paper *= (0.985 + 0.03 * rng.random((ph, pw)))[..., None]
    fib = Image.new('L', (pw, ph), 0)
    fd = ImageDraw.Draw(fib)
    for _ in range(2600):
        x, y, a, L = rng.integers(pw), rng.integers(ph), rng.random() * 6.28, rng.integers(12, 60)
        fd.line([x, y, x + math.cos(a) * L, y + math.sin(a) * L], fill=int(rng.integers(30, 110)))
    paper *= (1 - 0.10 * np.asarray(fib.filter(ImageFilter.GaussianBlur(.8)), np.float32)[..., None] / 255)
    spots = noise(pw, ph, 60, 7)
    paper *= (1 - 0.10 * np.clip((spots - .72) * 4, 0, 1))[..., None] ** np.array([.6, 1, 1.5])
    edge = np.minimum.reduce([np.arange(pw)[None].repeat(ph, 0), np.arange(pw)[::-1][None].repeat(ph, 0),
                              np.arange(ph)[:, None].repeat(pw, 1), np.arange(ph)[::-1][:, None].repeat(pw, 1)])
    paper *= (1 - 0.14 * np.exp(-edge / 70))[..., None]

    def ink(txts):
        m = Image.new('L', (pw, ph), 0)
        d = ImageDraw.Draw(m)
        for t, x, y, sz in txts:
            d.text((x, y), t, font=ImageFont.truetype(FONT, sz), fill=255, anchor='mm')
        return m
    big = ink([('茶', pw * .52, ph * .40, 1010)])
    small = ink([(c, pw * .17, ph * .70 + i * 128, 122) for i, c in enumerate('一盅两件')])
    a = np.asarray(big.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    # 飞白：沿斜向拉长的噪声咬掉一部分墨
    dry = np.asarray(Image.fromarray(noise(pw // 8, ph, 6, 12, 3)).resize((pw, ph), Image.BICUBIC).rotate(24), np.float32)
    dry2 = noise(pw, ph, 340, 15)
    a = a * (1 - np.clip((dry - .60) * 5, 0, 1) * np.clip((dry2 - .56) * 5, 0, .7))
    bleed = np.asarray(big.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
    a = np.clip(a * (0.90 + .12 * dry2) + .10 * bleed, 0, .97)
    a = np.maximum(a, np.asarray(small.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255 * .9)
    paper = paper * (1 - a[..., None]) + np.array([24, 21, 20]) * a[..., None]
    # 印：朱文方印「茶香」
    s = 150
    seal = Image.new('L', (s, s), 0)
    d = ImageDraw.Draw(seal)
    d.rounded_rectangle([3, 3, s - 4, s - 4], 12, outline=255, width=9)
    for i, c in enumerate('茶香'):
        d.text((s / 2, s * (.30 + .41 * i)), c, font=ImageFont.truetype(FONT, 66), fill=255, anchor='mm')
    sa = np.asarray(seal, np.float32) / 255 * np.clip(noise(s, s, 14, 9) * 2.2 - .25, 0, 1) * .88
    x, y = int(pw * .17 - s / 2), int(ph * .70 + 4 * 128 - 20)
    paper[y:y + s, x:x + s] = paper[y:y + s, x:x + s] * (1 - sa[..., None]) + np.array([158, 34, 22]) * sa[..., None]
    base[py0:py1, px0:px1] = paper
    # 镶边细线
    for o, c in ((10, (96, 74, 46)), (22, (176, 160, 122))):
        base[py0 - o:py0 - o + 7, px0 - o:px1 + o] = c
        base[py1 + o - 7:py1 + o, px0 - o:px1 + o] = c
        base[py0 - o:py1 + o, px0 - o:px0 - o + 7] = c
        base[py0 - o:py1 + o, px1 + o - 7:px1 + o] = c
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'scroll_tea.jpg'), quality=90)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    bowl(), lid(), plate(), scroll()
    print({f: os.path.getsize(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))})
