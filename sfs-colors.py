#!/usr/bin/env python3
"""
sfs-colors.py - makes it impossible to replace a poster and forget its colour.

THE PROBLEM THIS SOLVES
  Every vault sheet (the screen you get when you tap a tile) draws its border,
  glow and highlight from one accent colour, picked once, from whatever poster
  was in the repo that day. Replace the poster and nothing anywhere notices. That
  is how Fleetwood Mac ended up with a pale grey sheet in front of a poster whose
  lockup is royal blue, and nobody saw it for weeks.

WHY THIS SCRIPT DOES NOT PICK THE COLOUR FOR YOU
  It was built to, and the calibration run killed the idea. Measured against the
  101 colours chosen by hand in ARTCOLOR, no sampler got closer than a 13 degree
  median - but only two thirds landed within 25 degrees, and the misses were not
  noise. They were deliberate: Jay-Z's blueprint blue sits 8% present in his own
  poster because it was chosen to NOT be the brown that Wu-Tang two tiles over
  was already going to be. A sampler cannot know that, and one that wrote its
  answer into the file would erase it.

  The thing a sampler keeps getting wrong is the same thing every time: it finds
  the biggest patch of colour, which on these posters is the sky, the brick wall
  or the stadium. What actually sets a vault's colour is the LOCKUP - the artist
  name type. Reading that reliably is a job for eyes. So this script finds the
  work and leaves the judgement alone.

WHAT IT ACTUALLY DOES
  1. Remembers a hash of every art-<id>.jpg, in art-colors.json, beside the
     colour that was confirmed against it.
  2. On every run, tells you which posters have changed since their colour was
     last confirmed. Those - and only those - need your eye.
  3. Separately flags accents that are not present in their own poster at all.
     That test has no false positives on the current set: Queen's gold is 46%
     present and passes; Fleetwood Mac's grey is 7.7% and does not.
  4. Prints the strongest saturated hue it can find in the top band of the
     poster, where the lockup lives. A HINT. Not an answer. Ignore it freely.

  It never writes a colour unless you name one with --set.

USAGE
  python sfs-colors.py              what needs looking at
  python sfs-colors.py --accept     "I've looked, these are all fine" - records
                                    current hashes so the list goes quiet
  python sfs-colors.py --set <id> <#hex>
                                    write that accent and confirm that vault
  python sfs-colors.py --all        every vault, with its presence score

PRECEDENCE, UNCHANGED BY ANY OF THIS
  ARTCOLOR[id]   hand-tuned. Wins outright. Never touched here except by --set.
  CARDART[id].o  the poster-sampled fallback. --set writes here when the vault
                 is not in ARTCOLOR.
  CARDART[id].l  a light/dark flag sampled from card-<id>.jpg, a DIFFERENT image
                 set (the sample fan behind the Play button). Nothing to do with
                 the poster. Copied through byte for byte.
  RAINBOW[id]    Animated Movies. Its CSS is all !important and replaces border,
                 background and glow outright, so it ignores the accent entirely.
"""

import hashlib, json, os, re, sys
from collections import OrderedDict, Counter

HERE  = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, 'index.html')
STATE = os.path.join(HERE, 'art-colors.json')

# An accent holding less than this share of the poster's lit, saturated weight
# is a colour the poster does not contain. Calibrated on the current 46 sampled
# vaults: the seven that fail are all greys, creams and near-blacks plus U2's
# pale blue on a sunset poster. Queen's gold, the nearest true positive, is 46%.
PRESENT_MIN = 0.08


# ---------------------------------------------------------------- JS literals
def balanced(src, start_pat):
    """Span of an object literal, matched by brace depth. A regex cannot do it:
    ARTCOLOR contains '};' inside a comment, which broke the first attempt."""
    m = re.search(start_pat, src)
    if not m:
        raise SystemExit('could not find %s in index.html' % start_pat)
    i = src.index('{', m.start())
    depth = 0
    for j in range(i, len(src)):
        if src[j] == '{':
            depth += 1
        elif src[j] == '}':
            depth -= 1
            if depth == 0:
                return i, j + 1
    raise SystemExit('unbalanced braces after %s' % start_pat)


def load():
    src = open(INDEX, encoding='utf-8').read()
    a, b = balanced(src, r'var\s+CARDART\s*=')
    cardart = json.loads(src[a:b], object_pairs_hook=OrderedDict)
    c, d = balanced(src, r'var\s+ARTCOLOR\s*=')
    artcolor = dict(re.findall(
        r"([A-Za-z_][A-Za-z0-9_]*)\s*:\s*\['(#[0-9A-Fa-f]{6})'", src[c:d]))
    return src, cardart, (a, b), artcolor


# -------------------------------------------------------------------- colour
def rgb2hsv(r, g, b):
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:   h = 0.0
    elif mx == r: h = (60 * ((g - b) / d)) % 360
    elif mx == g: h = 60 * ((b - r) / d) + 120
    else:         h = 60 * ((r - g) / d) + 240
    return h, (0.0 if mx == 0 else d / mx), mx


