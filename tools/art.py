"""Turn a generated picture into one the arena can use.

A picture comes out of ComfyUI as a big smooth PNG. The arena wants three
other things, and this is how each was made; `docs/ART.md` says which
picture went through which.

    python3 tools/art.py pixel   in.png out.png [--width 448] [--colours 48]
    python3 tools/art.py cutout  in.png out.png [--width 300] [--colours 32]
    python3 tools/art.py paper   in.png out.pbm [--width 384]
    python3 tools/art.py tower   in.png out.png --box x0,y0,x1,y1 --cap N --base N --bricks N [--skip N] [--width 104]

`pixel` makes real pixel art of a background: every block of the picture
becomes one pixel of its average colour, and the colours are then cut down to
a small palette, which is what makes the result flat instead of blurred. The
page draws it large with hard edges.

`cutout` does the same to a thing photographed on one flat colour, and makes
that colour transparent first, working inwards from the edges of the picture
so that the same colour inside the thing is left alone.

`tower` is `cutout` for a tower of bricks that should come in more than one
height. `--box` is the part of the picture that is the tower. After it has
been shrunk, its top `--cap` rows of pixels are its battlements and its
bottom `--base` rows are its foot. Of the rows of pixels between, the first
`--skip` are left out (a window, say) and the next `--bricks` are kept. The
bricks of a hand-drawn wall are not all one height, so the numbers are
counted off the picture: end on a line of mortar and the cut does not show.
One drawn tower gives the three heights of the podium that way, all in the
same colours.

`paper` makes the black and white dots the thermal printer prints (a binary
PBM, `P4`), with the empty rows above and below cut off.

Standard library only. It leans on one program that is not Python: `sips`,
which every Mac has, to read a PNG. That is why this is a tool beside the
game and not part of it: the game never needs to read a PNG.
"""

import struct
import subprocess
import sys
import tempfile
import zlib


def read(path):
    """The picture as (width, height, rows of (r, g, b))."""
    with tempfile.TemporaryDirectory() as folder:
        bmp = folder + "/picture.bmp"
        subprocess.run(["sips", "-s", "format", "bmp", path, "--out", bmp],
                       check=True, capture_output=True)
        with open(bmp, "rb") as file:
            data = file.read()
    offset, = struct.unpack_from("<I", data, 10)
    width, height = struct.unpack_from("<ii", data, 18)
    step = struct.unpack_from("<H", data, 28)[0] // 8
    stride = (width * step + 3) & ~3
    rows = []
    for y in range(abs(height)):
        at = offset + y * stride
        row = data[at:at + width * step]
        rows.append([(row[x * step + 2], row[x * step + 1], row[x * step]) for x in range(width)])
    if height > 0:
        rows.reverse()  # a BMP is stored bottom row first
    return width, abs(height), rows


