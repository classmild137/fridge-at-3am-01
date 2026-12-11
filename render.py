#!/usr/bin/env python3
"""Render the fridge-at-3am entry image with PIL only.

Scene (no text anywhere — the joke is purely visual):
  * Top shelf: a cake with a slice cut out of it, the slice sitting on its
    own little plate with a bite taken, while the cake glances sideways
    at it with a guilty little "o" mouth — pretending it was never touched.
  * Middle shelf (focal point): five leftover tubs in a circle around a
    jar-lid table, one standing on a crate with its arms raised, holding
    a midnight meeting.
  * Bottom shelf: a milk carton standing at attention like a guard, a
    flashlight beam aimed up at the meeting; a pickle jar with one pickle
    leaning out over the rim, watching.
  * A wall clock reads 3:00 and the fridge bulb glows warm against the
    dark blue interior.

Deterministic: no randomness except a fixed-seed droplet list.
Drawn at 2x and downscaled for smooth edges. Output: 1024x1024 PNG.
"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 2                 # supersampling factor
W = H = 1024          # final size
CW, CH = W * S, H * S


def sc(v):
    """Scale a 1024-space coordinate to canvas space."""
    return int(round(v * S))


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pt(x, y):
    return (sc(x), sc(y))


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(w, h, top, bottom):
    g = Image.new("RGB", (1, h))
    px = g.load()
    for y in range(h):
        px[0, y] = lerp(top, bottom, y / max(h - 1, 1))
    return g.resize((w, h))


def radial(size, rgb, max_alpha, power=1.6, invert=False):
    """Small RGBA radial falloff disc; resize to use as glow/vignette.

    Normal: alpha is max_alpha at the centre, fading to 0 at the edge.
    invert=True: alpha is 0 at the centre, rising to max_alpha at the edge
    (for a vignette mask).
    """
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    steps = 48
    for i in range(steps, 0, -1):
        f = i / steps
        a = int(max_alpha * (f if invert else (1 - f)) ** power)
        r = size * i / steps / 2.0
        d.ellipse([size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r],
                  fill=rgb + (a,))
    return img


def eyes(d, cx, cy, gap=15, rx=10, ry=12, look=(0, 0), pupil_r=5):
    """Two white eyes with pupils shifted by `look` (pixels, 1024-space)."""
    for sgn in (-1, 1):
        ex = cx + sgn * gap
        d.ellipse(box(ex - rx, cy - ry, ex + rx, cy + ry), fill=(255, 255, 255))
        d.ellipse(box(ex + look[0] - pupil_r, cy + look[1] - pupil_r,
                    ex + look[0] + pupil_r, cy + look[1] + pupil_r),
                  fill=(24, 32, 44))


def smile(d, cx, cy, w=15, h=8, color=(24, 32, 44), width=3):
    d.arc(box(cx - w, cy - h, cx + w, cy + h), 15, 165, fill=color, width=sc(width))


def mouth_o(d, cx, cy, r=6, color=(24, 32, 44)):
    d.ellipse(box(cx - r, cy - r * 1.25, cx + r, cy + r * 1.25), fill=color)


def arm(d, x0, y0, x1, y1, color, width=5):
    d.line([pt(x0, y0), pt(x1, y1)], fill=color, width=sc(width))
    d.ellipse(box(x1 - width / 2, y1 - width / 2, x1 + width / 2, y1 + width / 2),
              fill=color)


# ---------------------------------------------------------------- scene
def render():
    img = vgrad(CW, CH, (26, 44, 71), (11, 21, 38))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- fridge walls: darker side strips + back-wall seams
    d.rectangle(box(26, 26, 92, 998), fill=(10, 19, 34, 255))
    d.rectangle(box(932, 26, 998, 998), fill=(10, 19, 34, 255))
    d.line([pt(92, 26), pt(92, 998)], fill=(52, 72, 100, 255), width=sc(2))
    d.line([pt(932, 26), pt(932, 998)], fill=(52, 72, 100, 255), width=sc(2))
    d.line([pt(512, 26), pt(512, 998)], fill=(38, 56, 82, 160), width=sc(2))

    # ---- condensation droplets on the back wall (fixed seed)
    rng = random.Random(7)
    for _ in range(26):
        x = rng.randint(120, 900)
        y = rng.randint(60, 960)
        r = rng.uniform(1.5, 3.5)
        a = rng.randint(28, 80)
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=(190, 220, 245, a))

    # ---- wall clock, 3:00 (upper left)
    d.ellipse(box(108, 103, 192, 187), fill=(232, 238, 244, 255),
              outline=(30, 40, 56, 255), width=sc(5))
    for k in range(12):
        import math
        ang = math.radians(k * 30)
        x0 = 150 + 32 * math.sin(ang)
        y0 = 145 - 32 * math.cos(ang)
        x1 = 150 + 37 * math.sin(ang)
        y1 = 145 - 37 * math.cos(ang)
        d.line([pt(x0, y0), pt(x1, y1)], fill=(30, 40, 56, 255), width=sc(3))
    d.line([pt(150, 145), pt(150, 117)], fill=(30, 40, 56, 255), width=sc(4))  # minute -> 12
    d.line([pt(150, 145), pt(176, 145)], fill=(30, 40, 56, 255), width=sc(4))  # hour -> 3
    d.ellipse(box(146, 141, 154, 149), fill=(214, 74, 56, 255))

    # ---- shelves (drawn before the things standing on them)
    def shelf(y):
        d.rounded_rectangle(box(40, y, 984, y + 18), radius=sc(8),
                            fill=(126, 143, 163, 255))
        d.rectangle(box(40, y, 984, y + 6), fill=(168, 186, 203, 255))
        d.line([pt(40, y + 18), pt(984, y + 18)], fill=(74, 90, 110, 255),
               width=sc(3))

    # ---- top shelf: the cake pretending it was never touched
    # plate
    d.ellipse(box(120, 306, 390, 334), fill=(214, 222, 230, 255))
    d.ellipse(box(120, 306, 390, 322), fill=(238, 243, 247, 255))
    # main cake body: sponge, cream, pink frosting with drips
    d.rounded_rectangle(box(168, 244, 292, 312), radius=sc(6), fill=(242, 193, 132, 255))
    d.rectangle(box(168, 272, 292, 282), fill=(255, 243, 214, 255))
    d.rounded_rectangle(box(168, 236, 292, 258), radius=sc(8), fill=(244, 159, 177, 255))
    for dx in (182, 210, 238, 266):
        d.ellipse(box(dx, 252, dx + 12, 268), fill=(244, 159, 177, 255))
    d.ellipse(box(222, 222, 240, 240), fill=(217, 58, 78, 255))  # cherry
    d.line([pt(231, 240), pt(231, 228)], fill=(60, 120, 60, 255), width=sc(3))
    # fork stuck in the cake, tilted
    d.line([pt(262, 214), pt(282, 252)], fill=(210, 218, 226, 255), width=sc(5))
    for k in range(3):
        d.line([pt(256 + k * 5, 206), pt(260 + k * 5, 216)],
               fill=(210, 218, 226, 255), width=sc(3))
    # guilty face on the cake, glancing right at the missing slice
    eyes(d, 230, 282, gap=14, rx=8, ry=10, look=(4, 0), pupil_r=4)
    mouth_o(d, 230, 302, r=5)
    # the missing slice, alone on its own plate, with a bite out of it
    d.ellipse(box(322, 310, 428, 330), fill=(214, 222, 230, 255))
    d.ellipse(box(322, 310, 428, 320), fill=(238, 243, 247, 255))
    d.rounded_rectangle(box(344, 262, 390, 312), radius=sc(5),
                        fill=(242, 193, 132, 255))
    d.rectangle(box(344, 288, 390, 296), fill=(255, 243, 214, 255))
    d.rounded_rectangle(box(344, 254, 390, 270), radius=sc(6),
                        fill=(244, 159, 177, 255))
    d.ellipse(box(352, 266, 362, 278), fill=(244, 159, 177, 255))
    # bite taken out of the slice's top-right corner (back-wall colour)
    d.ellipse(box(378, 246, 400, 268), fill=(22, 38, 63, 255))
    shelf(318)

    # ---- middle shelf: the leftovers' midnight meeting (focal point)
    def tub(x0, y0, x1, y1, body, lid, face_look=(0, 0), speaker=False):
        d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(10), fill=body)
        d.rounded_rectangle(box(x0 - 3, y0 - 12, x1 + 3, y0 + 8), radius=sc(7),
                            fill=lid)
        d.line([pt(x0, y0 - 4), pt(x1, y0 - 4)], fill=(255, 255, 255, 90),
               width=sc(2))
        cy = y0 + 26
        eyes(d, (x0 + x1) // 2, cy, gap=15, rx=10, ry=12,
             look=face_look, pupil_r=5)
        if speaker:
            mouth_o(d, (x0 + x1) // 2, cy + 22, r=7)
            arm(d, x0 + 4, y0 + 52, x0 - 16, y0 + 22, (24, 32, 44))
            arm(d, x1 - 4, y0 + 52, x1 + 16, y0 + 22, (24, 32, 44))
        else:
            smile(d, (x0 + x1) // 2, cy + 16, w=13, h=7)

    # back row, looking toward the speaker
    tub(348, 522, 434, 600, (111, 199, 155, 255), (84, 164, 122, 255),
        face_look=(5, 0))
    tub(590, 522, 676, 600, (255, 138, 112, 255), (224, 106, 82, 255),
        face_look=(-5, 0))
    # crate the speaker stands on
    d.rounded_rectangle(box(462, 546, 562, 608), radius=sc(6),
                        fill=(176, 132, 84, 255))
    d.line([pt(462, 566), pt(562, 566)], fill=(140, 102, 62, 255), width=sc(4))
    d.line([pt(512, 546), pt(512, 608)], fill=(140, 102, 62, 255), width=sc(4))
    # the speaker
    tub(470, 466, 554, 546, (255, 209, 102, 255), (224, 172, 66, 255),
        face_look=(0, 2), speaker=True)
    # jar-lid table in the middle of the circle, one cracker on it
    d.ellipse(box(434, 592, 590, 612), fill=(196, 206, 216, 255))
    d.ellipse(box(434, 592, 590, 602), fill=(226, 232, 238, 255))
    d.ellipse(box(500, 580, 524, 596), fill=(232, 196, 130, 255))
    d.ellipse(box(508, 586, 514, 592), fill=(180, 140, 80, 255))
    # front row, looking up at the speaker
    tub(372, 532, 458, 610, (111, 179, 224, 255), (84, 146, 190, 255),
        face_look=(4, -3))
    tub(566, 532, 652, 610, (179, 157, 219, 255), (146, 124, 186, 255),
        face_look=(-4, -3))
    # crumbs on the shelf by the table
    for (cx, cy, r) in ((446, 614, 3), (596, 616, 3), (520, 618, 2)):
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=(232, 196, 130, 255))
    shelf(608)

    # ---- bottom shelf: the milk standing guard + the pickle jar
    # pickle jar (left), one pickle leaning out, watching
    d.rounded_rectangle(box(168, 800, 268, 888), radius=sc(14),
                        fill=(150, 190, 110, 110))
    d.rounded_rectangle(box(168, 800, 268, 888), radius=sc(14),
                        outline=(220, 240, 220, 200), width=sc(3))
    for px in (186, 208, 230):
        d.rounded_rectangle(box(px, 812, px + 16, 884), radius=sc(8),
                            fill=(111, 158, 68, 255))
        d.ellipse(box(px + 4, 822, px + 12, 830), fill=(90, 130, 52, 255))
    d.rounded_rectangle(box(162, 784, 274, 804), radius=sc(8),
                        fill=(196, 120, 80, 255))
    # leaning pickle with eyes
    d.line([pt(268, 806), pt(302, 748)], fill=(111, 158, 68, 255), width=sc(24))
    d.line([pt(268, 806), pt(302, 748)], fill=(140, 190, 92, 255), width=sc(14))
    eyes(d, 300, 742, gap=9, rx=6, ry=7, look=(3, 1), pupil_r=3)

    # milk carton (right): gable top, stern guard face, flashlight beam
    d.polygon([pt(758, 744), pt(852, 744), pt(830, 700), pt(780, 700)],
              fill=(242, 245, 247, 255))
    d.rectangle(box(758, 744, 852, 888), fill=(242, 245, 247, 255))
    d.rectangle(box(758, 800, 852, 836), fill=(47, 111, 178, 255))
    d.ellipse(box(788, 806, 822, 830), fill=(255, 255, 255, 255))
    d.polygon([pt(792, 700), pt(818, 700), pt(812, 688), pt(798, 688)],
              fill=(217, 79, 61, 255))
    d.line([pt(758, 744), pt(852, 744)], fill=(200, 208, 216, 255), width=sc(3))
    # stern face: angled brows, flat mouth
    eyes(d, 805, 772, gap=16, rx=10, ry=12, look=(-3, 0), pupil_r=5)
    d.line([pt(781, 752), pt(799, 758)], fill=(24, 32, 44, 255), width=sc(4))
    d.line([pt(829, 752), pt(811, 758)], fill=(24, 32, 44, 255), width=sc(4))
    d.line([pt(792, 800 - 14), pt(818, 800 - 14)], fill=(24, 32, 44, 255),
           width=sc(4))
    # arms akimbo + flashlight in the left hand, beam up at the meeting
    arm(d, 760, 830, 738, 862, (24, 32, 44))
    d.polygon([pt(748, 800), pt(646, 668), pt(676, 700)],
              fill=(255, 214, 110, 70))
    d.polygon([pt(748, 800), pt(660, 690), pt(676, 700)],
              fill=(255, 226, 140, 60))
    d.rounded_rectangle(box(736, 792, 756, 812), radius=sc(4),
                        fill=(60, 70, 84, 255))
    d.ellipse(box(752, 796, 762, 808), fill=(255, 240, 180, 255))
    shelf(888)

    # ---- fridge bulb + warm glow over the meeting
    glow = radial(256, (255, 205, 110), 150)
    img.paste(glow.resize((sc(640), sc(640)), Image.BICUBIC),
              (sc(512 - 320), sc(90 - 320)), glow.resize((sc(640), sc(640)),
              Image.BICUBIC))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(box(494, 26, 530, 52), fill=(120, 128, 140, 255))
    d.ellipse(box(490, 58, 534, 102), fill=(255, 243, 196, 255))
    d.ellipse(box(498, 66, 526, 94), fill=(255, 250, 220, 255))
    # soft light pool on the middle shelf
    pool = radial(256, (255, 214, 130), 70)
    pool = pool.resize((sc(560), sc(200)), Image.BICUBIC)
    img.paste(pool, (sc(512 - 280), sc(560 - 100)), pool)

    # ---- vignette: darken the corners so the meeting pops
    vig = radial(256, (255, 255, 255), 190, power=1.2, invert=True)
    vig = vig.resize((CW + 500, CH + 500), Image.BICUBIC)
    vig_full = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    vig_full.paste(vig, (-250, -250), vig)
    dark = Image.new("RGBA", (CW, CH), (4, 8, 16, 255))
    img = Image.composite(dark, img.convert("RGBA"), vig_full.split()[3])

    # ---- door frame
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(box(0, 0, 1024, 26), fill=(5, 8, 15, 255))
    d.rectangle(box(0, 998, 1024, 1024), fill=(5, 8, 15, 255))
    d.rectangle(box(0, 0, 26, 1024), fill=(5, 8, 15, 255))
    d.rectangle(box(998, 0, 1024, 1024), fill=(5, 8, 15, 255))
    d.line([pt(26, 26), pt(998, 26)], fill=(70, 90, 118, 255), width=sc(2))
    d.line([pt(26, 998), pt(998, 998)], fill=(70, 90, 118, 255), width=sc(2))

    return img.resize((W, H), Image.LANCZOS).convert("RGB")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    dst = os.path.join(out_dir, "entry.png")
    img = render()
    os.makedirs(out_dir, exist_ok=True)
    img.save(dst, "PNG", optimize=True)
    print("rendered %s (%d bytes, %dx%d)"
          % (dst, os.path.getsize(dst), W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
