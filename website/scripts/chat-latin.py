"""Build ChatImage Latin with Python 3.10+ and fonttools==4.56.0."""

from pathlib import Path
import re

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

# Original pixel drawings. Each group is a row, top to bottom. The baseline
# follows row seven. An eighth row is available for descenders.
PIXELS = r"""
! # # # # # . #
" #.# #.# #.#
# .#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.
$ ..#.. .#### #.#.. .###. ..#.# ####. ..#..
% ##..# ##.#. ...#. ..#.. .#... .#.## #..##
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
' # # #
( ..# .#. #.. #.. #.. .#. ..#
) #.. .#. ..# ..# ..# .#. #..
* ... ... #.# .#. #.#
+ ..... ..#.. ..#.. ##### ..#.. ..#..
, . . . . . . # #
- ..... ..... ..... #####
. . . . . . . #
/ ....# ....# ...#. ..#.. .#... #.... #....
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. #####
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ####. ....# ....# .###. ....# ....# ####.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... #.... ####. ....# #...# .###.
6 .###. #.... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ...#. ..#.. .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ....# .###.
: . . # . . . #
; . . # . . . # #
< ...# ..#. .#.. #... .#.. ..#. ...#
= ..... ..... ##### ..... #####
> #... .#.. ..#. ...# ..#. .#.. #...
? .###. #...# ....# ...#. ..#.. ..... ..#..
@ .####. #....# #.##.# #.#.## #.#### #..... .####.
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .#### #.... #.... #.... #.... #.... .####
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .#### #.... #.... #.### #...# #...# .###.
H #...# #...# #...# ##### #...# #...# #...#
I ### .#. .#. .#. .#. .#. ###
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# ##..# ##..# #.#.# #..## #..## #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# ##.## #...#
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
[ ### #.. #.. #.. #.. #.. ###
\ #.... #.... .#... ..#.. ...#. ....# ....#
] ### ..# ..# ..# ..# ..# ###
^ ..#.. .#.#. #...#
_ ..... ..... ..... ..... ..... ..... ..... #####
` #. .#
a ..... ..... .###. ....# .#### #...# .####
b #.... #.... ####. #...# #...# #...# ####.
c ..... ..... .#### #.... #.... #.... .####
d ....# ....# .#### #...# #...# #...# .####
e ..... ..... .###. #...# ##### #.... .###.
f ..## .#.. #### .#.. .#.. .#.. .#..
g ..... ..... .#### #...# #...# .#### ....# .###.
h #.... #.... ####. #...# #...# #...# #...#
i # . # # # # #
j ...#. ..... ...#. ...#. ...#. ...#. #..#. .##..
k #... #... #..# #.#. ##.. #.#. #..#
l #. #. #. #. #. #. .#
m ..... ..... ####. #.#.# #.#.# #.#.# #.#.#
n ..... ..... ####. #...# #...# #...# #...#
o ..... ..... .###. #...# #...# #...# .###.
p ..... ..... ####. #...# #...# ####. #.... #....
q ..... ..... .#### #...# #...# .#### ....# ....#
r ..... ..... #.##. ##..# #.... #.... #....
s ..... ..... .#### #.... .###. ....# ####.
t .#. .#. ### .#. .#. .#. ..#
u ..... ..... #...# #...# #...# #...# .####
v ..... ..... #...# #...# #...# .#.#. ..#..
w ..... ..... #...# #.#.# #.#.# #.#.# .####
x ..... ..... #...# .#.#. ..#.. .#.#. #...#
y ..... ..... #...# #...# #...# .#### ....# ####.
z ..... ..... ##### ...#. ..#.. .#... #####
{ ..# .#. .#. #.. .#. .#. ..#
| # # # # # # #
} #.. .#. .#. ..# .#. .#. #..
~ ...... ...... .##..# #..##.
"""
UNIT = 128


def draw(rows):
    pen = TTGlyphPen(None)
    for row, line in enumerate(rows):
        top = (7 - row) * UNIT
        for run in re.finditer(r"#+", line):
            left, right = run.start() * UNIT, run.end() * UNIT
            pen.moveTo((left, top))
            pen.lineTo((right, top))
            pen.lineTo((right, top - UNIT))
            pen.lineTo((left, top - UNIT))
            pen.closePath()
    return pen.glyph()


def build():
    bitmap = {".notdef": ["#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####"],
              "space": ["..."]}
    cmap = {32: "space"}
    for line in PIXELS.strip().splitlines():
        char, *rows = line.split()
        assert len(char) == 1 and len(rows) <= 8
        assert all(len(row) == len(rows[0]) and set(row) <= {"#", "."} for row in rows)
        name = f"uni{ord(char):04X}"
        cmap[ord(char)] = name
        bitmap[name] = rows
    assert list(cmap) == list(range(32, 127))

    builder = FontBuilder(8 * UNIT)
    builder.font["head"].created = builder.font["head"].modified = 2082844800  # Unix epoch
    builder.setupGlyphOrder(list(bitmap))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf({name: draw(rows) for name, rows in bitmap.items()})
    # Store only the drawn width (three cells for a space). The chat UI
    # adds one grid cell, 0.125em, of letter-spacing to Latin and CJK alike.
    builder.setupHorizontalMetrics({
        name: (len(rows[0]) * UNIT, 0) for name, rows in bitmap.items()
    })
    builder.setupHorizontalHeader(ascent=7 * UNIT, descent=-UNIT, lineGap=0)
    builder.setupOS2(sTypoAscender=7 * UNIT, sTypoDescender=-UNIT, sTypoLineGap=0,
                     usWinAscent=7 * UNIT, usWinDescent=UNIT, fsType=0,
                     sxHeight=5 * UNIT, sCapHeight=7 * UNIT)
    builder.setupNameTable({
        "familyName": "ChatImage Latin", "styleName": "Regular",
        "fullName": "ChatImage Latin Regular", "psName": "ChatImageLatin-Regular",
        "uniqueFontIdentifier": "ChatImageLatin-Regular-1.0", "version": "Version 1.0",
    })
    builder.setupPost()
    builder.font.flavor = "woff"
    builder.save(Path(__file__).resolve().parents[1] / "shared/media/chat-latin.woff")


if __name__ == "__main__":
    build()
