"""Illustrazioni SVG: rami di eucalipto, rose cipria e il casale usato finché non ci sono le foto."""
import math
import random

LEAF_TONES = [("#a9b8a6", "#8a9f8e"), ("#c0cab8", "#a3b39f"), ("#7d9485", "#5f7a6c"), ("#dcc0b2", "#c9a294")]


def defs():
    """Forme riutilizzate con <use>; va messo una sola volta nella pagina."""
    out = []
    for i, (light, dark) in enumerate(LEAF_TONES):
        # foglia tonda (eucalipto silver dollar) e foglia lunga, entrambe con metà in ombra
        for kind, w in (("t", 46), ("l", 20)):
            top = f"M0 0C14 -{w} 72 -{w} 100 0"
            low = f"M0 0C14 {w} 72 {w} 100 0"
            out.append(f'<g id="{kind}{i}"><path d="{top}C72 {w} 14 {w} 0 0Z" fill="{light}"/>'
                       f'<path d="{low}Z" fill="{dark}"/>'
                       f'<path d="M0 0H92" stroke="#f6f0e3" stroke-opacity=".55" stroke-width="1.6"/></g>')
    petals = []
    for n, dist, rx, ry, fill, turn in ((7, 30, 25, 22, "url(#p1)", 0), (6, 19, 20, 18, "url(#p2)", 25),
                                        (5, 10, 14, 13, "url(#p3)", 50), (3, 4, 8, 7, "url(#p4)", 10)):
        for k in range(n):
            petals.append(f'<ellipse cx="{dist}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="#a9766b" '
                          f'stroke-opacity=".28" transform="rotate({turn + k * 360 / n:.0f})"/>')
    grads = "".join(
        f'<radialGradient id="p{i}" cx=".1" cy=".5" r=".95"><stop offset="0" stop-color="{a}"/>'
        f'<stop offset="1" stop-color="{b}"/></radialGradient>'
        for i, (a, b) in enumerate((("#c99a8d", "#efd9ce"), ("#bd897c", "#e7c8bb"),
                                    ("#ad776b", "#dcb3a6"), ("#96625a", "#c99488")), 1))
    return ('<svg width="0" height="0" class="defs" aria-hidden="true"><defs>' + grads + "".join(out)
            + f'<g id="rosa">{"".join(petals)}</g></defs></svg>')


def branch(p0, p1, p2, pairs=9, size=.6, seed=1, kind="t", blush=.08):
    """Ramo lungo una curva di Bézier, con coppie di foglie che rimpiccioliscono verso la punta."""
    rnd = random.Random(seed)
    leaves = []
    for i in range(pairs + 1):
        t = .06 + .94 * i / pairs
        x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        angle = math.degrees(math.atan2(dy, dx))
        scale = size * (1 - .5 * t)
        sides = (0,) if i == pairs else (-1, 1)
        for side in sides:
            tone = 3 if rnd.random() < blush else rnd.choice((0, 0, 1, 2))
            turn = angle + side * rnd.uniform(48, 74)
            leaves.append(f'<use href="#{kind}{tone}" transform="translate({x:.1f} {y:.1f}) '
                          f'rotate({turn:.0f}) scale({scale * rnd.uniform(.88, 1.12):.2f})"/>')
    stem = (f'<path d="M{p0[0]} {p0[1]}Q{p1[0]} {p1[1]} {p2[0]} {p2[1]}" fill="none" '
            f'stroke="#8b7a68" stroke-width="{4 * size:.1f}" stroke-linecap="round"/>')
    return stem + "".join(leaves)


def rose(x, y, scale, turn=0):
    return f'<use href="#rosa" transform="translate({x} {y}) rotate({turn}) scale({scale})"/>'


def garland():
    """Ghirlanda appoggiata all'arco della foto di copertina (arco: 100..500 x 90..740)."""
    return ('<svg class="garland" viewBox="0 0 600 800" aria-hidden="true">'
            + branch((150, 190), (40, 330), (62, 560), 10, .74, 4)
            + branch((165, 175), (100, 250), (118, 420), 7, .5, 11, "l", .2)
            + branch((150, 175), (240, 40), (440, 74), 10, .72, 7)
            + branch((180, 165), (270, 90), (380, 120), 6, .46, 21, "l", .2)
            + rose(148, 186, 1.15, 12) + rose(208, 122, .8, 40) + rose(98, 262, .78, 70)
            + branch((520, 770), (560, 690), (508, 560), 7, .6, 15)
            + branch((510, 770), (420, 800), (330, 752), 6, .52, 18)
            + rose(500, 748, .95, 20) + rose(440, 766, .62, 60) + "</svg>")


