"""A compact, original Python curriculum linked to the official documentation."""

from __future__ import annotations

LESSONS = [
    {"id": "basics", "title": "Python 入门与程序运行", "category": "语法基础", "level": 1, "minutes": 15,
     "summary": "理解解释器、代码块、注释、缩进和脚本运行方式。Python 用缩进表达代码块，建议统一使用四个空格。",
     "example": "# 第一段可运行的 Python\nname = '小林'\nprint(f'你好，{name}！')",
     "check": "查看屏幕输出，尝试把名字换成自己的名字。", "url": "https://docs.python.org/zh-cn/3/tutorial/appetite.html"},
    {"id": "values", "title": "变量与基本类型", "category": "语法基础", "level": 1, "minutes": 20,
     "summary": "变量名绑定到对象。常用类型包括 int、float、str、bool 和 NoneType。用 type() 检查类型，使用显式转换处理输入。",
     "example": "age_text = '18'\nage = int(age_text)\nprint(age + 1)",
     "check": "input() 返回字符串。先转换为 int 再进行数值计算。", "url": "https://docs.python.org/zh-cn/3/tutorial/introduction.html#numbers"},
    {"id": "operators", "title": "运算符与表达式", "category": "语法基础", "level": 1, "minutes": 15,
     "summary": "掌握算术、比较、逻辑、成员和赋值运算符。// 是向下取整除法，% 取余，and 与 or 短路求值。",
     "example": "number = 17\nprint(number // 5, number % 5)\nprint(1 <= number < 20)",
     "check": "预测 17 // 5 和 17 % 5 的值，再运行验证。", "url": "https://docs.python.org/zh-cn/3/library/stdtypes.html"},
    {"id": "conditionals", "title": "条件判断", "category": "语法基础", "level": 1, "minutes": 20,
     "summary": "使用 if、elif、else 选择执行路径。把互斥范围按清晰的顺序排列，特别测试相邻边界。",
     "example": "score = 82\nif score >= 90:\n    grade = 'A'\nelif score >= 60:\n    grade = '及格'\nelse:\n    grade = '继续练习'",
     "check": "用 59、60、89、90 四个分数逐一检查边界。", "url": "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#if-statements"},
    {"id": "loops", "title": "for 与 while 循环", "category": "语法基础", "level": 1, "minutes": 25,
     "summary": "for 遍历可迭代对象。while 根据条件重复执行。range 的结束值不包含在结果内。为 while 设计明确的更新和终止条件。",
     "example": "total = 0\nfor value in range(1, 4):\n    total += value\nprint(total)  # 6",
     "check": "range(1, 4) 依次产生哪些数？空序列的循环执行几次？", "url": "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#for-statements"},
    {"id": "strings", "title": "字符串与格式化", "category": "字符串", "level": 1, "minutes": 20,
     "summary": "字符串不可变，支持切片、遍历、查找和 split/join 等操作。格式化优先使用 f-string。",
     "example": "name = 'Ada Lovelace'\nprint(name[0:3])\nprint(f'你好，{name}')\nprint(' a,b '.strip().split(','))",
     "check": "索引从 0 开始，切片的结束位置不包含在结果里。", "url": "https://docs.python.org/zh-cn/3/tutorial/introduction.html#strings"},
    {"id": "lists", "title": "列表与列表推导式", "category": "数据结构与算法", "level": 1, "minutes": 25,
     "summary": "列表有序且可变。使用 append 添加元素、切片获取子序列。修改列表时避免忽略索引变化。",
     "example": "numbers = [1, 2, 3, 4]\nevens = [n for n in numbers if n % 2 == 0]\nprint(evens)",
     "check": "空列表的长度是多少？访问下标前如何确认列表非空？", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#more-on-lists"},
    {"id": "tuples", "title": "元组与序列解包", "category": "数据结构与算法", "level": 1, "minutes": 15,
     "summary": "元组是有序、不可变的序列，适合表示固定结构。支持解包，并可用于满足条件的字典键。",
     "example": "point = (3, 5)\nx, y = point\nprint(x + y)",
     "check": "只有一个元素的元组需要在元素后加逗号。", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#tuples-and-sequences"},
    {"id": "dicts", "title": "字典与键值查找", "category": "数据结构与算法", "level": 1, "minutes": 25,
     "summary": "字典存储键到值的映射。用 get 提供默认值，用 setdefault 或计数逻辑处理缺失键。遍历 items 可同时取键和值。",
     "example": "counts = {}\nfor word in 'cat dog cat'.split():\n    counts[word] = counts.get(word, 0) + 1\nprint(counts)",
     "check": "直接读取不存在的键会发生什么？get 如何提供默认值？", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#dictionaries"},
    {"id": "sets", "title": "集合与去重", "category": "数据结构与算法", "level": 1, "minutes": 15,
     "summary": "集合保存不重复元素，适合成员判断、去重以及并集、交集和差集运算。集合不保证位置索引。",
     "example": "tags = {'python', 'study', 'python'}\nprint(len(tags))\nprint({'python', 'study'} & {'study', 'code'})",
     "check": "集合如何去除列表中的重复值？", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#sets"},
    {"id": "functions", "title": "函数、参数与返回值", "category": "函数与面向对象", "level": 1, "minutes": 30,
     "summary": "用 def 定义可复用逻辑。区分参数与实参，显式 return 结果，并让函数承担清晰的单一职责。",
     "example": "def greet(name: str) -> str:\n    return f'你好，{name}！'\n\nmessage = greet('小周')",
     "check": "print 展示结果而 return 把结果交回调用者，两者用途不同。", "url": "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#defining-functions"},
    {"id": "scope", "title": "作用域与可变默认参数", "category": "函数与面向对象", "level": 2, "minutes": 25,
     "summary": "函数局部变量与全局变量有不同作用域。避免用可变对象作为默认参数，改用 None 在函数内部初始化。",
     "example": "def collect(value, items=None):\n    if items is None:\n        items = []\n    items.append(value)\n    return items",
     "check": "连续调用时检查两次返回的列表是否意外共享。", "url": "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#default-argument-values"},
    {"id": "recursion", "title": "递归与基本终止条件", "category": "函数与面向对象", "level": 2, "minutes": 25,
     "summary": "递归函数调用自身。每个递归解法都需要明确的基本情况，并确保问题规模逐步缩小。深递归可考虑迭代。",
     "example": "def factorial(n):\n    if n < 0:\n        raise ValueError('n must be non-negative')\n    if n < 2:\n        return 1\n    return n * factorial(n - 1)",
     "check": "用 n=0、n=1 和负数分别检查基本情况。", "url": "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#defining-functions"},
    {"id": "exceptions", "title": "异常处理与错误信息", "category": "异常处理", "level": 1, "minutes": 20,
     "summary": "为可预期的错误选择具体异常类型。用 try/except 处理调用边界问题，避免无差别捕获掩盖编程错误。",
     "example": "def safe_int(text):\n    try:\n        return int(text)\n    except ValueError:\n        return None",
     "check": "分别输入合法数字和文字，观察异常分支的行为。", "url": "https://docs.python.org/zh-cn/3/tutorial/errors.html#errors-and-exceptions"},
    {"id": "files", "title": "文件读取与编码", "category": "文件与网络", "level": 1, "minutes": 20,
     "summary": "使用 with 管理文件生命周期。文本文件明确指定编码，逐行处理大文件可减少内存使用。",
     "example": "from pathlib import Path\npath = Path('notes.txt')\nif path.exists():\n    text = path.read_text(encoding='utf-8')\n    print(text)",
     "check": "练习先检查文件存在情况，并正确处理空文件。", "url": "https://docs.python.org/zh-cn/3/tutorial/inputoutput.html#reading-and-writing-files"},
    {"id": "modules", "title": "模块、导入与项目结构", "category": "项目实战", "level": 2, "minutes": 20,
     "summary": "模块用于组织代码。使用有语义的导入和稳定入口，避免循环导入。可执行入口通常放在 if __name__ == '__main__' 中。",
     "example": "def main():\n    print('程序入口')\n\nif __name__ == '__main__':\n    main()",
     "check": "分别直接运行模块并从另一模块导入它，观察入口条件。", "url": "https://docs.python.org/zh-cn/3/tutorial/modules.html"},
    {"id": "classes", "title": "类、对象与实例属性", "category": "函数与面向对象", "level": 2, "minutes": 30,
     "summary": "类描述对象的状态与行为。实例属性通常在 __init__ 中初始化，实例方法通过 self 访问自身状态。",
     "example": "class Counter:\n    def __init__(self):\n        self.value = 0\n\n    def increment(self):\n        self.value += 1\n        return self.value",
     "check": "创建两个实例并确认各自的 value 相互独立。", "url": "https://docs.python.org/zh-cn/3/tutorial/classes.html"},
    {"id": "comprehensions", "title": "推导式与清晰的数据转换", "category": "数据结构与算法", "level": 2, "minutes": 20,
     "summary": "推导式可简洁表达筛选和映射。复杂业务逻辑应使用普通循环或独立函数保持可读性。",
     "example": "raw = [' Ada ', '', ' Lin ']\nnames = [value.strip() for value in raw if value.strip()]",
     "check": "比较列表推导式和普通 for 循环，确认保留的值和顺序一致。", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#list-comprehensions"},
    {"id": "sorting", "title": "排序与 key 函数", "category": "数据结构与算法", "level": 2, "minutes": 20,
     "summary": "sorted 返回新列表，list.sort 原地修改。使用 key 表达排序规则，并明确稳定排序对相同键值的影响。",
     "example": "students = [('林', 88), ('周', 95), ('陈', 88)]\nprint(sorted(students, key=lambda row: (-row[1], row[0])))",
     "check": "先按成绩降序，再按姓名升序，检查同分学生的顺序。", "url": "https://docs.python.org/zh-cn/3/howto/sorting.html"},
    {"id": "complexity", "title": "算法效率与复杂度直觉", "category": "数据结构与算法", "level": 2, "minutes": 25,
     "summary": "分析输入规模增大时工作量的变化。嵌套遍历常见 O(n²)，排序通常 O(n log n)，哈希查找平均约为 O(1)。",
     "example": "values = [2, 3, 2]\nseen = set()\nfor item in values:\n    if item in seen:\n        print('重复')\n    seen.add(item)",
     "check": "比较列表成员查询与集合成员查询在循环中的增长趋势。", "url": "https://docs.python.org/zh-cn/3/tutorial/datastructures.html"},
    {"id": "queues", "title": "队列与广度优先搜索", "category": "数据结构与算法", "level": 3, "minutes": 30,
     "summary": "collections.deque 支持高效的队首弹出。广度优先搜索逐层遍历图，并可求无权图最短路径。",
     "example": "from collections import deque\nqueue = deque([('start', 0)])\nwhile queue:\n    node, distance = queue.popleft()\n    print(node, distance)",
     "check": "确保节点入队前被标记访问，避免环导致重复遍历。", "url": "https://docs.python.org/zh-cn/3/library/collections.html#collections.deque"},
    {"id": "testing", "title": "断言、单元测试与边界用例", "category": "项目实战", "level": 2, "minutes": 25,
     "summary": "用测试把需求转成可重复验证的预期。除典型输入外，也检查空值、最小值、重复值、边界值和错误输入。",
     "example": "def double(value):\n    return value * 2\n\nassert double(0) == 0\nassert double(-3) == -6",
     "check": "先写一个能复现错误的最小测试，再修复并重新运行全部测试。", "url": "https://docs.python.org/zh-cn/3/library/unittest.html"},
    {"id": "iterators", "title": "可迭代对象与生成器", "category": "函数与面向对象", "level": 3, "minutes": 25,
     "summary": "迭代器按需产生数据。生成器用 yield 暂停和恢复执行，适合延迟处理较大数据流。",
     "example": "def countdown(start):\n    while start > 0:\n        yield start\n        start -= 1",
     "check": "next() 每调用一次，生成器只继续执行到下一个 yield。", "url": "https://docs.python.org/zh-cn/3/library/stdtypes.html#iterator-types"},
    {"id": "type_hints", "title": "类型标注与数据契约", "category": "项目实战", "level": 2, "minutes": 20,
     "summary": "类型标注帮助阅读者理解接口和数据结构。Python 默认不会据此自动做运行时验证，仍需在外部输入处检查。",
     "example": "def average(values: list[float]) -> float:\n    if not values:\n        raise ValueError('values cannot be empty')\n    return sum(values) / len(values)",
     "check": "为可能为空的输入定义明确行为，并测试它。", "url": "https://docs.python.org/zh-cn/3/library/typing.html"},
    {"id": "security", "title": "安全处理输入与代码执行", "category": "项目实战", "level": 3, "minutes": 25,
     "summary": "把外部输入视为不可信数据。避免对不可信内容使用 eval 或 exec。运行用户代码时需要网络、资源和文件系统隔离。",
     "example": "# 用明确的允许值检查输入\nchoice = input('选择 A 或 B：').strip().upper()\nif choice not in {'A', 'B'}:\n    raise ValueError('无效选项')",
     "check": "不要把 Python 进程级异常处理当成执行不可信代码的安全沙箱。", "url": "https://docs.python.org/zh-cn/3/library/functions.html#eval"},
]

LESSON_BY_ID = {item["id"]: item for item in LESSONS}


def _lesson(key, title, group, level, summary, example, check, doc):
    item = dict(id=key, title=title, category=group, level=level, minutes=20,
                summary=summary, example=example, check=check, url="https://docs.python.org/zh-cn/3/" + doc)
    LESSONS.append(item)
    LESSON_BY_ID[key] = item


_lesson("io", "标准输入与输出", "语法基础", 1,
        "input 读一行文本并去掉末尾换行。用 split 切分多个字段，print 的 sep 和 end 控制分隔符和结尾。",
        "a, b = map(int, input().split())\nprint(a + b)", "在标准输入中填入 2 3，结果是多少？", "library/functions.html#input")
_lesson("packages", "虚拟环境和第三方库", "项目实战", 2,
        "在项目目录用 python -m venv .venv 创建独立环境。在该环境中用 python -m pip install pandas 安装第三方库，依赖写入 requirements.txt。隔离练习环境仅含标准库。",
        "import pandas as pd\nscores = pd.Series([70, 90])\nprint(scores.mean())", "在已安装 pandas 的环境中，预测两个分数的平均值。", "tutorial/venv.html")
_lesson("urls", "解析链接的查询参数", "文件与网络", 2,
        "urlsplit 将地址拆成多个部分，parse_qs 把查询字符串解码为键到值列表的字典。解析文本无需网络。",
        "from urllib.parse import parse_qs\nprint(parse_qs('q=red+tea&q=water'))", "同一个键出现两次会保留几个值？", "library/urllib.parse.html")
_lesson("project", "小项目 · 汇总一周开销", "项目实战", 3,
        "先约定数据格式，再将输入清洗、分类汇总和展示拆成独立函数。金额用整数分记录，可避免浮点舍入影响。",
        "def report(rows):\n    totals = {}\n    for tag, cents in rows:\n        totals[tag] = totals.get(tag, 0) + cents\n    return totals\n\nprint(report([('交通', 200), ('交通', 350)]))",
        "补充空记录和退款用例，验证分类金额是否正确。", "tutorial/modules.html")

TOPICS = dict(zip((x["id"] for x in LESSONS), (
    "语法", "类型", "运算符", "条件判断", "循环", "字符串", "列表", "元组", "字典", "集合",
    "函数", "作用域", "递归", "异常处理", "文件", "模块", "类", "推导式", "排序", "算法", "队列",
    "测试", "生成器", "类型标注", "输入校验", "输入输出", "第三方库", "网络", "项目",
), strict=True))
BY_SKILL = {TOPICS[x["id"]]: x for x in LESSONS}
BY_SKILL["边界条件"] = BY_SKILL["测试"]
BY_SKILL["异常"] = BY_SKILL["异常处理"]

def lesson_for(skill: str) -> dict | None:
    return BY_SKILL.get(skill)
