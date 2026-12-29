"""Original lunar courier boards. Only direction letters are consumed from stdout."""
from dataclasses import dataclass
from io import BytesIO
from random import Random

from PIL import Image, ImageDraw


# A dot is open ground, a star is a collectible. All flags are at (5, 3).
BOARDS = {
    "moon":   ("..*###", "##.###", "##....", "#####."),
    "crater": ("...###", "##*..#", "####*#", "####.."),
    "rover":  (".#..#.", "...#..", "#.*##.", "....*."),
}
MOVES = {"R": (1, 0), "D": (0, 1), "U": (0, -1), "L": (-1, 0)}
FLAG = (5, 3)


@dataclass(frozen=True)
class Trip:
    path: tuple
    stars: frozenset
    message: str
    win: bool


def travel(key, output):
    board = BOARDS[key]
    targets = {(x, y) for y, row in enumerate(board) for x, tile in enumerate(row) if tile == "*"}
    path = [(0, 0)]
    error = ""
    for step, command in enumerate("".join(output.split()), 1):
        if step > 64:
            error = "超过 64 步，试着缩短路线。"
            break
        if command not in MOVES:
            error = f"第 {step} 个字符无法识别。只打印 R、D、L、U，注意大写。"
            break
        dx, dy = MOVES[command]
        x, y = path[-1][0] + dx, path[-1][1] + dy
        if not (0 <= x < 6 and 0 <= y < 4):
            error = f"第 {step} 步超出地图。车停在最后一个有效位置。"
            break
        if board[y][x] == "#":
            error = f"第 {step} 步遇到岩石。试着从浅色地砖绕行。"
            break
        path.append((x, y))
    left = frozenset(targets.difference(path))
    win = not error and not left and path[-1] == FLAG
    if win:
        message = f"补给送达！共走了 {len(path)-1} 步，收齐 {len(targets)} 颗星。"
    else:
        message = error or (f"还要收集 {len(left)} 颗星，再去右下角的旗帜。" if left else "星星集齐了，继续开到右下角旗帜。")
    return Trip(tuple(path), left, message, win)


def _sprite(draw, x, y, pixels, colors):
    for j, row in enumerate(pixels):
        for i, ch in enumerate(row):
            if ch in colors:
                draw.point((x + i, y + j), fill=colors[ch])


def board_image(key, trip):
    """Render an integer pixel grid. No program output is interpreted as markup."""
    image = Image.new("RGB", (184, 131), "#101735")
    draw = ImageDraw.Draw(image)
    rng = Random(17)
    for y in range(131):
        draw.line((0, y, 183, y), fill=(16 + y // 8, 23 + y // 11, 53 + y // 5))
    for _ in range(130):
        draw.point((rng.randrange(184), rng.randrange(131)), fill=rng.choice(("#434b8c", "#a9b8f9", "#616ba9")))
    for x, y in ((6, 17), (175, 90), (42, 5), (120, 124)):
        draw.line((x-1, y, x+1, y), "#75ffed")
        draw.line((x, y-1, x, y+1), "#75ffed")

    def pos(pt):
        return 27 + 26 * pt[0], 26 + 26 * pt[1]

    for y, row in enumerate(BOARDS[key]):
        for x, ch in enumerate(row):
            a, b = pos((x, y))
            ground = ch != "#"
            visited = (x, y) in trip.path
            color = "#1b898c" if visited else "#5864ab" if ground else "#252c56"
            draw.rounded_rectangle((a-12, b-10, a+11, b+13), 3, "#0b1230")
            draw.rounded_rectangle((a-12, b-12, a+11, b+10), 3, color)
            draw.line((a-9, b-12, a+8, b-12), "#73e4d7" if visited else "#9aa8ff" if ground else "#343c6b")
            if not ground:
                for i, j, r in ((-4, 0, 4), (3, -3, 5), (5, 4, 2)):
                    draw.ellipse((a+i-r, b+j-r, a+i+r, b+j+r), "#141a39")
                    draw.ellipse((a+i-r, b+j-r-1, a+i+r, b+j+r-2), "#414972")
                    draw.line((a+i-1, b+j-r, a+i+1, b+j-r), "#68749c")
            elif (x, y) in trip.stars:
                _sprite(draw, a-6, b-7, (
                    "......y......",".....ywy.....",".....ywy.....","....yywyy....","yyyywwyyyyyyy",
                    ".ywwyyyyyyyo.","..yyyyyyyyo..","...yyyyyyo...","...yyyyyyo...","..yyyyoyyyo..",
                    "..yyo...oyo..",".yo.......oo."), {"w":"#ffffc0", "y":"#ffd14f", "o":"#ff964e"})
    for p, q in zip(trip.path, trip.path[1:]):
        draw.line((*pos(p), *pos(q)), "#7af4d7", width=2)
    a, b = pos(FLAG)
    draw.rectangle((a-5, b-9, a-4, b+6), "#ffedd4")
    draw.polygon([(a-3,b-9),(a+9,b-5),(a-3,b)], "#ff827c")
    draw.rectangle((a-8,b+6,a-1,b+7), "#ffd68a")
    a, b = pos(trip.path[-1])
    _sprite(draw, a-9, b-10, (
        "............OO....","............YO....","............S.....","....WWWWWWWWW.....",
        "...WWWWWWWWWWW....","..WWNNNNNNNNNWW...","..WWNTTNNNTTNWW...","..WWNTTNNNTTNWW...",
        "..WWNNNNNNNNNWW...","...SSWWWWWWWSS....","......SSSSS.......",".OOOOOOOOOOOOOOO..",
        "OYYOOOOOOOOOOOOOO.","OWWWSSSSSSSSSSSWO.","NNNNNSSNNNSSNNNNN.","NSWSNNNSWSNNNSWSN.",
        "NSSSNNNSSSNNNSSSN.",".NNN...NNN...NNN.."),
        {"O":"#ff8850","Y":"#ffdb80","W":"#fffdea","S":"#a9c5e7","T":"#52ffda","N":"#0e1939"})
    output = BytesIO()
    image.resize((920, 655), Image.Resampling.NEAREST).save(output, format="PNG")
    return output.getvalue()
