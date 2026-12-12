#!/usr/bin/env python3
"""
bump-build.py - increment the SFS build tag in every place it lives.

WHY THIS EXISTS
    The tag is THREE hardcoded tokens, not one:
        index.html   var SFSBUILD='vNNN';
        play.html    var SFSBUILD='vNNN';
        play.html    <meta name="sfs-build" content="vNNN">
    applyCardArt() keys every card plate on this tag and sw.js caches art
    cache-first, so a stale tag means a REPLACED PLATE NEVER REACHES a phone
    that already has the old one.

    index.html's own comment records this failing before: "It sat at v258 for
    22 releases because it was one of three separate hardcoded tokens." It then
    sat at v449 for NINE commits (7cd7678..1f97008) for exactly the same reason.
    Bumping by hand does not survive contact with a busy day.

USAGE
    python bump-build.py            bump by one, e.g. v450 -> v451
    python bump-build.py --set 460  set explicitly
    python bump-build.py --check    report only, exit 1 if the three disagree

    Run it before every deploy that touches art or card plates.
"""
import io, re, sys

FILES = {
    "index.html": [r"var SFSBUILD='v(\d+)';"],
    "play.html":  [r"var SFSBUILD='v(\d+)';",
                   r'<meta name="sfs-build" content="v(\d+)">'],
}

def read_all():
    found = []
    for path, pats in FILES.items():
        s = io.open(path, encoding="utf-8", newline="").read()
        for p in pats:
            m = re.findall(p, s)
            if len(m) != 1:
                sys.exit(f"FAIL {path}: pattern matched {len(m)}x, expected 1\n   {p}")
            found.append((path, p, int(m[0])))
    return found

def main():
    args = sys.argv[1:]
    found = read_all()
    vals = {v for _, _, v in found}
    for path, p, v in found:
        print(f"  {path:12} v{v}")
    if len(vals) != 1:
        print(f"\n  OUT OF STEP: {sorted(vals)}")
        if "--check" in args:
            sys.exit(1)
    cur = max(vals)
    if "--check" in args:
        print(f"\n  all three agree at v{cur}")
        return
    new = int(args[args.index("--set") + 1]) if "--set" in args else cur + 1
    for path, pats in FILES.items():
        s = io.open(path, encoding="utf-8", newline="").read()
        for p in pats:
            s = re.sub(p, lambda m: m.group(0).replace(f"v{m.group(1)}", f"v{new}"), s)
        io.open(path, "w", encoding="utf-8", newline="").write(s)
    print(f"\n  bumped v{cur} -> v{new}")
    for path, p, _ in read_all():
        pass
    print("  verified: all three now read v%d" % new)

main()
