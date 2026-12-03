#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Adwaita-openSUSE-xfce: xfwm4 theme generator.
#
# Draws every xfwm4 frame piece and titlebar button from simple vector
# shapes (signed distance functions, analytic anti-aliasing) and writes
# PNG files plus a themerc. Pure Python, no dependencies.
#
# Usage: render.py light|dark OUTPUT_DIR   write one variant's files
#        render.py --list                  print the file names, one per line
# Meson runs this at build time; see meson.build.

import math
import os
import struct
import sys
import zlib

THEME = "Adwaita-openSUSE-xfce"

# Geometry (px), matching libadwaita 1.10
TITLE_H = 38        # titlebar height (libadwaita is 46; 38 is more compact)
RADIUS = 5          # window corner radius (small, Greybird-like)
BORDER = 1          # frame border width (left/right/bottom)
BTN = 24            # round button diameter
BTN_SPACING = 12    # gap between buttons
BTN_OFFSET = 11     # gap between window edge and first button

# Colours as (r, g, b, a) with a in 0..1
INK = (0, 0, 6)     # libadwaita's near-black

VARIANTS = {
    "": {
        "bg": (255, 255, 255),             # headerbar_bg_color
        "bg_backdrop": (250, 250, 251),    # headerbar_backdrop_color
        "fg": INK, "fg_alpha": 0.80,       # headerbar_fg_color
        "shade_alpha": 0.12,               # headerbar_shade_color
        "border": INK, "border_alpha": 0.18,
    },
    "-dark": {
        # Flat headerbar as in libadwaita apps (AdwToolbarView): the titlebar
        # uses window_bg_color, focused and unfocused alike.
        "bg": (34, 34, 38),                # #222226
        "bg_backdrop": (34, 34, 38),       # #222226
        "fg": (255, 255, 255), "fg_alpha": 1.0,
        "shade_alpha": 0.36,
        "border": (0, 0, 0), "border_alpha": 0.80,
    },
}

# Button circle opacity, as a fraction of the foreground colour
CIRCLE = {"active": 0.10, "prelight": 0.15, "pressed": 0.30}
BACKDROP_OPACITY = 0.5   # libadwaita fades unfocused titlebars to 50%


# ---------------------------------------------------------------- drawing

def mix(top, alpha, bottom):
    """Composite colour `top` with opacity `alpha` over opaque `bottom`."""
    return tuple(round(t * alpha + b * (1 - alpha)) for t, b in zip(top, bottom))


def coverage(d):
    """Signed distance (px, negative inside) to pixel coverage 0..1."""
    return max(0.0, min(1.0, 0.5 - d))


def sd_segment(px, py, ax, ay, bx, by, width):
    """Line from a to b with round caps."""
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy) - width / 2


def sd_polyline(px, py, points, width):
    return min(sd_segment(px, py, *points[i], *points[i + 1], width)
               for i in range(len(points) - 1))


