"""Cuts the generated Wan 2.2 shots into the 6.000 s Short.

Pipeline: extract clips -> continuity patch on shot C -> motion-interpolate each
clip to 48 fps -> per-output-frame retime, crop/zoom (digital camera), upscale to
1080x1920, whip-pan motion blur -> captions -> PNG frames in <work>/out.

Usage: python3 edit.py <workdir>
"""
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
CLIPS = HERE / 'clips'
WORK = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / 'work').resolve()
OUT_W, OUT_H, FPS, DUR = 1080, 1920, 30, 6.0
SRC_FPS, INTERP = 16, 48
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'


def run(*cmd):
    subprocess.run(cmd, check=True)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def seg(t, a, b):
    return clamp((t - a) / (b - a))


def ease_io(p):
    return p * p * (3 - 2 * p)


def ease_in(p):
    return p ** 2.2


def ease_out_expo(p):
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


# ---------------------------------------------------------------- extraction
def extract(name):
    d = WORK / 'src' / name
    d.mkdir(parents=True, exist_ok=True)
    if not any(d.iterdir()):
        run('ffmpeg', '-y', '-loglevel', 'error', '-i', str(CLIPS / f'{name}.mp4'), str(d / '%03d.png'))
    return d


def patch_shot_c(src):
    """Shot C starts from a plain pearl; the eye only appears at frame 17.
    Paste the eyed pearl (from frame 20) into frames 0-16 at the tracked
    position/size, and drop the warped in-between frame 21."""
    dst = WORK / 'src' / 'c_fixed'
    dst.mkdir(parents=True, exist_ok=True)
    frames = sorted(src.glob('*.png'))

    def find(img):
        x0, y0 = 170, 480
        g = cv2.medianBlur(cv2.cvtColor(img[y0:660, x0:330], cv2.COLOR_BGR2GRAY), 3)
        c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1, minDist=200, param1=80, param2=18,
                             minRadius=18, maxRadius=50)
        a, b, r = c[0][0]
        return a + x0, b + y0, r

    donor = cv2.imread(str(frames[20]))
    dx, dy, dr = find(donor)
    k = 1.15  # include a little margin around the pearl
    side = int(dr * 2 * k)
    patch = donor[int(dy - dr * k):int(dy - dr * k) + side, int(dx - dr * k):int(dx - dr * k) + side].astype(np.float32)

    out_i = 0
    for i, f in enumerate(frames):
        if i == 21:
            continue
        img = cv2.imread(str(f)).astype(np.float32)
        if i <= 16:
            x, y, r = find(img.astype(np.uint8))
            s = int(round(r * 2 * k))
            p = cv2.resize(patch, (s, s), interpolation=cv2.INTER_AREA)
            yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
            cx = cy = s / 2
            rr = r * 0.98
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            m = np.clip((rr - d) / 2.0, 0, 1)
            m *= np.clip((cy + r * 0.62 - yy) / 3.0, 0, 1)  # shell lip stays from the original
            m = m[..., None]
            X, Y = int(round(x - cx)), int(round(y - cy))
            roi = img[Y:Y + s, X:X + s]
            img[Y:Y + s, X:X + s] = roi * (1 - m) + p * m
        out_i += 1
        cv2.imwrite(str(dst / f'{out_i:03d}.png'), np.clip(img, 0, 255).astype(np.uint8))
    return dst


def interpolate(name, src):
    """Motion-compensated interpolation 16 fps -> 48 fps."""
    d = WORK / 'interp' / name
    d.mkdir(parents=True, exist_ok=True)
    if not any(d.iterdir()):
        run('ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(SRC_FPS), '-i', str(src / '%03d.png'),
            '-vf', f'minterpolate=fps={INTERP}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1',
            str(d / '%04d.png'))
    return sorted(d.glob('*.png'))


# ---------------------------------------------------------------- timeline
# Each shot: output window, source window (seconds at native speed),
# and a camera function giving (zoom, cx, cy) in source pixels at output time.
def cam_a(t):
    p = ease_in(seg(t, 0.9, 2.0))
    return 1.0 + 0.55 * p, 240, 416 + (600 - 416) * p


def cam_b(t):
    p = ease_io(seg(t, 2.0, 3.05))
    return 1.75 + 0.35 * p, 236, 515 - 20 * p


def cam_b2(t):
    p = seg(t, 3.05, 4.0)
    return 2.1 + 0.12 * p, 239, 492


def cam_c(t):
    # whip pull-back from the pearl to the wide two-shot
    p = ease_out_expo(seg(t, 4.0, 4.2))
    z = math.exp(math.log(3.2) * (1 - p))
    cx = 245 + (240 - 245) * p
    cy = 596 + (416 - 596) * p
    return z, cx, cy


def cam_d(t):
    p = seg(t, 5.45, 6.0)
    return 1.0 + 0.04 * p, 240, 430


