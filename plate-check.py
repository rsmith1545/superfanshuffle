#!/usr/bin/env python3
"""
plate-check.py - contrast audit for SuperFan Shuffle card plates.

WHY THIS EXISTS
    A card plate sits behind one word in huge type. Whether that word is readable
    is NOT decided by the average brightness of the plate - it is decided by the
    worst letter-sized patch the word happens to land on. A plate can average 15:1
    and still have a 2:1 hotspot that swallows three letters.

    This is the measurement described in the #app.hasart::after comment in
    play.html: "Measured on the worst local PATCH instead - a cell the size of a
    letter slid across the zone - 53 of 118 plates sat under 3.0:1 and the average
    had hidden every one of them; Pearl Jam read 6.79:1 average and 1.01:1 at its
    hotspot."

    It reads ART_TYPE out of play.html so light-mode plates are judged with THEIR
    OWN ink and THEIR OWN scrim. Judging a light plate against white type inverts
    the result and reports a perfectly good plate as the worst in the set.

WHAT IT DOES
    For each plate: applies the scrim the app will apply, slides a letter-sized
    cell across the band the word occupies, reports the worst patch.

USAGE
    python plate-check.py                      every card-*.jpg in this folder
    python plate-check.py card-jayz.jpg        one plate
    python plate-check.py --map card-jayz.jpg  also write card-jayz.map.png
    python plate-check.py --min 3.5            stricter threshold
    python plate-check.py --csv out.csv        write the table as CSV

    Exit code is 1 if any plate fails, so it can gate a build.

REQUIRES
    pillow   (pip install pillow)
"""
import sys
import os
import re
import glob

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("needs pillow:  pip install pillow")

MIN_RATIO = 3.0
BAND_TOP, BAND_BOT = 0.30, 0.70     # vertical band the word occupies
CELL_W, CELL_H = 0.055, 0.16        # one capital letter, as a fraction of plate
STEP = 6                            # pixel stride inside a cell

# Dark-mode scrim: #app.hasart::after
DARK_SCRIM = dict(rgb=(6, 3, 14), r_in=.50, r_mid=.22, l_top=.20, l_bot=.24)
# Light-mode scrim: #app.hasart.lightart::after
LIGHT_SCRIM = dict(rgb=(255, 250, 238), r_in=.46, r_mid=.20, l_top=.18, l_bot=.20)


def srgb_lum(r, g, b):
    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


def contrast(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + .05) / (lo + .05)


def scrim_alpha(x, y, W, H, s):
    """Reproduces the ::after gradients. If that CSS changes, change this with it."""
    dx = (x - .50 * W) / (.64 * W / 2)
    dy = (y - .48 * H) / (.58 * H / 2)
    d = (dx * dx + dy * dy) ** .5
    if d >= 1.0:
        a_r = 0.0
    elif d <= .62:
        a_r = s['r_in'] + (s['r_mid'] - s['r_in']) * (d / .62)
    else:
        a_r = s['r_mid'] * (1.0 - (d - .62) / .38)
    t = y / H
    if t <= .26:
        a_l = s['l_top'] * (1.0 - t / .26)
    elif t >= .76:
        a_l = s['l_bot'] * ((t - .76) / .24)
    else:
        a_l = 0.0
    return 1.0 - (1.0 - a_r) * (1.0 - a_l)


def load_art_type(path='play.html'):
    """Pull ART_TYPE out of play.html -> {vault: {'light':bool, 'ink':'#rrggbb'}}."""
    out = {}
    try:
        src = open(path, encoding='utf-8', errors='replace').read()
        i = src.index('ART_TYPE={')
        j = src.index('{', i)
        d = 0
        for k in range(j, len(src)):
            if src[k] == '{':
                d += 1
            elif src[k] == '}':
                d -= 1
                if d == 0:
                    break
        for name, body in re.findall(r"([A-Za-z_][\w-]*)\s*:\s*\{([^{}]*)\}",
                                     src[j:k + 1]):
            ink = re.search(r"ink\s*:\s*'([^']+)'", body)
            out[name] = {'light': 'light' in body,
                         'ink': ink.group(1) if ink else '#241546'}
    except Exception as e:
        print(f"  ! could not read ART_TYPE from {path} ({e});"
              f" assuming white type on every plate\n")
    return out