def sd_box(px, py, x0, y0, x1, y1, r):
    """Filled rounded rectangle."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx, qy = abs(px - cx) - hx, abs(py - cy) - hy
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def sd_box_outline(px, py, x0, y0, x1, y1, r, width):
    return abs(sd_box(px, py, x0, y0, x1, y1, r)) - width / 2


def sd_polygon(px, py, pts):
    """Filled convex or concave polygon (even-odd rule)."""
    d = min(sd_segment(px, py, *pts[i - 1], *pts[i], 0) for i in range(len(pts)))
    inside = False
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return -d if inside else d


def sd_wedge(px, py, r=0.75):
    """Maximize wedge in the top-right corner (16px grid): a square with a
    circular bite taken from its inner side, all corners rounded by r."""
    a = sd_box(px, py, 7, 4, 12, 9, 1) + r            # square, shrunk by r
    b = r - (math.hypot(px - 7, py - 9) - 3.75)       # outside the bite, shrunk by r
    return math.hypot(max(a, 0), max(b, 0)) + min(max(a, b), 0) - r


def sd_circle(px, py, cx, cy, r):
    return math.hypot(px - cx, py - cy) - r


def sd_ring(px, py, cx, cy, r, width):
    return abs(sd_circle(px, py, cx, cy, r)) - width / 2


# Icons on a 16x16 grid. Each returns the signed distance at (x, y).
ICONS = {
    "close": lambda x, y: min(sd_segment(x, y, 4.5, 4.5, 11.5, 11.5, 1.75),
                              sd_segment(x, y, 11.5, 4.5, 4.5, 11.5, 1.75)),
    "hide": lambda x, y: sd_segment(x, y, 4.5, 11, 11.5, 11, 1.75),
    # Maximize: two solid wedges with rounded ends in opposite corners.
    "maximize": lambda x, y: min(sd_wedge(x, y), sd_wedge(16 - x, 16 - y)),
    # Restore (shown while maximized): solid rounded square with a hole.
    "maximize-toggled": lambda x, y: max(sd_box(x, y, 4, 4, 12, 12, 1.25),
                                         -sd_box(x, y, 6, 7, 10, 10, 0.75)),
    "menu": lambda x, y: min(sd_segment(x, y, 4, yy, 12, yy, 1.5) for yy in (4.75, 8, 11.25)),
    "shade": lambda x, y: sd_polyline(x, y, [(4.5, 10), (8, 6.5), (11.5, 10)], 1.75),
    "shade-toggled": lambda x, y: sd_polyline(x, y, [(4.5, 6.5), (8, 10), (11.5, 6.5)], 1.75),
    "stick": lambda x, y: sd_ring(x, y, 8, 8, 3.5, 1.5),
    "stick-toggled": lambda x, y: sd_circle(x, y, 8, 8, 4.25),
}


# ---------------------------------------------------------------- images

class Image:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[(0, 0, 0, 0)] * w for _ in range(h)]

    def set(self, x, y, rgb, a=255):
        self.px[y][x] = (*rgb, a)

    def save(self, path):
        raw = b"".join(b"\0" + bytes(c for p in row for c in p) for row in self.px)

        def chunk(kind, data):
            body = kind + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
            f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)))
            f.write(chunk(b"IDAT", zlib.compress(raw, 9)))
            f.write(chunk(b"IEND", b""))

    def save_xpm(self, path):
        """XPM keeps 1-bit transparency, which xfwm4 uses as the window shape
        (PNG alpha is ignored for that)."""
        chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&*+-=@"
        colors = {}
        for row in self.px:
            for r, g, b, a in row:
                key = None if a < 128 else (r, g, b)
                if key not in colors:
                    colors[key] = chars[len(colors)] if key else " "
        name = os.path.basename(path).replace("-", "_").replace(".", "_")
        lines = ['"%d %d %d 1",' % (self.w, self.h, len(colors))]
        for key, ch in colors.items():
            lines.append('"%s c %s",' % (ch, "#%02x%02x%02x" % key if key else "None"))
        for row in self.px:
            lines.append('"%s",' % "".join(colors[None if a < 128 else (r, g, b)]
                                           for r, g, b, a in row))
        lines[-1] = lines[-1].rstrip(",")
        with open(path, "w") as f:
            f.write("/* XPM */\nstatic char *%s[] = {\n%s\n};\n" % (name, "\n".join(lines)))


class Palette:
    def __init__(self, v, focused):
        self.bg = v["bg"] if focused else v["bg_backdrop"]
        self.border = mix(v["border"], v["border_alpha"], self.bg)
        self.shade = mix(INK, v["shade_alpha"], self.bg)
        fade = 1.0 if focused else BACKDROP_OPACITY
        self.fg = v["fg"]
        self.fg_alpha = v["fg_alpha"] * fade
        self.fade = fade

    def title_column(self, y):
        """Colour of a plain titlebar pixel in row y."""
        if y < BORDER:
            return self.border
        if y == TITLE_H - 1:
            return self.shade
        return self.bg


def title_piece(pal, width):
    img = Image(width, TITLE_H)
    for y in range(TITLE_H):
        for x in range(width):
            img.set(x, y, pal.title_column(y))
    return img


def corner(pal, right, radius):
    """Top corner: rounded outer edge, border band, titlebar fill."""
    img = Image(radius, TITLE_H)
    for y in range(TITLE_H):
        for x in range(radius):
            # Work in left-corner coordinates; mirror for the right corner.
            lx = radius - 1 - x if right else x
            px, py = lx + 0.5, y + 0.5
            if px < radius and py < radius:
                d = math.hypot(px - radius, py - radius) - radius
            else:
                d = max(-px, -py)
            outer = coverage(d)              # inside the window shape
            inner = coverage(d + BORDER)     # inside the border band
            if outer < 0.5:
                continue                     # transparent (xfwm uses a 1-bit mask)
            fill = pal.shade if (y == TITLE_H - 1 and lx >= BORDER) else pal.bg
            k = min(1.0, inner / outer)
            img.set(x, y, mix(fill, k, pal.border))
    return img


def solid(color, w, h):
    img = Image(w, h)
    for y in range(h):
        for x in range(w):
            img.set(x, y, color)
    return img


def button(pal, icon, state):
    img = title_piece(pal, BTN)
    if icon == "menu":
        # xfwm4 draws the application icon on top of this image
        # (show_app_icon=true), so keep it plain: no circle, no hover effect.
        return img
    cx, cy = BTN / 2, TITLE_H / 2
    circle_alpha = CIRCLE[state] * pal.fg_alpha
    shape = ICONS[icon]
    for y in range(1, TITLE_H - 1):
        for x in range(BTN):
            px, py = x + 0.5, y + 0.5
            c = coverage(sd_circle(px, py, cx, cy, BTN / 2))
            if c == 0:
                continue
            col = mix(pal.fg, circle_alpha * c, pal.bg)
            i = coverage(shape(px - cx + 8, py - cy + 8))
            if i:
                col = mix(pal.fg, pal.fg_alpha * i, col)
            img.set(x, y, col)
    return img


def hexcol(rgb):
    return "#%02x%02x%02x" % rgb


PIECES = ["top-left", "top-right", "left", "right", "bottom",
          "bottom-left", "bottom-right"] + ["title-%d" % n for n in range(1, 6)]


def file_names():
    names = []
    for focus, name in ((True, "active"), (False, "inactive")):
        for piece in PIECES:
            ext = ".xpm" if piece.startswith("top-") else ".png"
            names.append("%s-%s%s" % (piece, name, ext))
        states = ["active", "prelight", "pressed"] if focus else ["inactive"]
        names += ["%s-%s.png" % (icon, state) for icon in ICONS for state in states]
    return names + ["themerc"]


def render_variant(out, suffix, v, radius=RADIUS):
    os.makedirs(out, exist_ok=True)

    for focus, name in ((True, "active"), (False, "inactive")):
        pal = Palette(v, focus)
        pieces = {
            "top-left": corner(pal, right=False, radius=radius),
            "top-right": corner(pal, right=True, radius=radius),
            "left": solid(pal.border, BORDER, 8),
            "right": solid(pal.border, BORDER, 8),
            "bottom": solid(pal.border, 8, BORDER),
            "bottom-left": solid(pal.border, BORDER, BORDER),
            "bottom-right": solid(pal.border, BORDER, BORDER),
        }
        for n in range(1, 6):
            pieces["title-%d" % n] = title_piece(pal, 8)
        for piece, img in pieces.items():
            base = os.path.join(out, "%s-%s" % (piece, name))
            if piece.startswith("top-"):
                img.save_xpm(base + ".xpm")   # needs transparency
            else:
                img.save(base + ".png")

        states = ["active", "prelight", "pressed"] if focus else ["inactive"]
        for icon in ICONS:
            for state in states:
                img = button(pal, icon, "active" if state == "inactive" else state)
                img.save(os.path.join(out, "%s-%s.png" % (icon, state)))

    act, inact = Palette(v, True), Palette(v, False)
    with open(os.path.join(out, "themerc"), "w") as f:
        f.write(f"""# {THEME}{suffix} xfwm4 theme
# SPDX-License-Identifier: GPL-3.0-or-later
# Generated by xfwm4/render.py. Edit the script, not this file.

active_text_color={hexcol(mix(act.fg, act.fg_alpha, act.bg))}
inactive_text_color={hexcol(mix(inact.fg, inact.fg_alpha, inact.bg))}
title_alignment=center
full_width_title=true
title_shadow_active=false
title_shadow_inactive=false
button_offset={BTN_OFFSET}
button_spacing={BTN_SPACING}
maximized_offset={BTN_OFFSET}
show_app_icon=true
""")


def main():
    if sys.argv[1:] == ["--list"]:
        print("\n".join(file_names()))
        return
    if len(sys.argv) != 3 or sys.argv[1] not in ("light", "dark"):
        sys.exit("usage: render.py light|dark OUTPUT_DIR  or  render.py --list")
    suffix = "" if sys.argv[1] == "light" else "-dark"
    render_variant(sys.argv[2], suffix, VARIANTS[suffix])


if __name__ == "__main__":
    main()