def sprig(seed=3):
    return ('<svg class="sprig" viewBox="0 0 520 130" aria-hidden="true">'
            + branch((260, 76), (150, 20), (24, 72), 8, .46, seed)
            + branch((260, 76), (370, 20), (496, 72), 8, .46, seed + 1)
            + rose(260, 72, .72) + "</svg>")


def bough(seed=8):
    """Ramo grande che esce dal bordo di una fascia."""
    return ('<svg class="bough" viewBox="0 0 420 620" aria-hidden="true">'
            + branch((420, 20), (170, 120), (90, 560), 13, 1.05, seed)
            + branch((420, 0), (260, 40), (40, 230), 9, .8, seed + 3) + "</svg>")


def landscape():
    """Casale tra le colline al tramonto: segnaposto della copertina e della location."""
    def cypress(x, y, h):
        w = h * .13
        return (f'<path d="M{x} {y - h}C{x + w * 1.5:.0f} {y - h * .5:.0f} {x + w:.0f} {y} {x} {y}'
                f'C{x - w:.0f} {y} {x - w * 1.5:.0f} {y - h * .5:.0f} {x} {y - h}Z" fill="#4d6557"/>'
                f'<path d="M{x} {y - h}C{x - w * 1.5:.0f} {y - h * .5:.0f} {x - w:.0f} {y} {x} {y}Z" fill="#647d6d"/>')
    windows = "".join(f'<rect x="{x}" y="{y}" width="17" height="25" rx="2" fill="#8b7a68"/>'
                      for x in (222, 262, 302) for y in (398,))
    rows = "".join(f'<path d="M{200 + i * 6} 540Q{120 + i * 52} 640 {-60 + i * 116} 830" stroke="#7f9583" '
                   'stroke-width="5" fill="none" stroke-dasharray="3 9" stroke-linecap="round"/>' for i in range(7))
    return ('<svg class="scene" viewBox="0 0 500 800" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<defs><linearGradient id="cielo" x2="0" y2="1"><stop stop-color="#f3e3d6"/>'
            '<stop offset=".6" stop-color="#e3bfb1"/></linearGradient></defs>'
            '<rect width="500" height="800" fill="url(#cielo)"/><circle cx="352" cy="262" r="46" fill="#fbf4e6"/>'
            '<path d="M0 372Q110 290 230 346T500 310V800H0Z" fill="#c9c4b4"/>'
            '<path d="M0 420Q150 340 300 402T500 372V800H0Z" fill="#aeb8a4"/>'
            '<path d="M0 492Q170 430 330 462T500 452V800H0Z" fill="#93a68f"/>'
            '<path d="M196 380H338V466H196Z" fill="#efe2cf"/><path d="M338 402H396V466H338Z" fill="#d9c5af"/>'
            '<path d="M184 384L214 350H322L350 384Z" fill="#b98378"/><path d="M338 406V384L388 384 406 406Z" fill="#a06d63"/>'
            + windows + '<path d="M358 466V438a11 11 0 0 1 22 0V466Z" fill="#8b7a68"/>'
            + cypress(158, 474, 150) + cypress(126, 482, 116) + cypress(424, 470, 134)
            + '<path d="M0 556Q240 470 500 548V800H0Z" fill="#a8b79f"/>' + rows + "</svg>")


def photo_placeholder(seed):
    return ('<svg class="scene" viewBox="0 0 400 500" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<rect width="400" height="500" fill="#e6cdc1"/>'
            + branch((60, 520), (120, 300), (290, 90), 11, .95, seed, blush=0)
            + branch((150, 520), (260, 400), (370, 300), 7, .7, seed + 5, "l", 0)
            + rose(120, 420, 1.5, 15) + rose(205, 462, 1.05, 50) + "</svg>")


def roses_placeholder():
    return ('<svg class="scene" viewBox="0 0 300 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<rect width="300" height="300" fill="#aab6a0"/>'
            + branch((150, 160), (60, 120), (10, 20), 6, .7, 12) + branch((150, 160), (250, 90), (285, 10), 6, .7, 17)
            + branch((150, 160), (230, 230), (300, 290), 6, .7, 23)
            + rose(150, 165, 1.7, 8) + rose(62, 226, 1.05, 40) + "</svg>")
