"""Original concept checks. Each row is an independently scored exercise."""
from __future__ import annotations

import random
from .knowledge import BY_SKILL
from .output_questions import output_questions
from .hints import build_hints
from .extra_bank import checkpoints, coding_tasks
from .generator import _BANK
from .catalog import EXERCISES

# topic | level | format | question | answer(s) | distractors | rationale
CARDS = r"""
语法|1|单选|哪一个符号可以开始单行注释？|#|//;--|字符串以外的井号会让解释器忽略本行余下的文字。
语法|1|改错|修正语句末尾的标点，填入正确的一个符号。\nif ready;|:||if 的条件后用冒号引入缩进块。
语法|1|判断|同一层代码块的语句需要对齐缩进。|正确||缩进表示语句所属的代码块，推荐每层用四个空格。
类型|1|阅读|以下输出的类型名是什么？\nprint(type(3 / 2).__name__)|float||两个整数用 / 相除得到浮点数，即使可以整除也一样。
类型|1|多选|哪些表达式的值属于 int 类型？|int('7');7 // 2|7.0;'7'|int 转换整数字符串，两个整数做整除仍得到整数。
类型|1|填空|把字符串转为整数，填写内置类型名。\nage = ___('18')|int||int 会按十进制解析这里的数字文本，之后即可参与整数运算。
运算符|1|阅读|写出打印结果。\nprint(2 + 3 ** 2)|11||指数运算先于加法，3 的平方是 9。
运算符|2|单选|表达式 -7 // 3 的结果是什么？|-3|-2;2|整除向负无穷取整，-2.333 所在区间的下界是 -3。
运算符|1|填空|填一个运算符，获取除以 10 的余数。\nlast = n ___ 10|%||对于非负整数，除以 10 的余数就是个位。
条件判断|1|判断|一个 if / elif / else 结构可以同时执行两个分支。|错误||从上到下检查，命中第一个成立的条件后跳过其余分支。
条件判断|1|改错|满 18 岁即可报名，原条件 age > 18 遗漏了边界。填正确的比较运算符。|>=||用 >= 把恰好 18 岁包含在内，可分别检查 17、18 和 19。
条件判断|2|阅读|写出打印结果。\nx = []\nprint(1 if x else 2)|2||空列表在条件判断中为假，因此选用 else 后的值。
循环|1|阅读|写出打印结果。\nprint(sum(range(1, 5)))|10||range 不含右端点，因此相加的是 1、2、3 和 4。
循环|1|填空|只跳过当前这一轮，继续下一轮循环，用哪个关键字？|continue||continue 从下一轮继续，break 会退出整层循环。
循环|2|单选|for 后的 else 在哪种情况下被跳过？|执行了 break|遍历空列表;运行过 continue 后正常结束|循环正常耗尽时会执行 else，break 提前退出时跳过它。
字符串|1|阅读|写出输出，不含引号。\nprint('Python'[1:4])|yth||切片取索引 1、2、3，索引 4 不包含在内。
字符串|1|填空|填入方法名，去掉首尾空白。\nclean = text.___()|strip||strip 返回去掉首尾空白的新字符串，不改变中间的空格。
字符串|2|单选|哪段代码将 ['a', 'b'] 拼成 a-b？|'-'.join(['a', 'b'])|['a', 'b'].join('-');'a' + 'b'|join 是分隔符字符串的方法，输入为待连接的字符串序列。
列表|1|改错|把整个 [2, 3] 作为单个元素加入列表，原写法 a.extend([2, 3]) 应改用哪个方法名？|append||extend 会逐个加入元素，append 只加入一个对象。
列表|2|阅读|写出输出。\na = [1]\nb = a\nb.append(2)\nprint(len(a))|2||两个名字指向同一个列表，原地追加后两者都能看到变化。
列表|1|多选|哪些调用会直接修改已有列表 a？|a.reverse();a.sort()|sorted(a);a.copy()|reverse 和 sort 原地执行，另外两个表达式创建新列表。
元组|1|单选|哪一个是只有一个整数的元组？|(3,)|(3);[3]|逗号是关键，单独的圆括号仅表示分组。
元组|2|阅读|写出输出。\na, *b, c = (1, 2, 3, 4)\nprint(sum(b))|5||首尾分别绑定 1 和 4，中间两项收集为列表 [2, 3]。
元组|2|判断|元组内部的列表可以用 append 追加元素。|正确||元组固定的是对元素的引用，列表对象本身仍然可变。
字典|1|填空|缺失键时返回 0，填写方法名。\nn = counts.___('tea', 0)|get||get 找不到键时返回第二个参数，不会自动把键插入字典。
字典|1|阅读|写出输出。\nd = {'x': 2}\nd['x'] = 8\nprint(len(d))|1||相同键的新值覆盖旧值，键数没有增加。
字典|2|多选|哪些对象可以作为 Python 字典的键？|'id';(1, 2)|[1, 2];{}|键需要可哈希。字符串和这里的整数元组满足要求，列表和字典不满足。
集合|1|阅读|写出输出。\nprint(len(set('banana')))|3||重复的字符被合并，只剩 b、a、n 三种。
集合|2|填空|求两个集合的交集，填写一个运算符。\ncommon = a ___ b|&||交集只保留同时出现在两个集合中的元素。
集合|1|判断|空的 {} 表示一个空集合。|错误||空花括号创建字典，空集合要写 set()。
函数|1|填空|把计算结果交给调用者，填写关键字。\ndef twice(x):\n    ___ x * 2|return||return 结束本次函数调用并交回结果。
函数|1|阅读|最后一行输出什么？\ndef show():\n    print(3)\nprint(show())|None||先输出 3，函数没有显式返回值，外层 print 随后输出 None。
函数|2|单选|def f(x, *, y) 定义后哪种调用合法？|f(1, y=2)|f(1, 2);f(1)|星号后的 y 必须以关键字形式传入，且没有默认值。
作用域|2|阅读|写出输出。\nx = 4\ndef update():\n    x = 8\nupdate()\nprint(x)|4||函数内部赋值创建了局部变量，没有改写外部的 x。
作用域|2|改错|函数默认值 items=[] 造成多次调用共享列表。改用哪个单例作默认值，再在函数内判空初始化？|None||默认值只在定义时计算一次。每次传入 None 时在函数内创建新列表。
作用域|3|填空|嵌套函数需要重新绑定外层函数中已有的变量，使用哪个声明关键字？|nonlocal||nonlocal 指向最近的有效外层函数绑定，全局变量对应 global。
递归|2|判断|只要写了终止条件，递归就一定会结束。|错误||递归参数还要逐步靠近终止条件，调用深度也受到限制。
递归|2|阅读|写出结果。\ndef f(n):\n    return 1 if n == 0 else n * f(n-1)\nprint(f(4))|24||展开后是 4 × 3 × 2 × 1 × 1，最后一个 1 来自基本情况。
递归|3|改错|n 是正整数，目标是逐步减到 0。递归调用 f(n + 1) 中的加号应改为什么运算符？|-||每次减一才能使非负整数参数逐渐靠近基本情况。
异常处理|1|单选|int('abc') 抛出哪种异常？|ValueError|KeyError;TypeError|字符串是允许的输入类型，但内容无法表示十进制整数。
异常处理|2|填空|在 try 语句中，无论常规返回还是发生异常都要尝试清理资源，使用哪个子句？|finally||finally 用于收尾操作，例如关闭连接。文件通常也可以用 with 管理。
异常处理|2|阅读|写出输出。\ntry:\n    x = 1 / 0\nexcept ZeroDivisionError:\n    x = 7\nprint(x)|7||除零引发异常，匹配的分支将 x 赋为 7。
文件|1|单选|向已有文件末尾追加文本应使用哪个模式？|a|w;r|a 追加内容，w 会先截断文件，r 只读。
文件|2|填空|填写关键字，让文件在代码块结束时自动关闭。\n___ open(path, encoding='utf-8') as f:|with||文件对象是上下文管理器，退出 with 块时自动关闭。
文件|2|判断|使用 for line in f 可以逐行处理文件，通常无需把整个文件读入内存。|正确||文件对象支持迭代，每次取得下一行，适合处理大文本。
模块|1|填空|填写关键字，仅从 math 导入 sqrt。\nfrom math ___ sqrt|import||from 指定模块位置，import 选择要绑定的名字。
模块|2|阅读|写出输出。\nimport math as m\nprint(m.isqrt(26))|5||isqrt 返回平方不超过 26 的最大非负整数。
模块|2|单选|直接运行 Python 脚本时，该脚本的 __name__ 通常是什么字符串？|__main__|main;__init__|把运行入口放在这个名字的判断下可以避免导入模块时触发入口。
类|2|填空|新实例创建后，用于初始化它的特殊方法叫什么？|__init__||初始化方法通常把参数保存到 self 的属性上。
类|2|阅读|写出输出。\nclass Box:\n    size = 2\na = Box()\na.size = 9\nprint(Box.size)|2||给实例赋值创建了同名实例属性，类属性仍然是 2。
类|3|判断|把可变列表定义为类属性，所有未覆盖它的实例都可能共享该列表。|正确||独立状态应在初始化时为每个实例创建自己的列表。
推导式|2|阅读|写出结果。\nprint(sum([x*x for x in range(5) if x % 2]))|10||只保留 1 和 3，对应平方 1 和 9。
推导式|2|单选|哪个表达式创建集合？|{x for x in range(3)}|[x for x in range(3)];(x for x in range(3))|花括号中只写元素表达式会生成集合，方括号产生列表，圆括号产生生成器。
推导式|3|阅读|写出输出。\nprint(len([(i, j) for i in range(4) for j in range(i)]))|6||对每个 i 都有 i 个可用的 j，总数为 0 + 1 + 2 + 3。
排序|1|判断|对列表 a 调用 sorted(a) 会自动改变 a 的顺序。|错误||sorted 创建新列表，list.sort 才会就地改变原列表。
排序|2|改错|numbers = numbers.sort() 导致变量变成 None。若改成 numbers = ___(numbers)，空白填什么？|sorted||用 sorted 取得一个新的有序列表，再绑定给原变量名。
排序|3|阅读|写出输出，不加引号。\nprint(sorted(['ox', 'cat', 'go'], key=len)[1])|go||长度为 2 的 ox 和 go 保持输入顺序，第二个就是 go。
算法|2|单选|对有序数组反复将查找区间减半，通常需要多少次比较？|O(log n)|O(n);O(n²)|每轮区间长度约减半，直到只剩一个或没有元素。
算法|3|阅读|写出计数器最后的数值。\nc = 0\nfor i in range(5):\n    for j in range(i):\n        c += 1\nprint(c)|10||各轮次数为 0、1、2、3、4。推广到 n 时总次数为 n(n-1)/2。
算法|2|判断|依次检查无序列表中的每个值，最坏情况下需要查看全部元素。|正确||目标缺失或最后才出现时，线性查找需要遍历整个列表。
队列|2|填空|用 deque 右侧入队后，哪个方法可以从左端取出元素？|popleft||从另一端移除最早进入的值，形成先进先出顺序。
队列|3|阅读|写出输出。\nfrom collections import deque\nq = deque([1, 2])\nq.appendleft(8)\nprint(q.pop())|2||左侧插入后顺序是 8、1、2，pop 从右端取出 2。
队列|3|单选|无权图的广度优先搜索中，何时标记节点已发现最能避免重复入队？|首次入队时|每次出队后;遍历完所有节点后|首次发现即记录，可以防止其他路径在它出队前重复加入。
测试|1|填空|填写用于验证条件的 Python 关键字。\n___ len([]) == 0|assert||普通解释器模式下，断言不成立会抛出 AssertionError。
测试|2|多选|分数按 60 分及以上为及格，最贴近分界的两个整数测试值是什么？|59;60|0;100|59 是最大的未及格整数，60 是最小的及格整数。
测试|3|判断|仅通过一个正常输入的测试就能证明任意实现都满足所有边界条件。|错误||一个样例只能证明该次观察，应补充边界、异常与重复输入。
生成器|2|填空|在函数内暂停执行并产出一个值，使用哪个关键字？|yield||函数执行到 yield 会保存现场，下次迭代时从这里继续。
生成器|3|阅读|写出输出。\ng = (n * 2 for n in range(3))\nnext(g)\nprint(sum(g))|6||先消费 0，剩余两项为 2、4，求和得到 6。
生成器|3|单选|不传默认值时，对已耗尽的迭代器调用 next 会发生什么？|抛出 StopIteration|自动从头开始;返回 None|迭代协议用 StopIteration 表示结束，for 会处理这个信号。
类型标注|2|判断|Python 默认会因为类型标注是 int 就自动把字符串实参转成整数。|错误||标注提供接口信息，实际转换要显式执行。
类型标注|2|单选|哪种标注表示元素都是字符串的列表？|list[str]|str[list];tuple[str]|外层类型是 list，方括号说明元素类型。
类型标注|3|填空|返回整数或空值时，补全返回标注中的空值类型。\ndef lookup() -> int \u007c ___:|None||联合类型中可以用 None 表示结果缺失。
输入校验|1|阅读|写出输出。\nprint(' b '.strip().upper() in {'A', 'B'})|True||先删去首尾空白，再转为大写 B，因此属于允许的集合。
输入校验|2|多选|接受 1 到 10 的整数时应该检查什么？|能否转成整数;转换后是否在范围内|字体大小;窗口尺寸|先验证格式，再验证业务范围，两者都成立才能使用。
输入校验|3|判断|捕获 Python 异常就能安全隔离任意来源的代码。|错误||捕获异常不能限制文件、网络和资源访问，需要独立的隔离环境。
输入输出|1|单选|input() 正常返回的类型是什么？|str|int;float|即便输入数字字符也会先得到字符串，计算前需要转换。
输入输出|1|阅读|写出输出，不加引号。\nprint('a', 'b', sep='-')|a-b||sep 放在相邻输出项之间，不会额外放到两端。
输入输出|2|填空|补全将一行空格分隔数字逐个转换成整数的内置函数。\na, b = ___(int, input().split())|map||先切为两段文本，map 把 int 应用到每一段，随后解包。
第三方库|1|单选|创建隔离的项目虚拟环境通常用哪条命令？|python -m venv .venv|python -m pip list;python -V|venv 创建环境，pip list 查看包，-V 查看版本。
第三方库|2|填空|补全在当前解释器中安装 pandas 的模块名。\npython -m ___ install pandas|pip||使用 python -m pip 可以使安装目标与当前解释器相匹配。
第三方库|2|判断|把依赖写入 requirements.txt 后，其他电脑无需安装就能直接导入这些库。|错误||清单只是声明依赖，仍要在目标环境执行安装命令。
网络|1|单选|URL 中常用哪个字符引出查询字符串？|?|#;/|问号之后是查询部分，井号之后是片段。
网络|2|填空|标准库 urllib.parse 中将查询文本转成键到值列表字典的函数名是什么？|parse_qs||parse_qs 支持重复的键，同一个键的值会放在列表里。
网络|3|阅读|写出输出。\nfrom urllib.parse import parse_qs\nprint(len(parse_qs('q=1&q=2')['q']))|2||q 出现两次，两个值都会保留在一个列表中。
项目|1|单选|实现消费分类汇总，哪种结构适合从类别名直接找到累计金额？|字典|单个整数;布尔值|类别作为键，累计金额作为值，可以按类别更新。
项目|2|阅读|写出输出。\ntotals = {}\nfor key, n in [('茶', 3), ('茶', -1)]:\n    totals[key] = totals.get(key, 0) + n\nprint(totals['茶'])|2||从 0 累加 3，再扣除退款 1，结果为 2。
项目|3|多选|库存扣减操作应在修改库存前检查哪些条件？|扣减量为正;余量足够|名称必须为英文;库存必须是偶数|先检查两个业务条件，失败时保持原有库存不变。
"""


