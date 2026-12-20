#!/usr/bin/env python3
"""Home-screen key art for a built game (SKILL.md standard 13, references/ui.md section 7).

The home screen is a still picture, not a live 3D scene. This script bakes it from the game itself:

  1. hero layer  - the engine's keyArt() renders the hero, a halo of the squad's units, a mount and companions on black and on white;
                   the pair gives an exact premultiplied alpha. Bloom, rim light, an aura and cloud wisps are added here.
  2. background  - a painted scene in the theme's colours, one for landscape and one for portrait: sky, light rays, karst pillars,
                   pagodas, floating islands, a sea of clouds, birds, a blossom branch and petals (all procedural).
  3. logo        - the game title in gold with bevel, outline, glow, a seal stamp and the subtitle.

Output goes next to the theme as <theme>.art/ (land.webp, port.webp, hero.webp, logo.webp, art.json). build_game.py embeds it
automatically; the engine then shows the still art on the home screen, frames the hero cut-out between the menu panels, and stops
drawing 3D until a run starts.

usage:  python3 scripts/key_art.py out/<game>.html assets/themes/<theme>.js [--preview out/keyart_preview.jpg]
The art style is read from the theme: environment colours, and an optional `keyArt` block (see references/theme-schema.md).
"""
import sys, os, json, math, base64, io, argparse, pathlib, subprocess

def need(mod, pip):
    try: return __import__(mod)
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', pip], check=False)
        return __import__(mod)
np = need('numpy', 'numpy'); cv2 = need('cv2', 'opencv-python-headless'); need('PIL', 'pillow')
from PIL import Image, ImageDraw, ImageFont

RNG = np.random.default_rng(7)

# ---------------------------------------------------------------- helpers
def hexc(h, a=None):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
    return c if a is None else np.array([*c, a], np.float32)
