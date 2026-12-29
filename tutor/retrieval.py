"""Local lexical retrieval. Only public teaching material is indexed."""
from __future__ import annotations

import re

from .knowledge import LESSONS, TOPICS
from .questions import BANK

# Concise Chinese notes based on the linked Python reference sections.
NOTES = [
    ("列表", "append 与 extend", "append 把参数整体放到末尾，extend 逐项加入可迭代对象。两者都修改原列表并返回 None。",
     "a = [1]\na.append([2, 3])\nb = [1]\nb.extend([2, 3])\nprint(a, b)", "tutorial/datastructures.html#more-on-lists"),
    ("列表", "切片", "切片包含起点，不含终点。省略起止值且步长是 -1 时，会以相反顺序取出元素。",
     "values = [2, 4, 6, 8]\nprint(values[1:3], values[::-1])", "library/stdtypes.html#common-sequence-operations"),
    ("列表", "创建与索引", "第一个元素下标为 0，长度为 n 的非空列表最后一个非负下标是 n−1。负下标从末尾计数。",
     "values = ['甲', '乙']\nprint(values[0], values[-1])", "tutorial/introduction.html#lists"),
    ("列表", "遍历与修改", "删除元素会改变后续下标。可以遍历副本，或把需要保留的元素收集到新列表。",
     "values = [0, 1, 0, 2]\nkept = [v for v in values if v != 0]\nprint(kept)", "tutorial/controlflow.html#for-statements"),
    ("循环", "range 与 for", "range 依次产生整数，从起点开始，遇到或越过终点前停止。正步长下起点等于终点时没有元素。",
     "for n in range(2, 8, 2):\n    print(n)", "tutorial/controlflow.html#the-range-function"),
    ("循环", "while 终止", "while 每轮开始前判断条件。循环体应推进状态或在适当时退出。",
     "left = 3\nwhile left > 0:\n    print(left)\n    left -= 1", "reference/compound_stmts.html#the-while-statement"),
    ("循环", "break 与 continue", "break 退出最近一层循环，continue 跳过本轮余下语句，继续下一轮。",
     "for n in range(5):\n    if n == 2:\n        continue\n    print(n)", "tutorial/controlflow.html#break-and-continue-statements"),
    ("循环", "循环累加", "把初值放在循环外，在循环体里用上一轮结果更新累计值。",
     "total = 0\nfor value in [1, 3, 5]:\n    total += value\nprint(total)", "tutorial/controlflow.html#for-statements"),
    ("字典", "get 默认值", "get 在键缺失时返回指定的默认值，不会把这个键写进字典。",
     "prices = {}\nprint(prices.get('tea', 0))\nprint(prices)", "library/stdtypes.html#dict.get"),
    ("函数", "return", "print 把信息写到输出流，return 把结果交给调用者。普通函数执行到末尾会返回 None。",
     "def double(x):\n    return 2 * x\n\nprint(double(3) + 1)", "tutorial/controlflow.html#defining-functions"),
    ("函数", "参数", "调用时提供的实参会覆盖默认值。只在省略该参数时使用默认值。",
     "def greet(name='小林'):\n    return '你好，' + name\n\nprint(greet(), greet('小周'))", "tutorial/controlflow.html#default-argument-values"),
    ("算法", "二分查找", "有序序列可以比较中间值，每轮排除约一半的搜索区间。比较次数随规模对数增长。",
     "from bisect import bisect_left\nitems = [1, 3, 7, 9]\nprint(bisect_left(items, 7))", "library/bisect.html"),
]
ERROR_NOTES = {
    "IndexError": ("列表", "序列下标越界。对比访问的下标与当时的长度，特别检查空序列以及最后一轮。"),
    "KeyError": ("字典", "读取了不存在的键。检查键名、大小写和缺失时的默认行为。"),
    "TypeError": ("类型", "操作与对象类型不匹配。先确认实参、操作数和函数返回值各自的类型。"),
    "ValueError": ("类型", "值的类型可接受，但具体内容不符合要求，例如无法解析成数字的文本。"),
    "SyntaxError": ("语法", "语句无法解析。先看错误行的括号、引号、冒号及上一行。"),
    "IndentationError": ("语法", "缩进与代码块结构不匹配。对照同层语句及上一个块的起始行。"),
    "ZeroDivisionError": ("条件判断", "除数为零。先确认分母的来源，在计算前按题意处理特殊值。"),
    "NameError": ("作用域", "当前作用域找不到这个名字。检查拼写、赋值顺序和条件分支。"),
    "AttributeError": ("类型", "对象缺少这个属性或方法。先检查调用前的对象类型，留意赋值后是否变成 None。"),
}


def _tokens(text):
    parts = re.findall(r"[a-z_][a-z_0-9]*|[\u4e00-\u9fff]+", text.lower())
    return {token for word in parts for token in (
        [word] if word.isascii() else [word[i:i+2] for i in range(len(word)-1)])}


def _documents():
    for item in LESSONS:
        yield ("lesson:" + item["id"], TOPICS[item["id"]], item["title"], item["summary"],
               item["example"], item["url"])
    for topic, name, summary, sample, url in NOTES:
        yield ("docs:" + name, topic, name, summary, sample, "https://docs.python.org/zh-cn/3/" + url)
    for name, (topic, summary) in ERROR_NOTES.items():
        yield ("error:" + name, topic, name, summary, "",
               "https://docs.python.org/zh-cn/3/library/exceptions.html#" + name)
    for q in BANK.values():
        yield ("quiz:" + q["id"], q["skill"], q["title"], q["prompt"], "", "")


DOCUMENTS = [
    dict(id=key, topic=topic, title=title, text=text, example=example, url=url,
         tokens=_tokens(title + " " + text))
    for key, topic, title, text, example, url in _documents()
]


def retrieve(query="", skills=None, subskill="", limit=3):
    wanted = set(skills or [])
    tokens = _tokens(query)
    ranked = []
    for doc in DOCUMENTS:
        score = len(tokens & doc["tokens"])
        if doc["topic"] in wanted:
            score += 6
        if doc["title"] == subskill:
            score += 12
        if doc["id"].startswith("error:"):
            if doc["title"].lower() not in query.lower():
                continue
            score += 40
        elif doc["id"].startswith("quiz:"):
            if not tokens & doc["tokens"]:
                continue
            score -= 3
        elif doc["id"].startswith("lesson:") and doc["topic"] in wanted:
            score += 2
        if score > 0:
            ranked.append(dict(score=score, **{k: v for k, v in doc.items() if k != "tokens"}))
    ranked.sort(key=lambda d: -d["score"])
    return ranked[:max(0, min(8, limit))]


def context_text(query, skills=None, subskill="", limit=3):
    return "\n".join(f"[{item['title']}] {item['text'][:450]} {item['url']}"
                     for item in retrieve(query, skills, subskill, limit))