def cards():
    formats = {"阅读": "代码阅读", "改错": "程序改错"}
    for i, line in enumerate(CARDS.strip().splitlines()):
        skill, level, kind, question, solution, wrong, why = line.split("|")
        prompt, _, sample = question.replace(r"\u007c", "|").replace(r"\n", "\n").partition("\n")
        choices = []
        if kind == "判断":
            choices = ["正确", "错误"]
        elif wrong:
            choices = (solution + ";" + wrong).split(";")
            random.Random(i).shuffle(choices)
        lesson = BY_SKILL[skill]
        kind = formats.get(kind, kind) + "题"
        card = dict(id=f"card_{i:03}", title=f"{skill} · {prompt[:19].rstrip('，。？')}",
                   skill=skill, skills=[skill], level=int(level), category=lesson["category"],
                   kind=kind, prompt=prompt, sample=sample, choices=choices, solution=solution,
                   explanation=why)
        card["hints"] = build_hints(card)
        yield card


def matches(item, value):
    if item["kind"] == "多选题":
        return set(value) == set(item["solution"].split(";"))
    return str(value).strip() == item["solution"]




# One public example, a reference implementation, and an explanation for each coding task.
REFERENCES = {
    "basic_is_even": ("is_even(8) is True", """def is_even(number):
    return number % 2 == 0""", "除以 2 的余数为 0 才是偶数。比较表达式直接返回布尔值。"),
    "basic_grade": ("grade(85) == 'B'", """def grade(score):
    if score >= 90:
        return 'A'
    if score >= 80:
        return 'B'
    if score >= 60:
        return 'C'
    return 'D'""", "从高到低比较，命中后立即返回，所以后一档天然排除了前一档。"),
    "basic_sum_digits": ("sum_digits(123) == 6", """def sum_digits(number):
    number = abs(number)
    total = 0
    while number:
        total += number % 10
        number //= 10
    return total""", "取绝对值消除负号。每次提取末位并整除 10，最终数字缩小到零。"),
    "func_clamp": ("clamp(9, 1, 4) == 4", """def clamp(value, low, high):
    if low > high:
        raise ValueError()
    return max(low, min(value, high))""", "先验证区间，再依次应用上限和下限。"),
    "oop_bank_account": ("BankAccount(12).withdraw(3) == 9", """class BankAccount:
    def __init__(self, balance=0):
        self.balance = balance
    def deposit(self, amount):
        if amount <= 0:
            raise ValueError()
        self.balance += amount
        return self.balance
    def withdraw(self, amount):
        if not 0 < amount <= self.balance:
            raise ValueError()
        self.balance -= amount
        return self.balance""", "每个实例独立记录余额。先校验再修改，异常交易不会破坏原余额。"),
    "func_flatten_once": ("flatten_once([[1], 2]) == [1, 2]", """def flatten_once(items):
    result = []
    for item in items:
        if isinstance(item, list):
            result.extend(item)
        else:
            result.append(item)
    return result""", "extend 展开一层，append 原样保留普通元素。无需递归。"),
    "ds_two_sum": ("two_sum([5, 8, 1], 6) == (0, 2)", """def two_sum(numbers, target):
    seen = {}
    for i, value in enumerate(numbers):
        if target - value in seen:
            return seen[target - value], i
        seen[value] = i""", "先查补数再记录当前下标，保证下标不同，且只需一次遍历。"),
    "ds_merge_intervals": ("merge_intervals([[3, 5], [1, 3]]) == [[1, 5]]", """def merge_intervals(intervals):
    result = []
    for start, end in sorted(intervals):
        if result and start <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result""", "排序后只需要比较最后一个区间，更新右端点时取最大值避免缩短区间。"),
    "algo_bfs_distance": ("shortest_distance({1: [2]}, 1, 2) == 1", """def shortest_distance(graph, start, goal):
    from collections import deque
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        node, distance = queue.popleft()
        if node == goal:
            return distance
        for neighbor in graph.get(node, []):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, distance + 1))
    return None""", "队列按距离递增的顺序出队，首次到达目标时的距离最小。入队时去重。"),
    "file_nonempty_lines": ("from pathlib import Path\nPath('demo.txt').write_text(' a \\n\\n', encoding='utf-8')\nassert read_nonempty_lines('demo.txt') == ['a']", """def read_nonempty_lines(path):
    with open(path, encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]""", "with 保证文件关闭。先检查去掉空白后的内容，再收集非空行。"),
    "network_parse_query": ("parse_query('/?tag=tea') == {'tag': 'tea'}", """def parse_query(url):
    from urllib.parse import urlsplit, parse_qs
    pairs = parse_qs(urlsplit(url).query, keep_blank_values=True)
    return {key: values[0] for key, values in pairs.items()}""", "先提取查询字符串，标准库负责解码。对每个字段只取第一个值。"),
    "network_parse_response": (r"parse_http_response('HTTP/1.1 200 OK\n\nok')['body'] == 'ok'", r"""def parse_http_response(raw):
    import re
    head, body = re.split(r'\r?\n\r?\n', raw, maxsplit=1)
    status, *lines = head.splitlines()
    headers = {}
    for line in lines:
        key, value = line.split(':', 1)
        headers[key.strip().lower()] = value.strip()
    return {'status': int(status.split()[1]), 'headers': headers, 'body': body}""", "只在第一个空行切开正文。每个头字段只拆一次，保留值中的冒号。"),
    "project_parse_config": ("parse_config(' color = blue ') == {'color': 'blue'}", """def parse_config(text):
    data = {}
    for line in text.splitlines():
        if line.strip().startswith('#'):
            continue
        key, sep, value = line.partition('=')
        if sep:
            data[key.strip()] = value.strip()
    return data""", "注释行直接跳过。partition 保留第二个等号之后的内容。"),
    "project_expense_report": ("expense_report([{'category':'tea','amount':8}]) == {'tea':8}", """def expense_report(records):
    totals = {}
    for row in records:
        key = row['category']
        totals[key] = totals.get(key, 0) + row['amount']
    return totals""", "把类别作为字典键，每一笔叠加到之前的总金额上。空输入自然得到空字典。"),
    "project_inventory": ("Inventory().stock('tea') == 0", """class Inventory:
    def __init__(self):
        self.items = {}
    def stock(self, name):
        return self.items.get(name, 0)
    def add(self, name, quantity):
        if quantity <= 0:
            raise ValueError()
        self.items[name] = self.stock(name) + quantity
    def remove(self, name, quantity):
        if not 0 < quantity <= self.stock(name):
            raise ValueError()
        self.items[name] -= quantity
        return self.items[name]""", "查询缺失商品返回零。先检查数量与库存，再统一提交更改。"),
    "sum_even": ("sum_even([3, 4]) == 4", """def sum_even(numbers):
    return sum(n for n in numbers if n % 2 == 0)""", "先保留偶数再求和。空序列的和为 0。"),
    "count_words": ("count_words('hi hi') == {'hi': 2}", """def count_words(text):
    counts = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts""", "split 自动忽略连续空白，计数字典让不同单词独立累加。"),
    "safe_divide": ("safe_divide(6, 2) == 3", """def safe_divide(a, b):
    if b == 0:
        return None
    return a / b""", "先排除零除数，再计算商。"),
}