def mix(a, b, t): return a + (b - a) * t
def smooth(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def blur(img, s):
    if s <= 0: return img
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(img, (k, k), s)
def fbm(h, w, scale, octaves=5, seed=0, aspect=(1, 1)):
    """smooth fractal noise in [0,1]; scale = size of the largest feature in px; aspect stretches it (x, y)."""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        sx = max(2, int(w / (scale * aspect[0]) * 2 ** o) + 2); sy = max(2, int(h / (scale * aspect[1]) * 2 ** o) + 2)
        out += cv2.resize(r.random((sy, sx), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= .5
    out /= tot; return np.clip((out - out.mean()) / (out.std() * 3.2 + 1e-6) + .5, 0, 1)
def noise1d(n, scale, seed=0, octaves=4):
    r = np.random.default_rng(seed); x = np.zeros(n, np.float32); amp = 1
    for o in range(octaves):
        k = max(2, int(n / scale * 2 ** o) + 2); x += np.interp(np.linspace(0, k - 1, n), np.arange(k), r.random(k)) * amp; amp *= .5
    return (x - x.min()) / (x.max() - x.min() + 1e-6)
def over(dst, rgb, a):
    """composite straight-alpha colour (rgb: HxWx3 or 3, a: HxW) over dst in place"""
    a = a[..., None]; dst *= (1 - a); dst += rgb * a; return dst
def poly_mask(h, w, pts, ss=1):
    m = np.zeros((h * ss, w * ss), np.uint8); p = (np.asarray(pts, np.float32) * ss * 16).astype(np.int32)
    cv2.fillPoly(m, [p], 255, lineType=cv2.LINE_AA, shift=4)
    m = m.astype(np.float32) / 255
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA) if ss > 1 else m
def ellipse_mask(h, w, cx, cy, rx, ry, ang=0):
    m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (int(cx * 16), int(cy * 16)), (max(1, int(rx * 16)), max(1, int(ry * 16))), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255

# ---------------------------------------------------------------- background
def paint_villain(img, W, H, vil, place, pal, horizon):
    """the boss as a huge hazy silhouette in the sky: darkened, tinted toward the sky behind it, glows kept bright, a dark aura around it"""
    rgb, a = vil; vh, vw = a.shape; th = int(place['h'] * H); tw = int(vw * th / vh)
    if th < 8 or tw < 8: return img
    rgb = cv2.resize(rgb, (tw, th), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (tw, th), interpolation=cv2.INTER_AREA)
    x0 = int(place['x'] * W - tw / 2); y0 = int(place['y'] * H - th / 2)
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + tw), min(H, y0 + th)
    if xe <= xs or ye <= ys: return img
    rgb = rgb[ys - y0:ye - y0, xs - x0:xe - x0]; a = a[ys - y0:ye - y0, xs - x0:xe - x0]
    bg = img[ys:ye, xs:xe]; lum = rgb.max(axis=2); sat = rgb.max(axis=2) - rgb.min(axis=2)
    hot = np.clip((lum - .72) / .25, 0, 1) * np.clip(sat * 2.5, 0, 1)           # eyes, fox fire, runes stay lit
    yy = np.mgrid[ys:ye, xs:xe][0].astype(np.float32) / H
    fade = 1 - smooth(horizon - .2, horizon + .05, yy)                         # it sinks into the haze toward the horizon
    hz = np.clip(place.get('haze', .45) + (1 - fade) * .4, 0, .95) * (1 - .75 * hot)
    sil = pal.get('silhouette', 0.); det = rgb * (.38 * (1 - sil) + .1 * sil) + pal['villainTint'] * (.15 + .35 * sil)
    col = mix(det, bg * .55 + pal['villainTint'] * .22, hz[..., None]) + rgb * hot[..., None] * 1.15
    # a dark aura hugging the silhouette and a faint rim of sky light
    aura = blur(a, H * .02) * (1 - a) * .55 * fade
    out = img.copy(); reg = out[ys:ye, xs:xe]
    over(reg, pal['villainAura'], aura)
    over(reg, col, a * (.25 + .75 * fade))
    rim = np.clip(a - np.roll(a, int(H * .004) + 1, 0), 0, 1) * fade
    reg += pal['warm'][None, None, :] * (blur(rim, 1.5) * .35)[..., None]
    return out

def villain_layer(rgb, a, eyes, pal, V):
    """the boss as its own RGBA layer for the menu: darkened and tinted toward the sky, glows kept lit, a warm rim on top,
    a dark aura around it, and the lower body fading out (it sinks into the cloud sea). Returns the layer and its face box
    (normalised), found around the projected eyes, or the top of the silhouette when the model has none."""
    H0, W0 = a.shape; sil = min(.5, pal.get('silhouette', .4)); haze = min(.35, float(V.get('haze', .3)))
    lum = rgb.max(axis=2); sat = rgb.max(axis=2) - rgb.min(axis=2); hot = np.clip((lum - .7) / .25, 0, 1) * np.clip(sat * 2.5, 0, 1)
    yy = np.mgrid[0:H0, 0:W0][0].astype(np.float32) / H0
    sky = mix(pal['skyMid'], pal['skyHorizon'], .35); tint = pal['villainTint']
    det = rgb * (.66 * (1 - sil) + .3 * sil) + tint * (.06 + .22 * sil)
    hz = np.clip(haze * (.55 + .9 * yy ** 2), 0, .8) * (1 - .8 * hot)
    col = mix(det, sky * .7 + tint * .3, hz[..., None]) + rgb * hot[..., None] * 1.1
    rim = np.clip(a - np.roll(a, max(2, int(H0 * .006)), 0), 0, 1); col = col + pal['warm'] * (blur(rim, 2) * .45)[..., None]
    a2 = a * (1 - smooth(.5, .97, yy))                                       # the lower body dissolves into the haze
    pad = int(H0 * .05); P = lambda m: np.pad(m, ((pad, pad), (pad, pad)) + ((0, 0),) * (m.ndim - 2))
    col, a2, a = P(col), P(a2), P(a); H, W = a.shape
    aura = blur(a2, H * .018) * (1 - a2) * .5
    out_a = a2 + aura * (1 - a2); out_rgb = (col * a2[..., None] + pal['villainAura'] * (aura * (1 - a2))[..., None]) / np.maximum(out_a[..., None], 1e-4)
    out_rgb = painterly(np.clip(out_rgb, 0, 1), .35)
    # the face: around the eyes (spread d), up to the top of the head, down past the chin
    face = None
    if len(eyes) >= 2:
        ex = np.array([e[0] * W0 + pad for e in eyes]); ey = np.array([e[1] * H0 + pad for e in eyes]); o = np.argsort(ey)[:2]
        cx, cy = ex[o].mean(), ey[o].mean(); d = max(abs(ex[o[0]] - ex[o[1]]), W0 * .04)
        cols = a[:, int(max(0, cx - d)):int(min(W, cx + d))].max(axis=1); top = cy
        for y in range(int(cy), -1, -1):
            if cols[y] > .15: top = y
            elif cy - y > d * .4: break
        face = [(cx - d * 1.45) / W, top / H, (cx + d * 1.45) / W, (cy + d * 1.05) / H]
    if face is None:
        ys, xs = np.where(a > .3); y0, y1 = ys.min(), ys.max(); x0, x1 = xs.min(), xs.max(); cx = (x0 + x1) / 2; hw = (x1 - x0) * .22
        face = [(cx - hw) / W, y0 / H, (cx + hw) / W, (y0 + (y1 - y0) * .32) / H]
    face = [float(np.clip(v, 0, 1)) for v in face]
    ys, xs = np.where(out_a > .02); y1 = ys.max() + 4
    lay = np.dstack([np.clip(out_rgb, 0, 1), np.clip(out_a, 0, 1)])[:y1]
    face[1] *= H / y1; face[3] *= H / y1
    return lay, face

def paint_streaks(img, W, H, pal, seed, src, n=14, portrait=False):
    """flying-sword light: thin comet streaks across the sky, all heading toward the hero"""
    r = np.random.default_rng(seed); lay = np.zeros((H, W), np.float32); heads = np.zeros((H, W), np.float32)
    for k in range(n):
        sx = r.uniform(.02, .45) * W if not portrait else r.uniform(.0, 1.0) * W; sy = r.uniform(.04, .34) * H if not portrait else r.uniform(.02, .2) * H
        tx, ty = src[0] * W + r.normal(0, .06) * W, src[1] * H + r.normal(0, .05) * H
        L = r.uniform(.07, .16) * W; ang = math.atan2(ty - sy, tx - sx); hx, hy = sx + math.cos(ang) * L, sy + math.sin(ang) * L
        steps = 24; wmax = r.uniform(1.6, 3.2) * W / 1920
        for i in range(steps):
            t0, t1 = i / steps, (i + 1) / steps
            p0 = (int(sx + (hx - sx) * t0), int(sy + (hy - sy) * t0)); p1 = (int(sx + (hx - sx) * t1), int(sy + (hy - sy) * t1))
            cv2.line(lay, p0, p1, float(t1 ** 2), max(1, int(wmax * (.3 + .7 * t1))), cv2.LINE_AA)
        # the sword itself at the head: a short bright sliver
        cv2.line(heads, (int(hx - math.cos(ang) * 10 * W / 1920), int(hy - math.sin(ang) * 10 * W / 1920)), (int(hx + math.cos(ang) * 6 * W / 1920), int(hy + math.sin(ang) * 6 * W / 1920)), 1.0, max(1, int(wmax)), cv2.LINE_AA)
    glow = blur(lay, W * .004) * 1.2 + blur(heads, W * .005) * 3 + blur(lay, W * .012) * .8
    return np.clip(img + pal['streak'][None, None, :] * np.clip(lay * .55 + heads + glow, 0, 1.5)[..., None], 0, 1.2)

def paint_background(W, H, pal, portrait=False, sun=(.52, .36), seed=1, villain=None, vplace=None, streaks=0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); Y = yy / H; X = xx / W
    top, mid, hor, warm = pal['skyTop'], pal['skyMid'], pal['skyHorizon'], pal['warm']
    horizon = .56 if portrait else .63
    # sky: three-stop gradient + a broad warm glow on the horizon under the sun
    sky = np.where((Y < horizon * .62)[..., None], mix(top, mid, smooth(0, horizon * .62, Y)[..., None]), mix(mid, hor, smooth(horizon * .62, horizon, Y)[..., None]))
    sx, sy = sun; d2 = ((X - sx) * (W / H if not portrait else 1)) ** 2 + (Y - horizon * .95) ** 2
    sky = sky + warm * (np.exp(-d2 / .09) * .55)[..., None]
    img = sky.astype(np.float32)
    # high cirrus streaks
    ci = fbm(H, W, W * .28, 5, seed + 1, aspect=(1, .16)); ci = smooth(.55, .85, ci) * (1 - smooth(horizon * .45, horizon * .9, Y)) * .35
    img = over(img, mix(hor, np.ones(3, np.float32), .6), ci)
    # light rays from behind the hero
    ang = np.arctan2(Y - sy, (X - sx) * (W / H)); rr = np.sqrt(((X - sx) * (W / H)) ** 2 + (Y - sy) ** 2)
    rays = np.interp((ang + np.pi) / (2 * np.pi) * 1024, np.arange(1024), noise1d(1024, 40, seed + 2) ** 3)
    rays = rays * np.exp(-rr * 1.8) * smooth(0, .08, rr)
    img = img + warm * (blur(rays.astype(np.float32), 3) * .55)[..., None]
    # the villain looms in the sky behind everything else
    if villain is not None and vplace: img = paint_villain(img, W, H, villain, vplace, pal, horizon)
    if streaks: img = paint_streaks(img, W, H, pal, seed + 7, sun, n=streaks, portrait=portrait)
    # far range on the horizon
    ridge = (horizon - .015 - noise1d(W, W * .12, seed + 3) * .06 - noise1d(W, W * .03, seed + 4) * .012) * H
    far = smooth(-2, 2, yy - ridge[None, :]); farc = mix(pal['far'], hor, .35)
    img = over(img, farc, far * .95)
    # karst pillars in three depths: far ones small and hazy, near ones tall and dark; pagodas on two of them
    layers = [(.0, .55), (.45, .78), (.8, 1.0)]
    for li, (t0, t1) in enumerate(layers):
        depth = (t0 + t1) / 2; n = 4 if li == 0 else 3
        xs = [.06, .2, .8, .94] if not portrait else [.03, .16, .84, .97]
        rng = np.random.default_rng(seed * 10 + li)
        for k in range(n):
            side = -1 if k % 2 == 0 else 1
            base_x = (rng.uniform(.04, .2) if side < 0 else rng.uniform(.8, .96)) + (li - 1) * .05 * -side
            if portrait: base_x = rng.uniform(.0, .22) if side < 0 else rng.uniform(.78, 1.0)
            topy = (horizon * (.2 + .55 * (1 - depth)) + rng.uniform(-.06, .06)) * (1 if not portrait else .85)
            width = (.035 + .05 * depth) * (W if not portrait else W * 1.5) * rng.uniform(.8, 1.25)
            paint_pillar(img, W, H, base_x * W, topy * H, (horizon + .14) * H, width, depth, pal, seed * 100 + li * 10 + k,
                         sunx=sx * W, pagoda=(li == 1 and k in (0, 1)), lights=pal)
        # mist at the pillar bases between depth layers
        mist = smooth(horizon - .05 + depth * .05, horizon + .12 + depth * .05, Y) * (1 - smooth(horizon + .12 + depth * .05, horizon + .3, Y))
        mist *= .35 + .4 * fbm(H, W, W * .2, 3, seed + 20 + li, aspect=(1, .3))
        img = over(img, mix(hor, np.ones(3, np.float32), .5), mist * .55)
    # floating islands
    for k, (fx, fy, fs) in enumerate([(.3, .5, .045), (.72, .46, .035), (.62, .56, .025)] if not portrait else [(.25, .36, .07), (.78, .31, .055)]):
        paint_island(img, W, H, fx * W, fy * H, fs * W * (1 if not portrait else 1.3), pal, seed + 40 + k)
    # birds
    for k in range(7):
        bx = (.6 + .14 * RNG.random()) * W if not portrait else (.55 + .3 * RNG.random()) * W
        by = (.18 + .12 * RNG.random()) * H if not portrait else (.08 + .08 * RNG.random()) * H
        s = (4 + 5 * RNG.random()) * W / 1920
        pts = np.array([[bx - s * 2.2, by - s * .6], [bx - s * 1.0, by - s * .9], [bx, by], [bx + s * 1.0, by - s * .9], [bx + s * 2.2, by - s * .6], [bx + s * 1.0, by - s * .5], [bx, by + s * .35], [bx - s * 1.0, by - s * .5]])
        img = over(img, mix(pal['far'], np.zeros(3, np.float32), .35), poly_mask(H, W, pts, 2) * .75)
    # sea of clouds: bands of billows, back to front, brighter in front
    sea0 = horizon + (.06 if not portrait else .04)
    bands = 5
    for b in range(bands):
        t = b / (bands - 1); base = (sea0 + t * (1.02 - sea0)) * H; size = (.018 + .05 * t) * (W if not portrait else W * 1.6)
        paint_cloud_band(img, W, H, base, size, t, pal, seed + 60 + b, sunx=sx * W)
    # blossom branch from the top-left corner and drifting petals
    paint_branch(img, W, H, pal, seed + 80, portrait)
    img = petals(img, W, H, pal, seed + 90, n=int(pal.get('petals', 110) * (W * H) / (1920 * 1080)))
    return img

def paint_pillar(img, W, H, cx, topy, boty, width, depth, pal, seed, sunx, pagoda=False, lights=None):
    r = np.random.default_rng(seed); ny = 80
    ys = np.linspace(topy, boty, ny); t = (ys - topy) / (boty - topy)
    lean = (noise1d(ny, 30, seed) - .5) * width * .5
    wv = width * (.55 + .45 * smooth(0, .25, t)) * (.85 + .3 * noise1d(ny, 12, seed + 1))
    left = cx + lean - wv / 2 - noise1d(ny, 6, seed + 2) * width * .12
    right = cx + lean + wv / 2 + noise1d(ny, 6, seed + 3) * width * .12
    cap = [(cx + lean[0] + math.cos(a) * wv[0] / 2 * (1 + .25 * r.random()), topy - math.sin(a) * wv[0] * .35 * (.6 + .6 * r.random())) for a in np.linspace(0, math.pi, 9)]
    pts = list(zip(right, ys)) + list(zip(left[::-1], ys[::-1])) + cap[::-1][1:-1]
    m = poly_mask(H, W, pts, 2)
    x0, x1 = int(max(0, left.min() - 4)), int(min(W, right.max() + 4)); y0 = int(max(0, topy - wv[0] * .5)); y1 = int(min(H, boty))
    if x1 <= x0 or y1 <= y0: return
    sub = m[y0:y1, x0:x1]; hh, ww = sub.shape; yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); gx = (xx + x0 - cx) / (width * .6)
    nx = np.clip(gx, -1, 1); nz = np.sqrt(np.clip(1 - nx * nx, 0, 1)); lx = (.75 if sunx > cx else -.75)
    lit = np.clip(nx * lx + nz * .62, 0, 1); rimv = np.clip(np.abs(nx) - .75, 0, 1) * 2.5 * (np.sign(nx) == np.sign(lx))
    near, far, hor = pal['rock'], pal['far'], pal['skyHorizon']
    base = mix(near * .5, near * 1.22, lit[..., None]) + pal['warm'] * (rimv * .35)[..., None]
    stri = fbm(hh, ww, max(8, width * .16), 4, seed + 5, aspect=(.22, 2.8)); base *= (.76 + .4 * stri)[..., None]
    ledge = smooth(.78, .9, fbm(hh, ww, max(10, width * .3), 3, seed + 8, aspect=(2.5, .25))); base *= (1 - .25 * ledge)[..., None]
    moss = smooth(.6, .8, fbm(hh, ww, max(6, width * .2), 3, seed + 6)) * (1 - smooth(0, .35, (yy + y0 - topy) / (boty - topy))) * .6
    base = mix(base, pal['moss'] * (.8 + .4 * lit[..., None]), moss[..., None])
    haze = np.clip((1 - depth) * .75 + smooth(.55, 1, (yy + y0 - topy) / (boty - topy)) * .5, 0, .92)
    col = mix(base, mix(far, hor, .4), haze[..., None])
    region = img[y0:y1, x0:x1]; over(region, col, sub)
    # vegetation on top: dark tree clumps, a few pink blossom trees
    for k in range(int(4 + 3 * depth)):
        u = r.uniform(.1, .9); px = cx + lean[0] + (u - .5) * wv[0] * .9; py = topy - math.sin(u * math.pi) * wv[0] * .28
        s = width * r.uniform(.08, .16)
        c = pal['blossom'] if r.random() < .25 else pal['tree']
        c = mix(c * (.8 + .3 * depth), mix(far, hor, .4), (1 - depth) * .7)
        mm = ellipse_mask(H, W, px, py - s * .6, s, s * .75); over(img, c, mm)
        over(img, mix(c, np.ones(3, np.float32), .25), ellipse_mask(H, W, px - s * .25, py - s * .9, s * .45, s * .3) * .6)
    if pagoda: paint_pagoda(img, W, H, cx + lean[0], topy - wv[0] * .2, width * .55, depth, pal, seed + 7)