def hex2hsv(hx):
    hx = hx.strip().lstrip('#')
    if len(hx) == 3:
        hx = ''.join(ch * 2 for ch in hx)
    return rgb2hsv(int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def hsv2hex(h, s, v):
    h, c = h % 360, v * s
    x = c * (1 - abs((h / 60.0) % 2 - 1))
    m = v - c
    rgb = [(c,x,0),(x,c,0),(0,c,x),(0,x,c),(x,0,c),(c,0,x)][int(h // 60)]
    return '#%02X%02X%02X' % tuple(int(round((q + m) * 255)) for q in rgb)


def hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def _circ_mean(hs):
    import math
    x = sum(math.cos(math.radians(h)) for h in hs)
    y = sum(math.sin(math.radians(h)) for h in hs)
    return math.degrees(math.atan2(y, x)) % 360


# Pillow is needed only to LOOK at a poster - the presence test and the lockup
# hint. The part that matters, noticing that a poster changed, is a file hash and
# needs nothing. So a machine without Pillow loses the extras and keeps the guard,
# rather than dying in the middle of a deploy script.
try:
    from PIL import Image, ImageFilter
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def _px(path):
    im = Image.open(path).convert('RGB')
    im.thumbnail((200, 266), Image.LANCZOS)
    return im


def presence(path, hx):
    """Share of the poster's lit, saturated weight lying within 20 degrees of hx.
    Weighted by s*v^3 so a bright lockup counts for more than a dim wash of the
    same hue - the accent is drawn as a lit border, not as a background."""
    if not HAVE_PIL:
        return 1.0                 # cannot look; assume fine rather than cry wolf
    th, ts, _ = hex2hsv(hx)
    im = _px(path)
    try:    data = im.get_flattened_data()
    except AttributeError: data = list(im.getdata())
    keep = [t for t in (rgb2hsv(*p) for p in data) if t[2] >= 0.18 and t[1] >= 0.18]
    tot = sum(s * v ** 3 for _, s, v in keep) or 1.0
    if ts < 0.18:
        # A near-grey accent has no hue to look for. It can only be justified by
        # a genuinely grey poster, and there are none.
        return sum(s * v ** 3 for _, s, v in keep if s < 0.25) / tot
    return sum(s * v ** 3 for h, s, v in keep if hue_gap(h, th) <= 20) / tot


def lockup_hint(path, band=0.26):
    """Strongest saturated hue among the hard-edged pixels in the top quarter -
    where the artist-name type sits. A HINT ONLY. It finds the right hue most of
    the time and the wrong one often enough (brick walls and red drop-shadows
    both have hard edges) that nothing downstream should trust it."""
    if not HAVE_PIL:
        return None
    im = _px(path)
    w, h = im.size
    top = im.crop((0, 0, w, int(h * band)))
    ep = top.convert('L').filter(ImageFilter.FIND_EDGES).load()
    tp = top.load()
    wb, mem = Counter(), {}
    for y in range(1, top.size[1] - 1):
        for x in range(1, w - 1):
            g = ep[x, y]
            if g < 28:
                continue                       # smooth sky, not type
            hh, ss, vv = rgb2hsv(*tp[x, y])
            if ss < 0.25 or vv < 0.25:
                continue                       # cream type carries no hue
            bn = int(hh // 15)
            wb[bn] += ss * g
            mem.setdefault(bn, []).append((hh, ss, vv))
    if not wb:
        return None
    bn = wb.most_common(1)[0][0]
    mm = mem[bn]
    q = lambda a, p: sorted(a)[int(p * (len(a) - 1))]
    return hsv2hex(_circ_mean([t[0] for t in mm]),
                   min(0.85, max(0.45, q([t[1] for t in mm], 0.6))),
                   min(0.92, max(0.70, q([t[2] for t in mm], 0.7))))


# --------------------------------------------------------------------- state
def sha(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 16), b''):
            h.update(blk)
    return h.hexdigest()[:16]


def read_state():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding='utf-8'))
    return {}


def write_state(st):
    json.dump(st, open(STATE, 'w', encoding='utf-8'),
              indent=1, sort_keys=True)


def accent_of(vid, cardart, artcolor):
    if vid in artcolor:
        return artcolor[vid], 'ARTCOLOR'
    rec = cardart.get(vid) or {}
    return rec.get('o', ''), 'CARDART'


# ---------------------------------------------------------------------- main
def main():
    argv = sys.argv[1:]
    src, cardart, (a, b), artcolor = load()
    st = read_state()

    # --set <id> <#hex>
    if '--set' in argv:
        i = argv.index('--set')
        try:
            vid, hx = argv[i + 1], argv[i + 2]
        except IndexError:
            raise SystemExit('usage: --set <vault-id> <#rrggbb>')
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}', hx):
            raise SystemExit('colour must be #rrggbb')
        if vid in artcolor:
            raise SystemExit(
                '%s is hand-tuned in ARTCOLOR. Edit it there - that table is the '
                'one place a deliberate choice is safe from every script.' % vid)
        if vid not in cardart:
            raise SystemExit('%s is not in CARDART' % vid)
        cardart[vid]['o'] = hx.upper()      # .l, if present, is untouched
        out = json.dumps(cardart, separators=(',', ':'))
        open(INDEX, 'w', encoding='utf-8').write(src[:a] + out + src[b:])
        art = os.path.join(HERE, 'art-%s.jpg' % vid)
        st[vid] = {'sha': sha(art) if os.path.exists(art) else '', 'o': hx.upper()}
        write_state(st)
        print('%s accent set to %s and confirmed against its current poster.' % (vid, hx.upper()))
        print('Review with: git diff index.html art-colors.json')
        return 0

    ids = [v for v in cardart if os.path.exists(os.path.join(HERE, 'art-%s.jpg' % v))]

    changed, absent, fine = [], [], []
    for vid in ids:
        art = os.path.join(HERE, 'art-%s.jpg' % vid)
        hx, where = accent_of(vid, cardart, artcolor)
        s = sha(art)
        rec = st.get(vid)
        if rec is None or rec.get('sha') != s or rec.get('o') != hx:
            changed.append((vid, hx, where, s))
        if hx and presence(art, hx) < PRESENT_MIN:
            absent.append((vid, hx, where, presence(art, hx)))
        else:
            fine.append(vid)

    if '--accept' in argv:
        for vid in ids:
            hx, _ = accent_of(vid, cardart, artcolor)
            st[vid] = {'sha': sha(os.path.join(HERE, 'art-%s.jpg' % vid)), 'o': hx}
        write_state(st)
        print('Confirmed %d vault colours against their current posters.' % len(ids))
        print('Review with: git diff art-colors.json')
        return 0

    print('SFS accent check - %d vaults with a poster' % len(ids))
    if not HAVE_PIL:
        print('  Pillow is not installed here, so the two checks that need to LOOK')
        print('  at a poster are off: whether an accent appears in its own artwork,')
        print('  and the lockup hint. The changed-poster guard below is unaffected.')
        print('  To switch them on:  python -m pip install Pillow')

    if changed:
        first_run = not st
        if first_run:
            print('\nNo baseline yet - every vault is listed once, this time only.')
            print('Run --accept to record what is on screen today as correct; from')
            print('then on this list holds only the posters that have actually moved.')
        print('\n%d poster%s changed since its colour was last confirmed:'
              % (len(changed), '' if len(changed) == 1 else 's'))
        if not first_run:
            print('Look at these on https://superfanshuffle.com/_colorsheet.html')
        print('\n  %-20s %-9s %s' % ('vault', 'accent', 'from'))
        for vid, hx, where, _ in changed:
            print('  %-20s %-9s %s' % (vid, hx or '(none)', where))
        print('\n  Happy with them?   python sfs-colors.py --accept')
        print('  Change one?        python sfs-colors.py --set <id> "#rrggbb"')

    # A hand-tuned colour that is not in its own poster is not a fault - it is
    # usually the whole point. St Patrick's green, the purple legends plates and
    # Jay-Z's blueprint blue were all chosen to be unlike the art around them.
    # So only the auto-sampled ones are reported as defects; the hand-tuned ones
    # are visible under --all for anyone who wants to check the reasoning.
    bad = [r for r in absent if r[2] == 'CARDART']
    if bad:
        print('\n%d sampled accent%s NOT PRESENT in its own poster:'
              % (len(bad), '' if len(bad) == 1 else 's'))
        print('  %-20s %-9s %7s  %s' % ('vault', 'accent', 'present', 'lockup hint'))
        for vid, hx, where, p in sorted(bad, key=lambda r: r[3]):
            hint = lockup_hint(os.path.join(HERE, 'art-%s.jpg' % vid)) or '-'
            print('  %-20s %-9s %6.1f%%  %s' % (vid, hx, 100 * p, hint))
        print('\n  These are the real ones: a grey, cream or near-black sheet in')
        print('  front of a poster that has no such colour anywhere in it.')

    if '--all' in argv:
        print('\nevery vault, by how present its accent is in its poster:')
        rows = []
        for vid in ids:
            hx, where = accent_of(vid, cardart, artcolor)
            rows.append((presence(os.path.join(HERE, 'art-%s.jpg' % vid), hx) if hx else 0, vid, hx, where))
        for p, vid, hx, where in sorted(rows):
            print('  %-20s %-9s %-9s %6.1f%%' % (vid, hx or '(none)', where, 100 * p))

    if not changed and not bad:
        if HAVE_PIL:
            print('\nEvery poster has been looked at since it last changed, and every '
                  'accent is a colour its poster actually contains.')
        else:
            # Without Pillow the presence test never ran, so claiming the accents
            # match would be asserting something this run did not check.
            print('\nNo poster has changed since its colour was last confirmed. '
                  'Whether each accent\nactually appears in its poster was not '
                  'checked on this run - see above.')
    return 0


if __name__ == '__main__':
    # This runs inside PUSH-SFS.bat, a few lines above a commit prompt. A stack
    # trace there reads like the push is broken when it is not, so nothing in
    # here is allowed to look fatal.
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:
        print('  [colour check could not run: %s: %s]' % (type(e).__name__, e))
        print('  [this does not affect the commit - carry on]')
        sys.exit(0)
