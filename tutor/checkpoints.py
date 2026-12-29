"""Output checks for course projects and practical cases, independent of exercise grades."""
import re
from .moon import BOARDS, travel
from .projects import TRAINING

CASE_OUTPUT = {case.id: case.target_output for case in TRAINING}


def target(key):
    if key in CASE_OUTPUT:
        return "按上面的改造要求运行，逐行核对下面的输出。"
    if key in BOARDS:
        return "收齐星星并抵达旗帜"
    return TARGETS[key][0]


def passes(key, text):
    if key in CASE_OUTPUT:
        return text.splitlines() == CASE_OUTPUT[key].splitlines()
    if key in BOARDS:
        return travel(key, text).win
    return bool(TARGETS[key][1](text.rstrip("\n")))


def grid(text, width, symbols):
    rows = text.splitlines()
    return (len(rows) == width and all(len(r) == width for r in rows)
            and set(text.replace("\n","")) == set(symbols))


def ranking(text):
    rows = [r.split() for r in text.splitlines()]
    return len(rows) >= 4 and rows[0][0:1] == ["1"] and rows[0][-1:] == ["10"]


def ascii_frame(text):
    rows = text.splitlines()
    return (len(rows) > 2 and len(rows[0]) > 2 and len(set(rows[0])) == 1
            and rows[0].strip() and rows[0] == rows[-1] and
            all(len(r) == len(rows[0]) and r[0] == r[-1] == rows[0][0] for r in rows))


TARGETS = {
    "clock": ("把 3601 秒显示为 01:00:01", lambda t: t.strip() == "01:00:01"),
    "stars": ("保留原星座并点亮 (2, 2)", lambda t: t == ".*...\n*.*.*\n..**."),
    "cloud": ("沿用示例输入，只输出出现至少两次的词和次数", lambda t: sorted(t.splitlines()) == sorted(["太空 4", "音乐 2", "猫 2"])),
    "duo": ("给第二份歌单加入摇滚，显示默契度 75%", lambda t: "摇滚" in t and "75%" in t),
    "combo": ("再调用一次 blue，四次分别输出 1、2、1、2 颗星", lambda t: t.split() == ["★","★★","★","★★"]),
    "tree": ("让树长到七层，最后一排 13 颗星", lambda t: [len(r.strip()) for r in t.splitlines() if "*" in r] == list(range(1,14,2))),
    "tickets": ("用 2 hi 3 试跑，保留非整数提示并输出有效总价 40 元", lambda t: "整数" in t and re.search(r"\b40\s*元", t)),
    "postcard": ("保留原有两行，另起一行添加署名", lambda t: len(t.splitlines()) >= 3 and "给明天的我" in t and bool(t.splitlines()[-1].strip("✦ "))),
    "password": ("生成 20 位课堂示例，并打印长度 20", lambda t: re.fullmatch(r"\S{20}\n长度[:：]\s*20", t)),
    "ascii": ("在字符画四周添加同一种非空白字符组成的矩形边框", ascii_frame),
    "bmi": ("身高输入 0，程序正常结束并提示身高无效", lambda t: "身高" in t and re.search("无效|大于|正数|错误|不合法|不能",t)),
    "guess": ("用 3、8、7 三行输入猜中，打印第 3 次或共 3 次", lambda t: "猜中" in t and re.search(r"3\s*次",t)),
    "ledger": ("在示例中加一笔 5 元图书费，保留交通退款后的 2 元", lambda t: "图书 5.00 元" in t and "交通 2.00 元" in t),
    "quiz": ("修改输入，让两题全部答对", lambda t: "得分: 2/2" in t and t.count("答对了") == 2),
    "todo": ("在清单中显示至少一个已完成项 [x] 和一个待办项 [ ]", lambda t: "[x]" in t.lower() and "[ ]" in t),
    "pattern": ("使用 # 画出 8 × 8 的空心正方形", lambda t: t.splitlines() == ["#"*8]+["#      #"]*6+["#"*8]),
    "pet": ("一次喂 10 份，输出的能量上限为 8 颗心", lambda t: max((r.count("♥") for r in t.splitlines()),default=0)==8),
    "mosaic": ("生成由 0、1、2 三种颜色组成的 8 × 8 方格", lambda t: grid(t,8,"012")),
    "rank": ("新增一位 10 分选手，输出至少四名选手，第一名为 10 分", ranking),
    "radar": ("把上限改为 1024，第一轮探测 512，最终找到宝箱", lambda t: t.startswith("1 1024 探测 512") and "找到宝箱" in t),
    "testbot": ("增加 190、191 两个上限用例，打印五个用例的通过标记", lambda t: all(f"{n} ✓" in t.splitlines() for n in (119,120,121,190,191))),
    "pulse": ("把每小节最后一个鼓点换成休止符 -，保留两小节", lambda t: t.splitlines()==["咚 哒 -"]*2),
    "menu": ("新增免费和收费饮品各一种，显示五种饮品及价格或售罄提示", lambda t: len(t.splitlines())>=5 and len(re.findall(r" 0 元",t))>=2 and "暂无供应" in t and len(re.findall(r" [1-9]\d* 元",t))>=2),
    "gate": ("使用示例输入，开放 C3 并继续拦住 B0", lambda t: "登机 C3" in t and "核对 B0" in t),
    "kit": ("增加 pandas 和 statistics 两项检测", lambda t: "pandas " in t and "statistics 已找到" in t),
    "headline": ("输入 <h1>月球晨报</h1>，让书签显示月球晨报", lambda t: t.strip().lstrip("★ ")=="月球晨报"),
}
