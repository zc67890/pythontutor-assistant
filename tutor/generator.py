"""Curated exercise generation with private tests and progressive hints.

Expected values stay in the application. Only invocation inputs and trusted
setup statements are sent to the isolated runner.
"""

from __future__ import annotations

import random
from typing import Iterable


LEVELS = {"初学": 1, "进阶": 2, "挑战": 3}
CATEGORIES = (
    "语法基础",
    "函数与面向对象",
    "数据结构与算法",
    "文件与网络",
    "项目实战",
)

# Kept server-side. Do not pass these dictionaries directly to Streamlit.
_BANK: tuple[dict, ...] = (
    {
        "id": "basic_is_even", "title": "判断偶数", "category": "语法基础", "level": 1,
        "skill": "条件判断", "skills": ["条件判断", "类型"],
        "prompt": "实现 is_even(number)，返回 number 是否为偶数。",
        "hints": ["从一个数除以 2 后的余数思考。", "布尔表达式也可以直接作为函数返回值。", "比较 number % 2 与 0。", "参考表达式是 number % 2 == 0。"],
        "tests": "assert is_even(4) is True\nassert is_even(0) is True\nassert is_even(-3) is False\nassert is_even(7) is False",
    },
    {
        "id": "basic_grade", "title": "成绩等级", "category": "语法基础", "level": 2,
        "skill": "条件判断", "skills": ["条件判断", "边界条件"],
        "prompt": "实现 grade(score)：90 及以上返回 A，80–89 返回 B，60–79 返回 C，低于 60 返回 D。",
        "hints": ["把分数范围从高到低排列。", "使用 if / elif / else 让每个分数只进入一个分支。", "先判断 >= 90，再依次判断 >= 80、>= 60。", "边界测试应包括 90、89、80、79、60 和 59。"],
        "tests": "assert grade(100) == 'A'\nassert grade(90) == 'A'\nassert grade(89) == 'B'\nassert grade(80) == 'B'\nassert grade(79) == 'C'\nassert grade(60) == 'C'\nassert grade(59) == 'D'\nassert grade(-1) == 'D'",
    },
    {
        "id": "basic_sum_digits", "title": "数字各位求和", "category": "语法基础", "level": 3,
        "skill": "循环", "skills": ["循环", "类型", "边界条件"],
        "prompt": "实现 sum_digits(number)，返回整数各位数字之和。负数按绝对值计算，0 返回 0。不要把数字转成字符串。",
        "hints": ["反复取余数可以得到最低位数字。", "用整除逐步缩短待处理的数字。", "先对 number 取绝对值，再循环累加 number % 10。", "循环中更新 number //= 10，直到 number 为 0。"],
        "tests": "assert sum_digits(0) == 0\nassert sum_digits(7) == 7\nassert sum_digits(508) == 13\nassert sum_digits(-907) == 16\nassert sum_digits(10000) == 1",
    },
    {
        "id": "func_clamp", "title": "限制数值范围", "category": "函数与面向对象", "level": 1,
        "skill": "函数", "skills": ["函数", "条件判断"],
        "prompt": "实现 clamp(value, low, high)，把 value 限制在闭区间 [low, high] 内。若 low > high，抛出 ValueError。",
        "hints": ["分别考虑低于下界、高于上界和范围内三种情况。", "用两个 if 判断，范围内时返回原值。", "先检查 low > high，再比较 value 与 low、high。", "可按顺序返回 low、high，最后返回 value。"],
        "tests": "assert clamp(5, 0, 10) == 5\nassert clamp(-2, 0, 10) == 0\nassert clamp(12, 0, 10) == 10\nassert clamp(3, 3, 3) == 3\nraises(ValueError, clamp(1, 5, 2))",
    },
    {
        "id": "oop_bank_account", "title": "银行账户类", "category": "函数与面向对象", "level": 2,
        "skill": "类", "skills": ["类", "异常处理", "边界条件"],
        "prompt": "实现 BankAccount 类。构造参数 balance 默认为 0。deposit(amount) 和 withdraw(amount) 成功时更新余额并返回新余额。金额必须大于 0，取款不能超过余额，否则抛出 ValueError。",
        "hints": ["把余额保存为实例属性。", "两个操作都要先验证金额。", "deposit 增加余额，withdraw 还要检查余额是否充足。", "测试成功更新、零金额、负数和超额取款。"],
        "tests": "a = BankAccount()\nassert a.balance == 0\nassert a.deposit(10) == 10\nassert a.withdraw(4) == 6\nraises(ValueError, a.deposit(0))\nraises(ValueError, a.deposit(-1))\nraises(ValueError, a.withdraw(7))\nassert a.balance == 6\nb = BankAccount(20)\nassert b.withdraw(20) == 0",
    },
    {
        "id": "func_flatten_once", "title": "展开一层列表", "category": "函数与面向对象", "level": 3,
        "skill": "函数", "skills": ["函数", "列表", "循环"],
        "prompt": "实现 flatten_once(items)，把由列表组成的列表展开一层并保持顺序。普通元素原样保留，不递归展开更深层列表。",
        "hints": ["遍历外层列表中的每个元素。", "遇到列表时把其中元素逐个加入结果。", "非列表元素作为一个整体加入结果。", "用 isinstance(item, list) 区分两种情况。"],
        "tests": "assert flatten_once([[1, 2], [3]]) == [1, 2, 3]\nassert flatten_once([]) == []\nassert flatten_once([1, [2, 3], 4]) == [1, 2, 3, 4]\nassert flatten_once([[1, [2]], 3]) == [1, [2], 3]",
    },
    {
        "id": "ds_two_sum", "title": "两数之和下标", "category": "数据结构与算法", "level": 1,
        "skill": "字典", "skills": ["字典", "列表", "算法"],
        "prompt": "实现 two_sum(numbers, target)。找到两个不同位置的数，使其和等于 target，并返回 (左下标, 右下标)。题目保证恰好有一个解。",
        "hints": ["遍历时考虑当前值还缺多少。", "可以把已经访问过的数及其下标存入字典。", "对当前值计算 target - value，并先查这个补数是否出现。", "命中时返回补数下标和当前下标。"],
        "tests": "assert two_sum([2, 7, 11, 15], 9) == (0, 1)\nassert two_sum([3, 2, 4], 6) == (1, 2)\nassert two_sum([-1, -2, -3, -4, -5], -8) == (2, 4)\nassert two_sum([4, 4], 8) == (0, 1)",
    },
    {
        "id": "ds_merge_intervals", "title": "合并重叠区间", "category": "数据结构与算法", "level": 2,
        "skill": "列表", "skills": ["列表", "排序", "算法"],
        "prompt": "实现 merge_intervals(intervals)，输入若干 [start, end] 闭区间，按起点排序并合并重叠区间。端点相接也算重叠。",
        "hints": ["先按每个区间的起点排序。", "维护结果列表，并将新区间与最后一个结果区间比较。", "新区间起点 <= 当前末尾终点时扩展末尾，否则追加新区间。", "注意空输入和只含一个区间的情况。"],
        "tests": "assert merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]\nassert merge_intervals([]) == []\nassert merge_intervals([[5, 7], [1, 2], [2, 5]]) == [[1, 7]]\nassert merge_intervals([[1, 2]]) == [[1, 2]]",
    },
    {
        "id": "algo_bfs_distance", "title": "无权图最短距离", "category": "数据结构与算法", "level": 3,
        "skill": "算法", "skills": ["字典", "队列", "算法", "边界条件"],
        "prompt": "实现 shortest_distance(graph, start, goal)。graph 是邻接表字典，返回无权图中 start 到 goal 的最少边数；不可达时返回 None。",
        "hints": ["每个节点第一次到达时记录距离。", "用队列按层访问节点。", "初始队列放入 start，距离为 0，逐个加入尚未访问的邻居。", "start == goal 时距离为 0；遍历结束仍未到达则返回 None。"],
        "tests": "g = {'a': ['b', 'c'], 'b': ['d'], 'c': ['d'], 'd': ['e'], 'x': []}\nassert shortest_distance(g, 'a', 'e') == 3\nassert shortest_distance(g, 'a', 'a') == 0\nassert shortest_distance(g, 'a', 'x') is None\nassert shortest_distance({'a': []}, 'missing', 'a') is None",
    },
    {
        "id": "file_nonempty_lines", "title": "读取非空文本行", "category": "文件与网络", "level": 1,
        "skill": "文件", "skills": ["文件", "字符串"],
        "prompt": "实现 read_nonempty_lines(path)，按 UTF-8 读取文本文件，去除每行首尾空白，并过滤空行，返回列表。",
        "hints": ["使用 with open(...) 管理文件。", "逐行读取并调用 strip()。", "只把 strip 后非空的行加入结果。", "使用 encoding='utf-8'，不要忘记过滤空字符串。"],
        "tests": "from pathlib import Path\nPath('sample.txt').write_text(' alpha  \\n\\n beta\\n   \\n', encoding='utf-8')\nassert read_nonempty_lines('sample.txt') == ['alpha', 'beta']\nPath('sample.txt').write_text('', encoding='utf-8')\nassert read_nonempty_lines('sample.txt') == []",
    },
    {
        "id": "network_parse_query", "title": "解析 URL 查询参数", "category": "文件与网络", "level": 2,
        "skill": "网络", "skills": ["网络", "字典", "字符串"],
        "prompt": "实现 parse_query(url)，解析 URL 查询参数并返回字典。重复键保留第一个值，百分号编码和加号空格应正确解码。",
        "hints": ["不要手工按 & 和 = 拆 URL。", "使用标准库 urllib.parse。", "先 urlsplit，再 parse_qs，最后把值列表变成单个字符串。", "parse_qs 默认会解码；每个键取 values[0]。"],
        "tests": "assert parse_query('https://example.test/search?q=python&page=2') == {'q': 'python', 'page': '2'}\nassert parse_query('/?name=Lin+Tao&name=Other') == {'name': 'Lin Tao'}\nassert parse_query('/path') == {}\nassert parse_query('https://x.test/?q=%E4%B8%AD%E6%96%87') == {'q': '中文'}",
    },
    {
        "id": "network_parse_response", "title": "解析 HTTP 响应文本", "category": "文件与网络", "level": 3,
        "skill": "网络", "skills": ["网络", "字符串", "字典", "异常处理"],
        "prompt": "实现 parse_http_response(raw)，解析简化 HTTP/1.x 响应文本，返回 {'status': 整数, 'headers': 小写键字典, 'body': 正文}。头部与正文以空行分隔。",
        "hints": ["先将头部和正文分开。", "第一行包含协议版本和状态码。", "逐行按第一个冒号切分头字段，并去除空白。", "状态码转 int，头部名称转小写，正文保留原样。"],
        "tests": "r = parse_http_response('HTTP/1.1 201 Created\\r\\nContent-Type: text/plain\\r\\nX-ID: 7\\r\\n\\r\\nhello')\nassert r == {'status': 201, 'headers': {'content-type': 'text/plain', 'x-id': '7'}, 'body': 'hello'}\nr = parse_http_response('HTTP/1.0 204 No Content\\n\\n')\nassert r == {'status': 204, 'headers': {}, 'body': ''}\nr = parse_http_response('HTTP/1.1 200 OK\\nX-Note: a:b\\n\\nbody\\n')\nassert r['headers']['x-note'] == 'a:b'\nassert r['body'] == 'body\\n'",
    },
    {
        "id": "project_parse_config", "title": "配置文本解析器", "category": "项目实战", "level": 1,
        "skill": "字符串", "skills": ["字符串", "字典", "项目"],
        "prompt": "实现 parse_config(text)：解析简单的 key=value 配置文本。忽略空行和以 # 开头的行，键和值都去掉首尾空白。",
        "hints": ["按行遍历文本。", "先 strip 每一行，再判断是否为空或注释。", "使用 partition('=') 只切分第一个等号。", "只有确实包含等号的行才加入结果字典。"],
        "tests": "assert parse_config('host = localhost\\nport=8080') == {'host': 'localhost', 'port': '8080'}\nassert parse_config('# comment\\n\\nkey=a=b\\n') == {'key': 'a=b'}\nassert parse_config('  # x\\nno separator\\n') == {}",
    },
    {
        "id": "project_expense_report", "title": "支出分类汇总", "category": "项目实战", "level": 2,
        "skill": "字典", "skills": ["字典", "循环", "项目"],
        "prompt": "实现 expense_report(records)，records 是含 category 和 amount 的字典列表。返回每个分类的金额合计字典；空列表返回空字典。",
        "hints": ["遍历记录并读取分类与金额。", "用字典保存每个分类当前的合计。", "每次把金额加到对应分类已有金额上，默认值为 0。", "金额可为整数或浮点数，不要假设分类只有固定几种。"],
        "tests": "assert expense_report([]) == {}\nassert expense_report([{'category':'food','amount':12}, {'category':'food','amount':3}, {'category':'bus','amount':5}]) == {'food': 15, 'bus': 5}\nassert expense_report([{'category':'x','amount':2.5}, {'category':'x','amount':1.5}]) == {'x': 4.0}",
    },
    {
        "id": "project_inventory", "title": "库存管理类", "category": "项目实战", "level": 3,
        "skill": "类", "skills": ["类", "字典", "异常处理", "项目"],
        "prompt": "实现 Inventory 类。构造时库存为空。add(name, quantity) 增加数量；remove(name, quantity) 扣减数量并返回剩余数量；数量必须为正且不能扣成负数，违规抛 ValueError。stock(name) 返回数量，不存在时返回 0。",
        "hints": ["用字典保存商品名到数量的映射。", "add 和 remove 都先验证 quantity > 0。", "remove 还要判断现有库存是否足够。", "操作成功后更新字典；stock 对缺失名称返回 0。"],
        "tests": "i = Inventory()\nassert i.stock('book') == 0\ni.add('book', 5)\nassert i.stock('book') == 5\nassert i.remove('book', 2) == 3\nraises(ValueError, i.add('x', 0))\nraises(ValueError, i.remove('book', -1))\nraises(ValueError, i.remove('book', 4))\nassert i.stock('book') == 3",
    },
)