def shrink(rows, across, clear=None):
    """Every block of the picture as one pixel: the average of what was in it.

    `clear` marks pixels that are not part of the picture. A block that is
    mostly clear becomes clear (None), and the rest take their colour only
    from the pixels that count.
    """
    height, width = len(rows), len(rows[0])
    block = width / across
    down = round(height / block)
    out = []
    for j in range(down):
        y0, y1 = int(j * block), max(int(j * block) + 1, int((j + 1) * block))
        line = []
        for i in range(across):
            x0, x1 = int(i * block), max(int(i * block) + 1, int((i + 1) * block))
            r = g = b = n = total = 0
            for y in range(y0, min(y1, height)):
                row = rows[y]
                for x in range(x0, min(x1, width)):
                    total += 1
                    if clear and clear[y][x]:
                        continue
                    pr, pg, pb = row[x]
                    r += pr; g += pg; b += pb; n += 1
            line.append((r // n, g // n, b // n) if n * 2 > total else None)
        out.append(line)
    return out


def palette_for(colours, count):
    """`count` colours that stand for all of these: median cut.

    The box of colours is split again and again across its longest side, at
    the middle pixel, until there are enough boxes; each box's average is one
    colour of the palette.
    """
    boxes = [sorted(colours)]
    while len(boxes) < count:
        boxes.sort(key=lambda box: -len(box) * max(
            max(c[k] for c in box) - min(c[k] for c in box) for k in range(3)))
        box = boxes.pop(0)
        if len(box) < 2:
            boxes.append(box)
            break
        side = max(range(3), key=lambda k: max(c[k] for c in box) - min(c[k] for c in box))
        box.sort(key=lambda c: c[side])
        boxes += [box[:len(box) // 2], box[len(box) // 2:]]
    return [tuple(sum(c[k] for c in box) // len(box) for k in range(3)) for box in boxes if box]


def to_palette(rows, count):
    """The picture in at most `count` colours: (palette, rows of indexes).

    Index 0 is kept for "nothing here" when the picture has clear pixels.
    """
    solid = [c for row in rows for c in row if c is not None]
    holes = len(solid) < sum(len(row) for row in rows)
    palette = palette_for(solid, count - (1 if holes else 0))
    nearest = {}

    def index(colour):
        if colour not in nearest:
            r, g, b = colour
            nearest[colour] = min(range(len(palette)), key=lambda i: (
                (palette[i][0] - r) ** 2 + (palette[i][1] - g) ** 2 + (palette[i][2] - b) ** 2))
        return nearest[colour] + (1 if holes else 0)

    indexed = [[0 if c is None else index(c) for c in row] for row in rows]
    return ([(0, 0, 0)] if holes else []) + palette, indexed, holes


def write_png(path, palette, indexed, holes):
    """An indexed PNG: small, exact, and index 0 transparent if there are holes."""
    height, width = len(indexed), len(indexed[0])

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    raw = b"".join(b"\x00" + bytes(row) for row in indexed)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
    data += chunk(b"PLTE", b"".join(bytes(c) for c in palette))
    if holes:
        data += chunk(b"tRNS", b"\x00")
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as file:
        file.write(data)


def backdrop_of(rows, tolerance=60):
    """Which pixels are the flat colour the thing was photographed on.

    The colour is whatever the four corners are. Starting from every pixel
    on the edge of the picture, anything close to that colour and touching
    what has already been found is backdrop; the same green on the inside of
    the thing is never reached and stays.
    """
    height, width = len(rows), len(rows[0])
    corners = [rows[y][x] for y in (0, height - 1) for x in (0, width - 1)]
    key = tuple(sorted(c[k] for c in corners)[1] for k in range(3))
    limit = tolerance * tolerance

    def like(x, y):
        r, g, b = rows[y][x]
        return (r - key[0]) ** 2 + (g - key[1]) ** 2 + (b - key[2]) ** 2 <= limit

    clear = [[False] * width for _ in range(height)]
    edge = [(x, y) for x in range(width) for y in (0, height - 1)]
    edge += [(x, y) for y in range(height) for x in (0, width - 1)]
    stack = [(x, y) for x, y in edge if like(x, y)]
    for x, y in stack:
        clear[y][x] = True
    while stack:
        x, y = stack.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < width and 0 <= ny < height and not clear[ny][nx] and like(nx, ny):
                clear[ny][nx] = True
                stack.append((nx, ny))
    return clear


def trim(rows):
    """The picture without the empty rows and columns round it."""
    ys = [y for y, row in enumerate(rows) if any(c is not None for c in row)]
    xs = [x for x in range(len(rows[0])) if any(row[x] is not None for row in rows)]
    return [row[min(xs):max(xs) + 1] for row in rows[min(ys):max(ys) + 1]]


def pixel(source, target, width=448, colours=48):
    _, _, rows = read(source)
    small = shrink(rows, width)
    write_png(target, *to_palette(small, colours))
    print(f"{target}: {width} x {len(small)}, {colours} colours")


def cutout(source, target, width=300, colours=32):
    _, _, rows = read(source)
    small = trim(shrink(rows, width, backdrop_of(rows)))
    write_png(target, *to_palette(small, colours))
    print(f"{target}: {len(small[0])} x {len(small)}, {colours} colours, cut out")


def tower(source, target, box, cap, base, bricks, skip=0, width=104, colours=32):
    _, _, rows = read(source)
    x0, y0, x1, y1 = (int(n) for n in box.split(","))
    rows = [row[x0:x1] for row in rows[y0:y1]]
    small = shrink(rows, width, backdrop_of(rows))
    palette, indexed, holes = to_palette(small, colours)
    indexed = indexed[:cap] + indexed[cap + skip:cap + skip + bricks] + indexed[len(indexed) - base:]
    write_png(target, palette, indexed, holes)
    print(f"{target}: {width} x {len(indexed)}, {bricks} rows of brick")


def paper(source, target, width=384):
    _, _, rows = read(source)
    small = shrink(rows, width)
    black = [[(r * 299 + g * 587 + b * 114) // 1000 < 140 for r, g, b in row] for row in small]
    while black and not any(black[0]):
        black.pop(0)
    while black and not any(black[-1]):
        black.pop()
    stride = (width + 7) // 8
    with open(target, "wb") as file:
        file.write(b"P4\n%d %d\n" % (width, len(black)))
        for row in black:
            packed = bytearray(stride)
            for x, bit in enumerate(row):
                if bit:
                    packed[x // 8] |= 0x80 >> (x % 8)
            file.write(bytes(packed))
    print(f"{target}: {width} x {len(black)} dots, {round(len(black) / 8)} mm of paper")


if __name__ == "__main__":
    args = sys.argv[1:]
    options = {}
    for name in ("width", "colours", "box", "cap", "base", "bricks", "skip"):
        if "--" + name in args:
            at = args.index("--" + name)
            options[name] = args[at + 1] if name == "box" else int(args[at + 1])
            del args[at:at + 2]
    commands = {"pixel": pixel, "cutout": cutout, "paper": paper, "tower": tower}
    if len(args) != 3 or args[0] not in commands:
        sys.exit(__doc__)
    commands[args[0]](args[1], args[2], **options)