def paint_pagoda(img, W, H, cx, by, w, depth, pal, seed, tiers=4):
    roof, body, gold = pal['roof'], pal['red'], pal['gold']; haze = mix(pal['far'], pal['skyHorizon'], .4); k = (1 - depth) * .45
    y = by; tw = w
    for i in range(tiers):
        bh = tw * .32; bw = tw * .55
        bodym = poly_mask(H, W, [(cx - bw / 2, y), (cx + bw / 2, y), (cx + bw / 2, y - bh), (cx - bw / 2, y - bh)], 2)
        over(img, mix(body, haze, k), bodym)
        for j in range(3):   # windows glow
            wx = cx + (j - 1) * bw * .3; over(img, mix(pal['lamp'], haze, k * .5), ellipse_mask(H, W, wx, y - bh * .5, bw * .06, bh * .18))
        y -= bh; rh = tw * .16; ew = tw * .62
        rp = [(cx - ew * 1.08, y - rh * .05), (cx - ew * .9, y + rh * .1), (cx, y + rh * .02), (cx + ew * .9, y + rh * .1), (cx + ew * 1.08, y - rh * .05), (cx + ew * .7, y - rh * .6), (cx, y - rh * 1.1), (cx - ew * .7, y - rh * .6)]
        over(img, mix(roof, haze, k), poly_mask(H, W, rp, 2))
        over(img, mix(gold, haze, k), poly_mask(H, W, [(cx - ew * 1.08, y - rh * .05), (cx - ew * .9, y + rh * .1), (cx, y + rh * .02), (cx + ew * .9, y + rh * .1), (cx + ew * 1.08, y - rh * .05), (cx, y - rh * .12)], 2) * .8)
        y -= rh * .8; tw *= .8
    over(img, mix(gold, haze, k), poly_mask(H, W, [(cx - w * .03, y), (cx + w * .03, y), (cx, y - w * .35)], 2))
    g = np.zeros((H, W), np.float32); cv2.circle(g, (int(cx), int(by - w * .6)), int(w * .9), 1.0, -1, cv2.LINE_AA)
    img += pal['lamp'] * (blur(g, w * .5) * .08)[..., None]