def _public_exercise(item: dict) -> dict:
    """Return only data allowed in the learner interface."""
    return {key: value for key, value in item.items() if key != "tests"}


def generate_exercise(
    level: str,
    category: str = "全部主题",
    previously_seen: Iterable[str] = (),
    preferred_skills: Iterable[str] = (),
    *,
    seed: int | None = None,
) -> dict:
    """Choose a curated exercise matching the learner's selected level/topic."""
    if level not in LEVELS:
        raise ValueError(f"未知学习水平：{level}")
    if category != "全部主题" and category not in CATEGORIES:
        raise ValueError(f"未知练习主题：{category}")

    difficulty = LEVELS[level]
    candidates = [item for item in _BANK if item["level"] == difficulty]
    if category != "全部主题":
        candidates = [item for item in candidates if item["category"] == category]
    if not candidates:
        raise ValueError("该主题当前没有对应难度的练习。")

    seen = set(previously_seen)
    fresh = [item for item in candidates if item["id"] not in seen]
    pool = fresh or candidates
    focus = set(preferred_skills)
    if category == "全部主题" and focus:
        matching = [item for item in pool if focus.intersection(item["skills"])]
        if matching:
            pool = matching
    return _public_exercise(random.Random(seed).choice(pool))


def exercise_count() -> int:
    return len(_BANK)


def has_level_category(level: str, category: str) -> bool:
    """Whether the curated bank has at least one exercise for this selection."""
    if level not in LEVELS or category not in CATEGORIES:
        return False
    return any(item["level"] == LEVELS[level] and item["category"] == category for item in _BANK)