def coding():
    for original in (*_BANK, *EXERCISES):
        item = original.copy()
        example, solution, why = REFERENCES[item["id"]]
        if "category" not in item:
            item.update(category=BY_SKILL[item["skill"]]["category"], level=1,
                        skills=[item["skill"]], hints=item["hint"])
        sample = example if "\n" in example else "assert " + example
        kind = "综合项目题" if item["id"].startswith("project_") else "编程实践题"
        item.update(kind=kind, solution=solution, explanation=why, sample=sample,
                    starter=solution.splitlines()[0] + "\n    pass\n", choices=[])
        item["hints"] = build_hints(item, seeds=item["hints"][:2])
        yield item


# Preserve existing exercise IDs and append the tracing questions for both practice views.
BANK = {q["id"]: q for q in (*cards(), *coding(), *checkpoints(), *coding_tasks(), *output_questions())}
REFERENCES.update({k: (q["sample"], q["solution"], q["explanation"]) for k,q in BANK.items() if k.startswith("lab_")})
KINDS = sorted({q["kind"] for q in BANK.values()})
GROUPS = sorted({q["category"] for q in BANK.values()})


QUESTION_FIELDS = ("id", "title", "prompt", "kind", "category", "level", "skill", "skills",
                   "hints", "solution", "explanation")