def paint_island(img, W, H, cx, cy, s, pal, seed):
    r = np.random.default_rng(seed); n = 24
    top = [(cx + math.cos(a) * s * (1 + .12 * r.random()), cy + math.sin(a) * s * .18) for a in np.linspace(math.pi, 0, n)]
    bot = [(cx + s * (1 - u) * math.cos(math.pi * u) * .9, cy + s * (.15 + 1.2 * math.sin(math.pi * u * .5)) * (1 - u * .5)) for u in np.linspace(0, 1, n)]
    bot = [(cx + s * x, cy + s * y) for x, y in [(1, .1), (.8, .45), (.5, .8), (.15, 1.25), (0, 1.4), (-.2, 1.15), (-.55, .75), (-.85, .4), (-1, .1)]]
    m = poly_mask(H, W, top + bot, 2); haze = mix(pal['far'], pal['skyHorizon'], .45)
    rock = mix(pal['rock'] * .9, haze, .45); over(img, rock, m)
    sh = poly_mask(H, W, [(cx - s, cy + s * .1), (cx + s, cy + s * .1), (cx + s * .1, cy + s * 1.4)], 2); over(img, rock * .78, sh * m * .6)
    gm = poly_mask(H, W, [(cx + math.cos(a) * s * 1.02, cy + math.sin(a) * s * .2 + 2) for a in np.linspace(0, 2 * math.pi, 30)], 2)
    over(img, mix(pal['moss'], haze, .35), gm)
    for k in range(3):
        px = cx + (r.random() - .5) * s * 1.2; ts = s * r.uniform(.18, .3)
        c = mix(pal['blossom'] if k == 0 else pal['tree'], haze, .35)
        over(img, c, ellipse_mask(H, W, px, cy - ts * .7, ts, ts * .8))