def hex_rgb(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def audit(path, art, write_map=False, min_ratio=MIN_RATIO):
    vault = os.path.basename(path)
    vault = vault[5:] if vault.startswith('card-') else vault
    vault = os.path.splitext(vault)[0]
    meta = art.get(vault, {})
    light = bool(meta.get('light'))
    scrim = LIGHT_SCRIM if light else DARK_SCRIM
    text_rgb = hex_rgb(meta.get('ink', '#241546')) if light else (255, 255, 255)
    text_lum = srgb_lum(*text_rgb)

    im = Image.open(path).convert('RGB')
    W, H = im.size
    px = im.load()
    y0, y1 = int(H * BAND_TOP), int(H * BAND_BOT)
    cw, ch = max(1, int(W * CELL_W)), max(1, int(H * CELL_H))
    sx, sy = max(1, cw // 2), max(1, ch // 2)

    out = dr = None
    if write_map:
        out = im.copy()
        dr = ImageDraw.Draw(out, 'RGBA')
        dr.rectangle([0, y0, W - 1, y1], outline=(0, 255, 255, 255), width=3)

    worst, worst_xy, tot, n, fails = 99.0, (0, 0), 0.0, 0, 0
    sr, sg, sb = scrim['rgb']
    for cy in range(y0, max(y0 + 1, y1 - ch), sy):
        for cx in range(0, max(1, W - cw), sx):
            s, c = 0.0, 0
            for yy in range(cy, min(cy + ch, H), STEP):
                for xx in range(cx, min(cx + cw, W), STEP):
                    r, g, b = px[xx, yy]
                    a = scrim_alpha(xx, yy, W, H, scrim)
                    s += srgb_lum(r * (1 - a) + sr * a,
                                  g * (1 - a) + sg * a,
                                  b * (1 - a) + sb * a)
                    c += 1
            if not c:
                continue
            ratio = contrast(text_lum, s / c)
            tot += ratio
            n += 1
            if ratio < min_ratio:
                fails += 1
                if dr:
                    dr.rectangle([cx, cy, cx + cw, cy + ch], fill=(255, 40, 40, 90),
                                 outline=(255, 60, 60, 255), width=3)
            if ratio < worst:
                worst, worst_xy = ratio, (cx, cy)

    if out:
        mp = os.path.splitext(path)[0] + '.map.png'
        out.save(mp)
        print(f"    wrote {mp}")

    return dict(file=path, vault=vault, light=light, worst=worst,
                avg=(tot / n if n else 0), fails=fails, total=n,
                xy=worst_xy, size=(W, H))


def main():
    argv = sys.argv[1:]
    write_map = '--map' in argv
    min_ratio = MIN_RATIO
    csv_path = None
    if '--min' in argv:
        i = argv.index('--min')
        min_ratio = float(argv[i + 1])
        del argv[i:i + 2]
    if '--csv' in argv:
        i = argv.index('--csv')
        csv_path = argv[i + 1]
        del argv[i:i + 2]
    files = [a for a in argv if not a.startswith('--')] or sorted(glob.glob('card-*.jpg'))
    if not files:
        sys.exit("no card-*.jpg here - run this from the repo folder")

    art = load_art_type()
    nlight = sum(1 for v in art.values() if v['light'])
    print(f"standard: worst letter-sized patch >= {min_ratio:.1f}:1")
    print(f"ART_TYPE: {len(art)} plates known, {nlight} in light mode "
          f"(judged against their own ink, not white)\n")
    print(f"{'plate':<32}{'mode':>6}{'worst':>7}{'avg':>8}{'fails':>9}  hotspot")
    print('-' * 80)

    rows = []
    for f in files:
        try:
            rows.append(audit(f, art, write_map, min_ratio))
        except Exception as e:
            print(f"{os.path.basename(f):<32}  ERROR  {e}")
    rows.sort(key=lambda r: r['worst'])

    bad = 0
    for r in rows:
        if r['worst'] < min_ratio:
            bad += 1
        flag = '' if r['worst'] >= min_ratio else '  <-- FAIL'
        pos = (f"{r['xy'][0]/r['size'][0]*100:3.0f}% across, "
               f"{r['xy'][1]/r['size'][1]*100:3.0f}% down")
        print(f"{os.path.basename(r['file']):<32}"
              f"{'light' if r['light'] else 'dark':>6}"
              f"{r['worst']:>7.2f}{r['avg']:>8.2f}"
              f"{r['fails']:>5}/{r['total']:<3}  {pos}{flag}")

    print('-' * 80)
    print(f"{len(rows)} checked | {bad} failing | {len(rows)-bad} clear")
    if bad:
        print("\nA failing plate is usually one bright flat object sitting in the word\n"
              "band. Dim it, put something dark on it, or move it out of the 30-70%\n"
              "vertical band. Re-run with --map to see exactly where.\n"
              "A plate with a LOW AVERAGE as well as a low worst patch is too bright\n"
              "overall - that one wants light:1 in ART_TYPE, not a retouch.")

    if csv_path:
        with open(csv_path, 'w', encoding='utf-8') as fh:
            fh.write("plate,mode,worst,avg,fails,total,hotspot_x_pct,hotspot_y_pct\n")
            for r in rows:
                fh.write(f"{os.path.basename(r['file'])},"
                         f"{'light' if r['light'] else 'dark'},"
                         f"{r['worst']:.3f},{r['avg']:.3f},{r['fails']},{r['total']},"
                         f"{r['xy'][0]/r['size'][0]*100:.1f},"
                         f"{r['xy'][1]/r['size'][1]*100:.1f}\n")
        print(f"\nwrote {csv_path}")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