SHOTS = [
    # name,     out_a, out_b, src_a, src_b, camera
    ('a_smile', 0.00, 2.00, 0.00, 2.50, cam_a),
    ('b_open',  2.00, 3.05, 0.00, 2.00, cam_b),
    ('b2_blink', 3.05, 4.00, 0.00, 1.60, cam_b2),
    ('c_fixed', 4.00, 5.45, 0.66, 1.94, cam_c),
    ('d_stare', 5.45, 6.00, 0.00, 0.55, cam_d),
]


def render_source(frames_by_shot, t):
    for name, oa, ob, sa, sb, cam in SHOTS:
        if oa <= t < ob or (name == SHOTS[-1][0] and t >= oa):
            frames = frames_by_shot[name]
            st = sa + (sb - sa) * (t - oa) / (ob - oa)
            idx = min(len(frames) - 1, max(0, int(round(st * INTERP))))
            img = Image.open(frames[idx]).convert('RGB')
            z, cx, cy = cam(t)
            return img, z, cx, cy
    raise ValueError(t)


def crop_scale(img, z, cx, cy):
    W, H = img.size
    ch = H / z
    cw = ch * OUT_W / OUT_H
    cw = min(cw, W)
    x0 = clamp(cx - cw / 2, 0, W - cw)
    y0 = clamp(cy - ch / 2, 0, H - ch)
    out = img.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    return out


def grade(img):
    a = np.asarray(img).astype(np.float32) / 255
    # gentle S-curve + warm lift, then vignette
    a = a + 0.06 * np.sin((a - 0.5) * math.pi) * 1.0
    a[..., 0] *= 1.02
    a[..., 2] *= 0.98
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    d = np.sqrt(((xx - OUT_W / 2) / (OUT_W * 0.75)) ** 2 + ((yy - OUT_H / 2) / (OUT_H * 0.7)) ** 2)
    a *= (1 - 0.35 * np.clip(d - 0.45, 0, 1) ** 1.5)[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- captions
# (start, end, lines[(text, appear_at, highlight)], top_y, pop_in)
# Close-ups carry the caption at the top; the wide reaction shot puts it over
# the vest so it never covers his face.
CAPTIONS = [
    (0.00, 1.88, [('A perfect', 0.00, False), ('pearl.', 1.00, True)], 210, True),
    (2.00, 4.00, [('Then it', 2.00, False), ('looked back.', 3.20, True)], 300, True),
    (4.00, 5.70, [('Then it', 4.00, False), ('looked back.', 4.00, True)], 990, False),
]
_font_cache = {}


def font(size):
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(FONT, size)
    return _font_cache[size]


def draw_captions(img, t):
    for a, b, lines, top, pop in CAPTIONS:
        fade_len = 0.12 if b < 4.0 or b > 5.0 else 0.0
        if not (a <= t < b + fade_len):
            continue
        fade = 1 - seg(t, b, b + fade_len) if t > b else 1.0
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        for i, (text, at, hl) in enumerate(lines):
            if t < at:
                continue
            k = seg(t, at, at + 0.14) if pop else 1.0
            c = 1.9
            back = 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2
            scale = 1.25 + (1 - 1.25) * back
            size = int(104 * scale)
            f = font(size)
            y = top + i * 124
            alpha = int(255 * fade * clamp(k * 3))
            d = ImageDraw.Draw(layer)
            fill = (255, 213, 107, alpha) if hl else (255, 255, 255, alpha)
            d.text((OUT_W / 2, y), text, font=f, anchor='mm', fill=fill,
                   stroke_width=max(1, int(11 * scale)), stroke_fill=(21, 12, 8, alpha))
        img = Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
    return img


# ---------------------------------------------------------------- main
def main():
    frames_by_shot = {}
    for name in ('a_smile', 'b_open', 'b2_blink', 'd_stare'):
        frames_by_shot[name] = interpolate(name, extract(name))
    frames_by_shot['c_fixed'] = interpolate('c_fixed', patch_shot_c(extract('c_react')))

    out = WORK / 'out'
    out.mkdir(parents=True, exist_ok=True)
    for n in range(int(DUR * FPS)):
        t = n / FPS
        # motion blur only where the camera whips
        samples = 6 if 4.0 <= t < 4.22 else 1
        acc = None
        for s in range(samples):
            ts = t + ((s + 0.5) / samples - 0.5) * (0.6 / FPS) if samples > 1 else t
            img, z, cx, cy = render_source(frames_by_shot, ts)
            f = np.asarray(crop_scale(img, z, cx, cy)).astype(np.float32)
            acc = f if acc is None else acc + f
        frame = Image.fromarray((acc / samples).astype(np.uint8))
        frame = frame.filter(ImageFilter.UnsharpMask(radius=2.2, percent=60, threshold=2))
        frame = grade(frame)
        frame = draw_captions(frame, t)
        frame.save(out / f'f_{n:04d}.png')
    print(f'wrote {int(DUR * FPS)} frames to {out}')


if __name__ == '__main__':
    main()