def validate_question(question: dict, existing: dict | None = None) -> tuple[bool, list[str]]:
    """Check required fields, choice/answer consistency and duplicates."""
    if not isinstance(question, dict):
        return False, ["题目必须是一个对象"]
    errors = []
    for key in QUESTION_FIELDS:
        value = question.get(key)
        if key in ("level", "skills", "hints"):
            continue
        if not isinstance(value, str) or not value.strip():
            errors.append(f"缺少字段：{key}")
    if type(question.get("level")) is not int or question["level"] not in (1, 2, 3):
        errors.append("难度必须是 1、2 或 3")
    for key in ("skills", "hints"):
        values = question.get(key)
        if (not isinstance(values, list) or not values or
                not all(isinstance(v, str) and v.strip() for v in values)):
            errors.append(f"{key} 必须是非空文本列表")
        elif key == "hints" and len(values) != 4:
            errors.append("需要四级提示")
        elif key == "skills" and (question.get("skill") not in values or len(set(values)) != len(values)
                                  or any(x not in BY_SKILL for x in values)):
            errors.append("知识点应包含主题且与课程匹配")
    if errors:
        return False, errors
    kind = question["kind"]
    if kind not in KINDS or question["category"] not in GROUPS:
        errors.append("未知题型或主题")
    if not isinstance(question.get("sample", ""), str):
        errors.append("样例必须是文本")
    if kind in ("编程实践题", "综合项目题"):
        for key in ("tests", "sample", "starter"):
            if not isinstance(question.get(key), str) or not question[key].strip():
                errors.append(f"编程题缺少 {key}")
    elif "tests" in question:
        errors.append("概念题不能带执行测试")
    if kind in ("判断题", "单选题", "多选题"):
        choices = question.get("choices")
        if (not isinstance(choices, list) or not 2 <= len(choices) <= 10
                or not all(isinstance(x, str) and x.strip() for x in choices)
                or len(choices) != len(set(choices))):
            errors.append("选项必须包含 2 至 10 个不同的文本")
        else:
            answers = question["solution"].split(";") if kind == "多选题" else [question["solution"]]
            if not set(answers) <= set(choices) or len(answers) != len(set(answers)):
                errors.append("参考答案与选项不匹配")
            if kind == "多选题" and len(answers) < 2:
                errors.append("多选题至少应有两个正确选项")
            if kind == "判断题" and set(choices) != {"正确", "错误"}:
                errors.append("判断题的选项必须是正确和错误")
    if existing and any(old["id"] == question["id"] or old["title"].strip() == question["title"].strip()
                        or question_similarity(question, old) >= .72 for old in existing.values()):
        errors.append("题目重复或与现有题目过于相似")
    return not errors, errors


def question_similarity(left: dict, right: dict) -> float:
    """Return a simple token overlap score for generated-question deduplication."""
    def tokens(value):
        text = "".join(str(value or "").lower().split())
        return {text[i:i + 2] for i in range(max(0, len(text) - 1))}
    a = tokens(left.get("title", "") + left.get("prompt", ""))
    b = tokens(right.get("title", "") + right.get("prompt", ""))
    return len(a & b) / max(1, len(a | b))
