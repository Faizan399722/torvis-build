#!/usr/bin/env python3
"""BUILD 49 part re-cut — hands blend + tail border trail fix.

1. ARMS (hands blend): the BUILD 42 white shoulder-cap disc
   reads as a detached white ball on the black shirt (Faizan,
   2026-12-15: "hands look broken down"). Replace the disc
   centred on each shoulder pivot with a BLACK sleeve disc
   (shirt black, radius 30px): rotation-invariant, merges
   into the shirt exactly like the sleeve in Faizan's own
   drawing, and the unchanged white forearm/hand swings out
   of it as ONE limb in every pose. Pixels outside the disc
   are untouched.

2. BODY (tail border trail): dextor-part-body.png contained
   stray disconnected border-line pixels belonging to the
   tail (outline loop x>463), both arms (side outline loops)
   and the cheeks. In the body part they do NOT move with
   the tail/arm — "the tail border line stays behind when
   the tail is in motion" (Faizan, 2026-12-15), literally.
   Keep only the body's one main shirt component; every
   stray component is cleared. The BUILD 49 black outline
   shader replaces the lost border around the silhouette.

Backups: tests/fixtures/build49-old-{armL,armR,body}.png
Usage: python3 recut_build49.py [--dry-run]
"""
import shutil
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "tests" / "fixtures"
PIV_L = (134.4, 483.2)
PIV_R = (435.2, 483.2)
SLEEVE_RADIUS = 30.0
SLEEVE_BLACK = (8, 8, 10, 255)


def sleeve_disc(path, pivot, radius=SLEEVE_RADIUS):
    a = np.array(Image.open(path).convert("RGBA"))
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    disc = (xx - pivot[0]) ** 2 + (yy - pivot[1]) ** 2 <= radius ** 2
    changed = int((disc & (np.abs(a.astype(int) -
                                   np.array(SLEEVE_BLACK)).sum(axis=2) > 0)).sum())
    a[disc] = SLEEVE_BLACK
    return a, changed


def largest_component_only(path):
    """Keep the largest 4-connected opaque (alpha>=128)
    component exactly; clear every other pixel (alpha 0)."""
    a = np.array(Image.open(path).convert("RGBA"))
    mask = a[:, :, 3] >= 128
    seen = np.zeros(mask.shape, dtype=bool)
    best = []
    for y, x in zip(*np.where(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if (0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1]
                        and mask[ny, nx] and not seen[ny, nx]):
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if len(pts) > len(best):
            best = pts
    keep = np.zeros(mask.shape, dtype=bool)
    for y, x in best:
        keep[y, x] = True
    removed = int((mask & ~keep).sum())
    # Clear strays AND any low-alpha fringe outside the main
    # component's own pixels (alphaTest already discards
    # alpha<128, but a clean part carries no ghost pixels).
    a[~keep] = (0, 0, 0, 0)
    return a, removed, len(best)


def main():
    dry = "--dry-run" in sys.argv
    FIX.mkdir(parents=True, exist_ok=True)
    jobs = [("dextor-part-armL.png", "build49-old-armL.png",
             lambda p: sleeve_disc(p, PIV_L)),
            ("dextor-part-armR.png", "build49-old-armR.png",
             lambda p: sleeve_disc(p, PIV_R)),
            ("dextor-part-body.png", "build49-old-body.png",
             largest_component_only)]
    for name, backup, fn in jobs:
        src = ROOT / name
        if not dry and not (FIX / backup).exists():
            shutil.copy2(src, FIX / backup)
        result = fn(src)
        a, stats = result[0], result[1:]
        print(name, "stats", stats)
        if not dry:
            Image.fromarray(a.astype(np.uint8), "RGBA").save(src)
            print("  wrote", src, src.stat().st_size, "B")


if __name__ == "__main__":
    main()