def paint_cloud_band(img, W, H, base, size, t, pal, seed, sunx):
    """a row of cloud puffs lit like spheres (height field -> normals -> sun light), so each puff has a lit top and a blue underside"""
    r = np.random.default_rng(seed); hor = pal['skyHorizon']
    lit = mix(mix(hor, np.ones(3, np.float32), .6), pal['cloudLit'] * 1.03, t) * (1 - pal['backlit'] * t)
    shade = mix(mix(pal['cloudShade'] * .9, hor, .3), pal['cloudShade'] * .7, t)
    y0b = int(max(0, base - size * 3.4)); hf = np.zeros((H - y0b, W), np.float32)
    def puff(px, py, rad):
        x0, x1 = int(max(0, px - rad)), int(min(W, px + rad + 1)); ya, yb = int(max(y0b, py - rad)), int(min(H, py + rad + 1))
        if x1 <= x0 or yb <= ya: return
        yy, xx = np.mgrid[ya:yb, x0:x1].astype(np.float32); cap = np.sqrt(np.clip(rad * rad - (xx - px) ** 2 - (yy - py) ** 2, 0, None))
        sub = hf[ya - y0b:yb - y0b, x0:x1]; np.maximum(sub, np.where(cap > 0, cap + (base - py) * .35, 0), out=sub)
    x = -size
    while x < W + size:
        rad = size * r.uniform(.75, 1.45); cy = base - rad * r.uniform(.15, .55); puff(x, cy, rad)
        if r.random() < .45: puff(x + rad * r.uniform(-.4, .4), cy - rad * r.uniform(.3, .6), rad * r.uniform(.4, .65))   # small puffs riding on top
        x += rad * r.uniform(.65, 1.05)
    yrow = np.arange(y0b, H, dtype=np.float32)[:, None]
    body = np.where(yrow >= base, size * .9 + (yrow - base) * .05, 0) * np.ones((1, W), np.float32); hf = np.maximum(hf, body)
    hs = blur(hf, max(1, size * .04)); gy, gx = np.gradient(hs)
    n = np.dstack([-gx, -gy, np.ones_like(hs)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    xs = np.arange(W, dtype=np.float32)[None, :]
    L = np.dstack([np.clip((sunx - xs) / W, -.5, .5) * np.ones_like(hs) * .6, -.75 * np.ones_like(hs), .55 * np.ones_like(hs)]); L /= np.linalg.norm(L, axis=2, keepdims=True)
    lam = np.clip((n * L).sum(axis=2), 0, 1); lam = .12 + .88 * lam ** 1.25
    ao = np.clip((hs - blur(hs, size * .7)) / (size * .35) + .75, 0, 1); lam *= .55 + .45 * ao          # crevices between puffs stay in shadow
    col = mix(shade[None, None, :] * np.ones_like(n), lit[None, None, :] * np.ones_like(n), lam[..., None])
    edge = np.clip(hs / (size * .25), 0, 1); rim = np.clip(1 - edge, 0, 1) * (hs > .5) * (.25 + .5 * pal['backlit'])
    col = col + rim[..., None] * pal['warm'] * .6
    tex = fbm(H - y0b, W, max(10, size * .45), 3, seed + 3); col *= (.96 + .08 * tex)[..., None]
    a = smooth(0, 2.5, hf)
    over(img[y0b:], col, a * (.94 + .06 * t))

def paint_branch(img, W, H, pal, seed, portrait):
    r = np.random.default_rng(seed); bark = pal['bark']; S = W / 1920 * (1.5 if portrait else 1) * pal.get('branch', 1.)
    segs, tips = [], []
    def grow(x, y, ang, length, thick, depth):
        n = max(3, int(length / (24 * S))); px, py = x, y; pts = []
        for i in range(n):
            ang += r.normal(0, .09) - .015 * math.sin(ang); nx, ny = px + math.cos(ang) * length / n, py + math.sin(ang) * length / n
            th = thick * (1 - .6 * i / n); segs.append((px, py, nx, ny, th)); pts.append((nx, ny, ang, th)); px, py = nx, ny
        tips.append((px, py))
        if depth <= 0: return
        for k, frac in enumerate(sorted(r.uniform(.25, .85, 2 + depth))):
            qx, qy, qa, qt = pts[min(len(pts) - 1, int(frac * len(pts)))]
            side = 1 if k % 2 == 0 else -1
            grow(qx, qy, qa + side * r.uniform(.45, .9), length * r.uniform(.3, .5), qt * .62, depth - 1)
    if pal.get('branch', 1.) <= 0: return
    grow(-10 * S, 70 * S, .12 - (1 - pal.get('branch', 1.)) * .35, 460 * S, 22 * S, 3)
    m = np.zeros((H, W), np.float32)
    for x0, y0, x1, y1, th in segs: cv2.line(m, (int(x0 * 4), int(y0 * 4)), (int(x1 * 4), int(y1 * 4)), 1.0, max(1, int(th)), cv2.LINE_AA, 2)
    m = np.clip(m, 0, 1); over(img, bark, m)
    over(img, mix(bark, pal['warm'], .5), np.clip(m - np.roll(m, int(3 * S) + 1, 0), 0, 1) * .55)     # lit top edge
    def flower(fx, fy, fs):
        # Draw only the affected patch; full-frame masks for every petal are quadratic waste.
        pad = math.ceil(fs * 1.7 + 2)
        x0, x1 = max(0, math.floor(fx)-pad), min(W, math.ceil(fx)+pad)
        y0, y1 = max(0, math.floor(fy)-pad), min(H, math.ceil(fy)+pad)
        if x1 <= x0 or y1 <= y0: return
        patch = img[y0:y1, x0:x1]; h, w = patch.shape[:2]; fx -= x0; fy -= y0
        c = mix(pal['blossom'], np.ones(3, np.float32), r.uniform(0, .5)); a0 = r.uniform(0, 72)
        for q in range(5):
            a = math.radians(a0 + q * 72)
            over(patch, c, ellipse_mask(h, w, fx + math.cos(a)*fs*.55, fy + math.sin(a)*fs*.55, fs*.5, fs*.36, math.degrees(a))*.97)
        over(patch, pal['blossomCore'], ellipse_mask(h,w,fx,fy,fs*.22,fs*.22))
        over(patch, hexc('#fff3b0'), ellipse_mask(h,w,fx,fy,fs*.09,fs*.09))
    for (bx, by) in tips + [(x1, y1) for (_, _, x1, y1, th) in segs[::4] if th < 10 * S]:
        for k in range(r.integers(2, 5)):
            flower(bx + r.normal(0, 13 * S), by + r.normal(0, 10 * S), r.uniform(9, 15) * S)

def petals(img, W, H, pal, seed, n=110):
    r = np.random.default_rng(seed); layer = np.zeros_like(img); a = np.zeros((H, W), np.float32)
    for k in range(n):
        x, y = r.uniform(0, W), r.uniform(0, H); s = r.uniform(3, 9) * W / 1920 * (1 + 2.2 * (r.random() < .12))
        m = ellipse_mask(H, W, x, y, s, s * .55, r.uniform(0, 180))
        if s > 12 * W / 1920: m = blur(m, s * .35) * .7
        c = mix(pal['blossom'], np.ones(3, np.float32), r.uniform(.1, .5)); layer = layer * (1 - m[..., None]) + c * m[..., None]; a = np.maximum(a, m * .85)
    return over(img, layer / np.maximum(a[..., None], 1e-3) * (a[..., None] > 0), a)

# ---------------------------------------------------------------- hero layer
def hero_layer(K, A, meta, pal, scale=1.0):
    """K: premultiplied RGB on black, A: alpha. Returns straight RGBA float with aura, rim, bloom and cloud wisps, cropped."""
    H, W = A.shape; out_rgb = K.copy(); out_a = A.copy()
    head, feet = meta['head'], meta['feet']; cx = W * .5; hy, fy = head[1] * H, feet[1] * H; hh = fy - hy
    # how wide the figures are (hero, companions, mount; not sparkles): the cloud bed under them is no wider
    sol = (A > .35).astype(np.uint8); n_, lab, st_, _ = cv2.connectedComponentsWithStats(sol, 8); big = [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= sol.sum() * .004]
    fig_half = max([max(cx - st_[i, 0], st_[i, 0] + st_[i, 2] - cx) for i in big] or [hh * .7])
    # rim light from above/behind: top edges of the silhouette catch the sun
    sh = np.roll(A, int(hh * .012) + 2, 0); rim = np.clip(A - sh, 0, 1); rim = blur(rim, 1.2) * A
    out_rgb += pal['rim'] * (rim * .7)[..., None]
    # bloom from bright parts (blades, glows)
    lum = K.max(axis=2); sat = K.max(axis=2) - K.min(axis=2)
    br = (np.clip((lum - .93) / .07, 0, 1) * np.clip(.25 + sat * 3, 0, 1))[..., None] * K     # only hot, coloured glows bloom (not the white robe)
    bl = blur(br, hh * .01) * .45 + blur(br, hh * .035) * .3 + blur(br, hh * .1) * .18
    out_rgb += bl; out_a = np.clip(out_a + bl.max(axis=2), 0, 1)
    # motion trails behind every sword of the stream (opposite to its flight), additive light
    if meta.get('streams'):
        tr = np.zeros((H, W), np.float32)
        for st in meta['streams']:
            px, py = st['p'][0] * W, st['p'][1] * H; dx, dy = st['d'][0] * W, st['d'][1] * H; ln = math.hypot(dx, dy) + 1e-6
            ux, uy = dx / ln, dy / ln; L = hh * .28; steps = 20
            for i in range(steps):
                t0, t1 = i / steps, (i + 1) / steps
                q0 = (int(px - ux * L * t0), int(py - uy * L * t0)); q1 = (int(px - ux * L * t1), int(py - uy * L * t1))
                cv2.line(tr, q0, q1, float((1 - t0) ** 1.5), max(1, int(hh * .006 * (1 - t0 * .7))), cv2.LINE_AA)
        trg = blur(tr, hh * .004) + blur(tr, hh * .012) * .8
        out_rgb += pal['streak'] * (trg * .9)[..., None]; out_a = np.clip(out_a + np.clip(trg, 0, 1) * .85, 0, 1)
    # aura behind: a warm radial glow centred on the chest, plus a soft disc of light
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ay = hy + hh * .32
    d = np.sqrt((xx - cx) ** 2 + (yy - ay) ** 2) / (hh * .9)
    win = smooth(0, .14, np.minimum(xx, W - 1 - xx) / W) * smooth(0, .14, np.minimum(yy, H - 1 - yy) / H)
    aura = (np.exp(-d ** 2 * 4.5) * .62 + np.exp(-d ** 2 * 16) * .3) * win
    aura_rgb = mix(pal['warm'], np.ones(3, np.float32), np.clip(np.exp(-d ** 2 * 6), 0, 1)[..., None])
    # composite hero (premultiplied) over aura (straight) -> premultiplied
    pre = out_rgb + aura_rgb * (aura * (1 - out_a))[..., None]; a = out_a + aura * (1 - out_a)
    # sparkles around the halo
    r = np.random.default_rng(5); sp = np.zeros((H, W), np.float32)
    for k in range(70):
        ang = r.uniform(math.pi * .95, math.pi * 2.05); rad = hh * r.uniform(.5, .95)
        x, y = cx + math.cos(ang) * rad, ay + math.sin(ang) * rad * .9
        if 0 < x < W and 0 < y < H: cv2.circle(sp, (int(x), int(y)), int(r.uniform(1, 3.2) * hh / 900) + 1, r.uniform(.5, 1), -1, cv2.LINE_AA)
    sp = sp + blur(sp, hh * .01) * 2.5; pre += pal['spark'] * np.clip(sp, 0, 1.5)[..., None]; a = np.clip(a + np.clip(sp, 0, 1) * .8, 0, 1)
    # clouds at the feet so the mount and companions sit in the cloud sea
    cm = np.zeros((H, W), np.float32); hl = np.zeros((H, W), np.float32); base = fy + hh * (.06 if not meta.get('streams') else .1)
    half = min(hh * .78, fig_half * 1.02)   # the cloud bed sits under the hero and companions only: wider clouds only shrink the figure in the menu
    x = cx - half
    while x < cx + half:
        u = abs(x - cx) / half; rad = hh * r.uniform(.05, .09) * (1.2 - .5 * u); cy = base - rad * r.uniform(.1, .5) + u * u * hh * .06
        cv2.circle(cm, (int(x), int(cy)), int(rad), 1.0, -1, cv2.LINE_AA); cv2.circle(hl, (int(x - rad * .1), int(cy - rad * .4)), int(rad * .62), 1.0, -1, cv2.LINE_AA)
        x += rad * r.uniform(.75, 1.15)
    if not meta.get('streams'): cv2.ellipse(cm, (int(cx), int(base + hh * .05)), (int(half * .9), int(hh * .085)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    edge = np.clip(1 - ((xx - cx) / (half * 1.08)) ** 2 - ((yy - base - hh * .02) / (hh * .2)) ** 2, 0, 1) ** .5
    cm = blur(cm, hh * .005) * edge; hl = blur(hl * cm, hh * .025)
    vv = np.clip((yy - (base - hh * .08)) / (hh * .16), 0, 1)
    ccol = mix(pal['cloudLit'] * 1.02, pal['cloudShade'] * .92, (vv * (.9 if not meta.get('streams') else .45))[..., None]); ccol = mix(ccol, pal['cloudLit'] * 1.04, np.clip(hl * 1.1, 0, 1)[..., None])
    pre = pre * (1 - cm[..., None]) + ccol * cm[..., None]; a = a + cm * (1 - a)
    # crop to content
    ys, xs = np.where(a > .01); y0, y1, x0, x1 = max(0, ys.min() - 8), min(H, ys.max() + 8), max(0, xs.min() - 8), min(W, xs.max() + 8)
    pre, a = pre[y0:y1, x0:x1], a[y0:y1, x0:x1]
    rgb = np.clip(pre / np.maximum(a[..., None], 1e-4), 0, 1.2)
    m2 = {'head': [(cx - x0) / (x1 - x0), (hy - y0) / (y1 - y0)], 'feet': [(cx - x0) / (x1 - x0), (fy - y0) / (y1 - y0)], 'size': [int(x1 - x0), int(y1 - y0)]}
    # the solid part of the cut-out (the menu fits this): big connected shapes only, so sparkles and lone specks don't stretch it
    solid = (a > .35).astype(np.uint8); n_, lab, st_, _ = cv2.connectedComponentsWithStats(solid, 8)
    keep = [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= solid.sum() * .0008]
    if keep:
        X0 = min(st_[i, 0] for i in keep); Y0 = min(st_[i, 1] for i in keep); X1 = max(st_[i, 0] + st_[i, 2] for i in keep); Y1 = max(st_[i, 1] + st_[i, 3] for i in keep)
        m2['core'] = [float(X0 / (x1 - x0)), float(Y0 / (y1 - y0)), float(X1 / (x1 - x0)), float(Y1 / (y1 - y0))]
    if meta.get('box'):   # the 3D group's box inside the cut-out: what the layout check treats as "the hero"
        bx = meta['box']; c = lambda v, lo, n: float(np.clip((v - lo) / n, 0, 1))
        m2['box'] = [c(bx[0] * W, x0, x1 - x0), c(bx[1] * H, y0, y1 - y0), c(bx[2] * W, x0, x1 - x0), c(min(bx[3], feet[1] + .06) * H, y0, y1 - y0)]
    return np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]), m2

# ---------------------------------------------------------------- logo
def find_font(names=('Noto Serif CJK TC', 'Noto Serif CJK HK', 'Noto Serif CJK JP', 'Noto Sans CJK TC'), weight='Black'):
    try: lines = subprocess.run(['fc-list', ':lang=zh-tw', 'family', 'style', 'file'], capture_output=True, text=True).stdout.splitlines()
    except Exception: lines = []
    files = []
    for want in (weight, 'Heavy', 'Bold', ''):
        for l in lines:
            if want in l and any(n.split(' CJK')[0] in l for n in names): files.append(l.split(':')[0])
        if files: break
    for f in files:
        for i in range(12):
            try:
                ft = ImageFont.truetype(f, 40, index=i); fam = ' '.join(ft.getname())
                for n in names:
                    if n in fam: return f, i
            except Exception: break
    return (files[0], 0) if files else (None, 0)

def logo(title, subtitle, pal, size=230, seal='劍', colors=None, split=None):
    fpath, fidx = find_font(); ss = 2; S = size * ss
    font = ImageFont.truetype(fpath, S, index=fidx) if fpath else ImageFont.load_default()
    n = len(title); gap = int(S * .02); pad = int(S * .45)
    bb = [font.getbbox(ch) for ch in title]; cw = [b[2] - b[0] for b in bb]
    Wt = sum(cw) + gap * (n - 1) + pad * 2; Ht = int(S * 1.25) + pad * 2
    mask = Image.new('L', (Wt, Ht), 0); d = ImageDraw.Draw(mask); x = pad
    for ch, b, w in zip(title, bb, cw):
        d.text((x - b[0], pad + int(S * .08) - b[1] + int(S * .12)), ch, font=font, fill=255); x += w + gap
    M = np.asarray(mask, np.float32) / 255; H, W = M.shape; yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    ys, xs = np.where(M > .5); ty0, ty1 = ys.min(), ys.max(); v = np.clip((yy - ty0) / (ty1 - ty0), 0, 1)
    # gold: bright top, deep band in the middle, reflected light at the bottom
    def ramp(stops):
        out = np.zeros((H, W, 3), np.float32)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            sel = (v >= t0) & (v <= t1); tt = ((v - t0) / (t1 - t0))[..., None]; g = mix(hexc(c0), hexc(c1), tt); out[sel] = g[sel]
        return out
    def stops3(c):   # light, mid, dark -> a metal ramp: bright top, deep band in the middle, reflected light at the bottom
        li, mi, dk = (hexc(x) for x in c); h = lambda x: '#%02x%02x%02x' % tuple(int(max(0, min(1, q)) * 255) for q in x)
        return [(0, h(mix(li, np.ones(3, np.float32), .25))), (.3, h(mix(li, mi, .55))), (.5, h(mi)), (.62, h(dk)), (.8, h(mix(mi, dk, .25))), (1, h(mix(li, mi, .35)))]
    gold = ramp([(0, '#fffbe8'), (.32, '#ffe28c'), (.5, '#f0b445'), (.62, '#b8721e'), (.78, '#e8a43a'), (1, '#ffe7a6')])
    if colors and split:   # two-tone title (e.g. silver-blue + gold-orange): split the glyph mask at the boundary character
        xb = pad + sum(cw[:split]) + gap * (split - .5); xx_ = np.mgrid[0:H, 0:W][1].astype(np.float32)
        wA = np.clip((xb - xx_) / (S * .02) + .5, 0, 1)[..., None]
        gold = ramp(stops3(colors[0])) * wA + ramp(stops3(colors[1])) * (1 - wA)
    # bevel: distance to the glyph edge as height, lit from the upper left
    dist = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5); hgt = np.clip(dist / (S * .035), 0, 1); hgt = blur(hgt, S * .006)
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3)
    shade = np.clip(-(gx * -.6 + gy * -.8) * 6, -1, 1)
    face = gold * (1 + .45 * shade[..., None]) + np.clip(shade, 0, 1)[..., None] * .25
    sheen = np.exp(-((np.mgrid[0:H, 0:W][1] / W - .3) * 3 - (v - .3) * 1.5) ** 2 * 18) * (.35 if not colors else .18); face += sheen[..., None] * M[..., None]
    # strokes: dark inner outline, thin gold outer line, then a soft warm glow and a shadow
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    o1 = cv2.dilate(M, k(int(S * .035))); o2 = cv2.dilate(M, k(int(S * .05))); o3 = cv2.dilate(M, k(int(S * .062)))
    o1, o2, o3 = blur(o1, 1.2), blur(o2, 1.2), blur(o3, 1.2)
    rgb = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32)
    shadow = blur(np.roll(o3, int(S * .05), 0), S * .03) * .65; over(rgb, np.zeros(3, np.float32), shadow); a = np.maximum(a, shadow)
    glow = blur(o3, S * .09) * .75; over(rgb, pal['warm'], glow); a = a + glow * (1 - a)
    over(rgb, hexc('#ffe9a8' if not colors else '#fff4e0'), o3); a = a + o3 * (1 - a)
    over(rgb, hexc('#3a1a0b' if not colors else '#120c22'), o2); over(rgb, hexc('#5a2a10' if not colors else '#241634'), o1 - M * 0)
    over(rgb, np.clip(face, 0, 1.3), M)
    # seal stamp at the top right
    sx, sy, ss_ = W - pad - int(S * .05), pad - int(S * .05), int(S * .42)
    if seal:
        sm = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(sm); dd.rounded_rectangle([sx - ss_, sy, sx, sy + ss_], radius=int(ss_ * .14), fill=255)
        SM = np.asarray(sm, np.float32) / 255; rough = fbm(H, W, ss_ * .2, 3, 3); SM *= np.clip(.75 + rough * .6, 0, 1); SM = blur(SM, 1)
        over(rgb, hexc('#c8243a'), SM); a = a + SM * (1 - a)
        f2 = ImageFont.truetype(fpath, int(ss_ * .78), index=fidx) if fpath else font; gm = Image.new('L', (W, H), 0); dg = ImageDraw.Draw(gm)
        b2 = f2.getbbox(seal); dg.text((sx - ss_ / 2 - (b2[2] + b2[0]) / 2, sy + ss_ / 2 - (b2[3] + b2[1]) / 2), seal, font=f2, fill=255)
        over(rgb, hexc('#fff1e6'), np.asarray(gm, np.float32) / 255 * SM)
    # subtitle under the title
    if subtitle:
        f3p = subprocess.run(['fc-match', '-f', '%{file}', 'serif:bold'], capture_output=True, text=True).stdout.strip() or fpath
        f3 = ImageFont.truetype(f3p, int(S * .135)); sp = int(S * .045)
        tw = sum(f3.getbbox(c)[2] - f3.getbbox(c)[0] + sp for c in subtitle); sub = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(sub)
        x = (W - tw) / 2; y = ty1 + int(S * .12)
        for c in subtitle:
            b = f3.getbbox(c); ds.text((x - b[0], y), c, font=f3, fill=255); x += b[2] - b[0] + sp
        SB = np.asarray(sub, np.float32) / 255; sb_sh = blur(cv2.dilate(SB, k(int(S * .012))), S * .01) * .8
        over(rgb, hexc('#2a1408'), sb_sh); a = a + sb_sh * (1 - a); over(rgb, hexc('#ffeec2'), SB); a = a + SB * (1 - a)
    ys, xs = np.where(a > .02); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, a = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
    st = np.clip(rgb / np.maximum(a[..., None], 1e-4), 0, 1)
    img = np.dstack([st, a]); h, w = a.shape
    return cv2.resize(img, (w // ss, h // ss), interpolation=cv2.INTER_AREA)

# ---------------------------------------------------------------- grading / io
def grade(img, sat=1.08, con=1.06, vig=.2, grain=.012, seed=0):
    l = (img * np.array([.2126, .7152, .0722], np.float32)).sum(axis=2, keepdims=True)
    img = l + (img - l) * sat; img = (img - .5) * con + .5
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.sqrt(((xx / W - .5) * 1.2) ** 2 + (yy / H - .5) ** 2)
    img *= (1 - vig * smooth(.35, .85, d))[..., None]
    img += (np.random.default_rng(seed).standard_normal((H, W, 1)).astype(np.float32) * grain)
    return np.clip(img, 0, 1)
def painterly(img, amount=.45, seed=0):
    """soft brush look: edge-preserving stylisation blended in, plus a faint canvas grain"""
    u8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    st = cv2.edgePreservingFilter(u8, flags=cv2.RECURS_FILTER, sigma_s=50, sigma_r=.35).astype(np.float32) / 255
    out = mix(img, st, amount)
    H, W = img.shape[:2]; cv = fbm(H, W, 3.0, 2, seed + 11); out *= (.985 + .03 * cv)[..., None]
    return np.clip(out, 0, 1)
def bloom(img, thr=.85, k=(.006, .025)):
    H, W = img.shape[:2]; b = np.clip(img - thr, 0, 1) / (1 - thr)
    return np.clip(img + blur(b, W * k[0]) * .25 + blur(b, W * k[1]) * .2, 0, 1)
def to_pil(img):
    if img.shape[2] == 4: return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
    return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGB')

def palette(env, ka):
    pick = lambda *v: next((x for x in v if isinstance(x, str) and x.startswith('#') and len(x) == 7), None)
    g = lambda k, d: hexc(pick(ka.get(k), env.get(k), d))
    return {'skyTop': g('skyTop', '#2f6bd6'), 'skyMid': g('skyMid', '#6ea4ee'), 'skyHorizon': g('skyHorizon', '#d8e8ff'), 'warm': g('warm', '#ffd9a0'),
            'far': g('far', '#9fb3d8'), 'rock': g('rock', '#6b7fa3'), 'moss': g('moss', '#4f8f6a'), 'tree': g('tree', '#2f5e4c'), 'blossom': g('blossom', '#ffb7cf'),
            'blossomCore': g('blossomCore', '#ff7aa2'), 'bark': g('bark', '#3a2a2a'), 'roof': g('roof', '#2c3650'), 'red': g('red', '#c8463c'), 'gold': g('gold', '#e8b84a'),
            'lamp': g('lamp', '#ffd27a'), 'cloudShade': g('cloudShade', '#b9c4e6'), 'rim': g('rim', '#ffe2a8'), 'spark': g('spark', '#fff2c2'),
            'streak': g('streak', '#cfeeff'), 'cloudLit': g('cloudLit', '#ffffff'), 'backlit': float(ka.get('backlit', 0) or 0), 'petals': int(ka.get('petals', 110) or 0), 'branch': float(ka.get('branch', 1) if ka.get('branch', 1) is not None else 1), 'silhouette': float(ka.get('silhouette', 0) or 0), 'villainTint': g('villainTint', '#2a1440'), 'villainAura': g('villainAura', '#1a0c2a')}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('html'); ap.add_argument('theme'); ap.add_argument('--preview'); ap.add_argument('--out')
    ap.add_argument('--keep-logo', action='store_true', help='Keep an existing approved logo instead of regenerating it')
    ap.add_argument('--render-json', help='Previously exported render data; skips browser automation')
    ap.add_argument('--hero-size', type=int, default=1500); args = ap.parse_args()
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    out = pathlib.Path(args.out) if args.out else pathlib.Path(args.theme).with_suffix('.art'); out.mkdir(parents=True, exist_ok=True)
    N = args.hero_size
    errs = []
    if args.render_json:
        data = json.loads(pathlib.Path(args.render_json).read_text())
        info, r, vr = data['info'], data['r'], data.get('vr')
    else:
        from playwright.sync_api import sync_playwright
        from check_game import route_three
        out = pathlib.Path(args.out) if args.out else pathlib.Path(args.theme).with_suffix('.art'); out.mkdir(parents=True, exist_ok=True)
        N = args.hero_size
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            pg = b.new_page(viewport={'width': N, 'height': N}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            route_three(pg); pg.goto(pathlib.Path(args.html).resolve().as_uri()); pg.wait_for_function('window.__game', timeout=180000)
            pg.evaluate('__game.stopLoop()')
            info = pg.evaluate("()=>({title:__game.T.meta.title, sub:(__game.T.meta.titleEn||''), env:__game.E||{}, ka:__game.T.keyArt||{}})")
            r = pg.evaluate('o=>__game.keyArt(o)', {'w': N, 'h': N})
            vr = None
            if info['ka'].get('villain'):
                vr = pg.evaluate('o=>__game.keyArt(o)', {'w': N, 'h': N, 'subject': 'villain'})
            b.close()
    if errs: print('page errors:', errs[:3])
    ka = info['ka'] or {}; pal = palette(info['env'] or {}, ka.get('palette', {}))
    dec = lambda u: np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')).astype(np.float32) / 255
    Kb, Kw = dec(r['black']), dec(r['white']); A = np.clip(1 - (Kw - Kb).mean(axis=2), 0, 1)
    hero, hm = hero_layer(Kb, A, r, pal)
    if hero.shape[1] > 1400: hero = cv2.resize(hero, (1400, int(hero.shape[0] * 1400 / hero.shape[1])), interpolation=cv2.INTER_AREA)   # sharp up to a 62%-high hero on a 1080p screen
    hm['size'] = [int(hero.shape[1]), int(hero.shape[0])]
    to_pil(hero).save(out / 'hero.webp', quality=86, method=6)
    sub = ka.get('subtitle', info['sub'])
    if args.keep_logo and (out / 'logo.webp').exists():
        lg = np.asarray(Image.open(out / 'logo.webp').convert('RGBA')).astype(np.float32) / 255
    else:
        lg = logo(ka.get('title', info['title']), sub, pal, seal=ka.get('seal', '劍'), colors=ka.get('titleColors'), split=ka.get('titleSplit'))
        to_pil(lg).save(out / 'logo.webp', quality=84, method=6)
    sunL, sunP = tuple(ka.get('sunLand', (.52, .36))), tuple(ka.get('sunPort', (.5, .2)))
    vil = None; V = ka.get('villain') or {}
    if vr and vr.get('black'):
        Vb, Vw = dec(vr['black']), dec(vr['white']); VA = np.clip(1 - (Vw - Vb).mean(axis=2), 0, 1)
        ys_, xs_ = np.where(VA > .02)
        if len(ys_):
            y0_, y1_, x0_, x1_ = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
            eyes = [[(e[0] * N - x0_) / (x1_ - x0_), (e[1] * N - y0_) / (y1_ - y0_)] for e in (vr.get('eyes') or [])]
            VA = VA[y0_:y1_, x0_:x1_]; Vb = Vb[y0_:y1_, x0_:x1_]; vil = (np.clip(Vb / np.maximum(VA[..., None], 1e-4), 0, 1.5), VA, eyes)
    vmeta = None
    if vil is not None:   # its own layer: the menu places it where its face reads (ui.md §7)
        vl, face = villain_layer(vil[0], vil[1], vil[2], pal, V)
        if vl.shape[0] > 1100: vl = cv2.resize(vl, (int(vl.shape[1] * 1100 / vl.shape[0]), 1100), interpolation=cv2.INTER_AREA)
        to_pil(vl).save(out / 'vil.webp', quality=82, method=6); vmeta = {'size': [int(vl.shape[1]), int(vl.shape[0])], 'face': face}
    elif (out / 'vil.webp').exists(): (out / 'vil.webp').unlink()
    pl = lambda port: None
    pt = ka.get('paint', .4); ns = ka.get('streaks', 0)
    land = grade(bloom(painterly(paint_background(1920, 1080, pal, False, sunL, seed=ka.get('seed', 1), villain=vil, vplace=pl(False), streaks=ns), pt), thr=.93), seed=1, **ka.get('grade', {}))
    port = grade(bloom(painterly(paint_background(1080, 1920, pal, True, sunP, seed=ka.get('seed', 1) + 1, villain=vil, vplace=pl(True), streaks=ns), pt, 1), thr=.93), seed=2, **ka.get('grade', {}))
    to_pil(land).save(out / 'land.webp', quality=86, method=6); to_pil(port).save(out / 'port.webp', quality=86, method=6)
    meta = {'hero': hm, 'logo': [lg.shape[1], lg.shape[0]], 'sunLand': sunL, 'sunPort': sunP}
    if vmeta: meta['villain'] = vmeta
    (out / 'art.json').write_text(json.dumps(meta))
    print('key art ->', out, {f: os.path.getsize(out / f) // 1024 for f in ('land.webp', 'port.webp', 'hero.webp', 'logo.webp', 'vil.webp') if (out / f).exists()}, 'KB')
    if args.preview:
        # landscape preview: hero in the centre third, logo at the left like the menu
        bg = land.copy(); Hh, Ww = bg.shape[:2]; hh = int(Hh * .8); hw = int(hero.shape[1] * hh / hero.shape[0])
        hr = cv2.resize(hero, (hw, hh), interpolation=cv2.INTER_AREA); x0 = int(Ww * .53 - hw / 2); y0 = int(Hh * .52 - hh * (hm['head'][1] + hm['feet'][1]) / 2)
        xs, ys = max(0, x0), max(0, y0); xe, ye = min(Ww, x0 + hw), min(Hh, y0 + hh)
        over(bg[ys:ye, xs:xe], hr[ys - y0:ye - y0, xs - x0:xe - x0, :3], hr[ys - y0:ye - y0, xs - x0:xe - x0, 3])
        lw = int(Ww * .23); lh = int(lg.shape[0] * lw / lg.shape[1]); lr = cv2.resize(lg, (lw, lh), interpolation=cv2.INTER_AREA)
        lx, ly = int(Ww * .012), int(Hh * .3); over(bg[ly:ly + lh, lx:lx + lw], lr[..., :3], lr[..., 3])
        to_pil(bg).save(args.preview, quality=88)

if __name__ == '__main__':
    main()
