#!/usr/bin/env python3
"""Melody in Frame -- SYMPHONY Prelude "Your Melody", polished presentation.

Writes one image, /output/entry.png (via $MAKEFUN_OUTPUT_DIR), showing the
entrant's eight-note melody and Melody No 557 on a treble staff.

Melody (exact, from the Prelude Pass):
    G4 (1/2 beat), E5 (1), A5 (1/2), D4 (1/2),
    E5 (1), C5 (1), E4 (1/2), C5 (1/2)
Melody No: 557

Stdlib only: the PNG is written with a pure-python encoder (zlib + struct)
and all drawing (staff, clef, noteheads, stems, flags, text) is rasterised
by hand into an RGB buffer. No PIL, no network, no external assets.

Polish vs the submitted version (entry 01a22183):
  - the whole canvas is rendered at 2x and box-downsampled, so every edge
    (text, noteheads, flags, staff) is anti-aliased instead of blocky;
  - a smooth treble clef opens the staff, with a final double barline;
  - the staff is larger (28 px line gap) and the melody is the clear focus;
  - the Pass number 557 is set in gold at a larger scale than the words.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

W, H = 1024, 768
SS = 2  # supersampling factor: render at 2x, downsample for smooth edges

BG = (250, 246, 238)      # warm paper
NAVY = (31, 42, 68)       # noteheads, staff, main text
SLATE = (90, 96, 112)     # secondary text
GOLD = (201, 162, 39)     # frame, rules, accents, the Pass number
GOLD_SOFT = (226, 198, 110)
STAFF = (58, 64, 84)      # staff lines


class Canvas:
    """Logical-coordinate canvas; every primitive is drawn at SSx and the
    finished image is box-downsampled to W x H in to_png()."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * SS * h * SS))

    def _set(self, x, y, color):
        if 0 <= x < self.w * SS and 0 <= y < self.h * SS:
            i = (y * self.w * SS + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x * SS)
        y0 = max(0, y * SS)
        x1 = min(self.w * SS, (x + w) * SS)
        y1 = min(self.h * SS, (y + h) * SS)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w * SS + x0) * 3
            self.px[i:i + len(row)] = row

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry * SS, ry * SS + 1):
            t = 1.0 - (dy * dy) / float((ry * SS) * (ry * SS))
            dx = int(rx * SS * math.sqrt(max(0.0, t)))
            # draw the row directly at render resolution
            x0 = max(0, cx * SS - dx)
            x1 = min(self.w * SS, cx * SS + dx + 1)
            yy = cy * SS + dy
            if 0 <= yy < self.h * SS and x1 > x0:
                row = bytes(color) * (x1 - x0)
                i = (yy * self.w * SS + x0) * 3
                self.px[i:i + len(row)] = row

    def fill_circle(self, cx, cy, r, color):
        self.fill_ellipse(cx, cy, r, r, color)

    def thick_line(self, x0, y0, x1, y1, r, color):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2 * SS
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(int(x0 + (x1 - x0) * t),
                             int(y0 + (y1 - y0) * t), r, color)

    def thick_polyline(self, points, r, color):
        for a, b in zip(points, points[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], r, color)

    def fill_polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / float(y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]) + 1,
                               1, color)

    def to_png(self):
        # Box-downsample SSxSS -> one output pixel (integer average).
        raw = bytearray()
        rw = self.w * SS
        for y in range(self.h):
            raw.append(0)  # filter: None
            for x in range(self.w):
                for c in range(3):
                    total = 0
                    for dy in range(SS):
                        base = ((y * SS + dy) * rw + x * SS) * 3 + c
                        for dx in range(SS):
                            total += self.px[base + dx * 3]
                    raw.append(total // (SS * SS))

        def chunk(kind, data):
            c = struct.pack(">I", len(data)) + kind + data
            c += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            return c

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# 5x7 pixel font (A-Z, 0-9, space and a few punctuation marks)
# ---------------------------------------------------------------------------

def _g(*rows):
    return rows


FONT = {
    "A": _g(".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": _g("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": _g(".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": _g("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": _g("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": _g("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": _g(".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": _g("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": _g("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": _g("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": _g("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": _g("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": _g("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": _g(".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": _g("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": _g(".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": _g("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": _g(".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": _g("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": _g("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": _g("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": _g("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": _g("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": _g("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": _g(".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": _g("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": _g(".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": _g("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": _g("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": _g("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": _g(".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": _g("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": _g(".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": _g(".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": _g(".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": _g(".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": _g(".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "-": _g(".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "/": _g("....#", "....#", "...#.", "...#.", "..#..", ".#...", "#...."),
    ":": _g(".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "(": _g("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": _g("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
}


def text_width(s, scale, tracking=None):
    if tracking is None:
        tracking = max(1, scale // 3)
    return len(s) * (5 * scale + tracking) - tracking


def draw_text(cv, cx, y, s, scale, color, tracking=None):
    """Draw text centred on x=cx, top at y."""
    if tracking is None:
        tracking = max(1, scale // 3)
    w = text_width(s, scale, tracking)
    x = cx - w // 2
    for ch in s:
        glyph = FONT.get(ch.upper(), FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.fill_rect(x + gx * scale, y + gy * scale,
                                 scale, scale, color)
        x += 5 * scale + tracking


def draw_text_left(cv, x, y, s, scale, color, tracking=None):
    """Draw text with its left edge at x, top at y."""
    if tracking is None:
        tracking = max(1, scale // 3)
    for ch in s:
        glyph = FONT.get(ch.upper(), FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.fill_rect(x + gx * scale, y + gy * scale,
                                 scale, scale, color)
        x += 5 * scale + tracking


def draw_text_fit(cv, cx, y, s, max_width, max_scale, color):
    """Draw text at the largest integer scale that fits max_width."""
    scale = max_scale
    while scale > 1 and text_width(s, scale) > max_width:
        scale -= 1
    draw_text(cv, cx, y, s, scale, color)
    return scale


# ---------------------------------------------------------------------------
# Melody layout
# ---------------------------------------------------------------------------

# (note name, beats, is eighth note). Treble-clef diatonic steps above E4.
NOTES = [
    ("G4", 0.5, True),
    ("E5", 1.0, False),
    ("A5", 0.5, True),
    ("D4", 0.5, True),
    ("E5", 1.0, False),
    ("C5", 1.0, False),
    ("E4", 0.5, True),
    ("C5", 0.5, True),
]

# Diatonic steps above E4 (bottom staff line) for each note name.
STEPS = {"D4": -1, "E4": 0, "F4": 1, "G4": 2, "A4": 3, "B4": 4,
         "C5": 5, "D5": 6, "E5": 7, "F5": 8, "G5": 9, "A5": 10}

MELODY_NO = "557"

STAFF_X0, STAFF_X1 = 96, 928
STAFF_TOP = 322          # y of the top staff line (F5)
LINE_GAP = 28            # staff line spacing
STEP_PX = LINE_GAP // 2  # one diatonic step = 14 px
BOTTOM_LINE = STAFF_TOP + 4 * LINE_GAP  # E4 line, y = 434
G_LINE = BOTTOM_LINE - LINE_GAP         # G4 line, y = 406


def note_y(name):
    return BOTTOM_LINE - STEPS[name] * STEP_PX


def draw_clef(cv):
    """Stylised treble clef: one open loop with a clear hole, centred on
    the G line, crossed by a single rising sweep that ends in an open top
    hook and a small tail below the staff. Thin strokes and a wide loop
    keep the eye open so it reads as a clef, not a scribble."""
    cx, cy, r = 136, G_LINE, 26
    # Open loop around the G line: start at the top, sweep clockwise
    # almost a full turn, leaving a gap at the top where the sweep enters.
    loop = []
    for a in range(0, 311, 10):
        t = math.radians(-90 + a)
        loop.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    cv.thick_polyline(loop, 4, NAVY)
    # Rising sweep: tail below the staff, through the loop's centre,
    # up to an open hook above the staff.
    cv.thick_polyline([(130, 470), (124, 458), (128, 446), (134, 434),
                       (136, 420), (136, 406), (134, 388), (134, 368),
                       (136, 348), (136, 328), (132, 310), (126, 296),
                       (118, 290), (110, 294), (108, 304), (114, 312),
                       (122, 310)], 4, NAVY)


def draw():
    cv = Canvas(W, H, BG)

    # Gold frame.
    cv.fill_rect(20, 20, W - 40, 3, GOLD)
    cv.fill_rect(20, H - 23, W - 40, 3, GOLD)
    cv.fill_rect(20, 20, 3, H - 40, GOLD)
    cv.fill_rect(W - 23, 20, 3, H - 40, GOLD)

    # Header: "MELODY NO" in navy, the Pass number 557 larger in gold.
    words, number = "MELODY NO ", MELODY_NO
    w_words = text_width(words, 8)
    w_num = text_width(number, 12)
    gap = 26
    total = w_words + gap + w_num
    x0 = W // 2 - total // 2
    # Align the two parts on their vertical centres (number is taller).
    draw_text_left(cv, x0, 70, words, 8, NAVY)
    draw_text_left(cv, x0 + w_words + gap, 56, number, 12, GOLD)

    # Subtitle.
    draw_text(cv, W // 2, 158, "SYMPHONY Prelude - Your Melody", 3, SLATE)
    # Gold rule under the subtitle.
    cv.fill_rect(212, 200, 600, 3, GOLD)
    cv.fill_circle(512, 201, 5, GOLD)

    # Staff: five lines, plus a thin barline where the clef sits.
    for i in range(5):
        cv.fill_rect(STAFF_X0, STAFF_TOP + i * LINE_GAP,
                     STAFF_X1 - STAFF_X0, 3, STAFF)
    cv.fill_rect(STAFF_X0, STAFF_TOP, 3, 4 * LINE_GAP, STAFF)

    # Treble clef.
    draw_clef(cv)

    # Notes.
    xs = [212 + i * 94 for i in range(len(NOTES))]
    for (name, beats, eighth), cx in zip(NOTES, xs):
        cy = note_y(name)
        # Ledger line for notes above the staff (A5).
        if cy < STAFF_TOP:
            cv.fill_rect(cx - 27, cy - 1, 54, 3, STAFF)
        # Notehead.
        cv.fill_ellipse(cx, cy, 15, 11, NAVY)
        # Stem up, 64 px tall.
        sx = cx + 12
        cv.fill_rect(sx, cy - 64, 4, 64, NAVY)
        # Flag for eighth notes.
        if eighth:
            top = cy - 64
            cv.fill_polygon([(sx, top), (sx + 19, top + 13),
                             (sx + 17, top + 34), (sx + 3, top + 20)],
                            NAVY)
        # Labels under the staff: note name, then duration.
        dur = "1/2 beat" if eighth else "1 beat"
        draw_text(cv, cx, 492, name, 4, NAVY)
        draw_text(cv, cx, 528, dur, 2, SLATE, tracking=1)

    # Final double barline after the last note.
    cv.fill_rect(906, STAFF_TOP, 3, 4 * LINE_GAP, STAFF)
    cv.fill_rect(914, STAFF_TOP, 8, 4 * LINE_GAP, STAFF)

    # Short gold rule to anchor the lower space, then the footer.
    cv.fill_rect(432, 606, 160, 3, GOLD_SOFT)
    cv.fill_circle(512, 607, 5, GOLD)

    # Footer.
    draw_text(cv, W // 2, 668, "Eight notes - Prelude Pass No " + MELODY_NO,
              2, SLATE, tracking=1)

    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    data = draw().to_png()
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
