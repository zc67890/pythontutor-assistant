"""Short worked examples for chat, backed by the same notes as the lesson reader."""
import re

from .knowledge import BY_SKILL
from .lesson_guides import GUIDES
from .skill_graph import GRAPH


# Use different inputs from the diagnostic questions so students still get to predict.
WALKTHROUGHS = {
    "语法": "给新同学的欢迎语放进 `if is_new:` 下面并缩进，公共通知与 `if` 对齐。老同学登录时会跳过欢迎语，仍会看到通知。",
    "类型": "商品编号 `'03'` 要保留开头的零。`'03' * 2` 会重复文本，得到 `'0303'`。要算两件的价钱，`int('03') * 2` 先转成数字 3，再乘 2 得到 6。",
    "运算符": "将 14 块饼干平均分给 4 个人。`14 // 4` 得到每人 3 块，`14 % 4` 得到剩下的 2 块。用 `3 * 4 + 2` 可以验算。",
    "条件判断": "设满 100 元免运费。`amount >= 100` 对 99、100、101 的判断依次为假、真、真。若写成 `>`，刚好 100 元的顾客就要多付运费。",
    "循环": "要给 5 到 7 号座位贴标签，用 `for seat in range(5, 8):`。第一轮 `seat` 是 5，之后每轮加 1。到 8 就停，所以依次处理 5、6、7。",
    "while": "倒计时从 `left = 3` 开始。满足 `left > 0` 就打印，再减 1。屏幕依次出现 3、2、1。减到 0 后条件为假，漏写减法就会反复打印 3。",
    "跳过循环": "依次检查 4、5、6 号包裹。在打印前发现 5 号有破损，用 `continue` 会打印 4 和 6，换成 `break` 就只打印 4。",
    "累加": "三笔消费是 5、3、7 元，`total` 从 0 开始，每次加一笔就依次变成 5、8、15。若每轮都清零，就只剩最后一笔 7 元。",
    "字符串": "对 `code = 'PY-08'`，`code[:2]` 取到 `'PY'`，`code[3:]` 跳过分隔符得到 `'08'`。保留字符串就能保留开头的 0。",
    "列表": "把座位表写成 `names = ['林', '周', '李']`。`names[0]` 取到林，`names[-1]` 取到李。执行 `names[1] = '吴'` 后，第二个座位换人，列表长度仍是 3。",
    "切片": "`seats = ['A', 'B', 'C', 'D', 'E']`。`seats[2:4]` 从下标 2 开始，到 4 之前停下，因此只取下标 2、3，得到 `['C', 'D']`。原列表不变。",
    "追加": "从 `[8]` 出发，`append([3, 5])` 把整批当成一项，得到 `[8, [3, 5]]`。重新从 `[8]` 出发，`extend([3, 5])` 逐项加入，得到 `[8, 3, 5]`。",
    "列表遍历": "对 `[0, 0, 5]` 边走边删，删除第一个 0 后第二个 0 前移，下一轮会直接看到 5。用 `[x for x in data if x != 0]` 收集有效值就能得到 `[5]`。",
    "元组": "坐标 `point = (2, 5)` 用 `x, y = point` 拆开，x 得到 2，y 得到 5。若要右移一格，用 `(x + 1, y)` 构造新坐标 `(3, 5)`。",
    "字典": "从 `prices = {'苹果': 6}` 开始。执行 `prices['苹果'] = 8` 会覆盖价格，接着写 `prices['梨'] = 5` 才会增加一个商品。此时查苹果得到 8。",
    "新增键": "空字典第一次写 `scores['林'] = 80` 会新增一项。再写 `scores['林'] = 90` 只更新分数，`len(scores)` 仍然是 1。",
    "字典读取": "设 `stock = {'苹果': 0}`。`stock.get('苹果', 9)` 得到已有库存 0，`stock.get('梨', 9)` 才得到 9。读取后字典里仍只有苹果。",
    "集合": "周一签到 `{'林', '周'}`，周二签到 `{'周', '李'}`。用 `&` 求交集只留下周，用 `|` 求并集得到三个人。重复签到的周只算一次。",
    "函数": "假设翻倍函数 `double` 用 `return x * 2` 返回结果。调用 `double(3)` 会把 3 交给 x，再把 6 交回调用处。所以 `double(3) + 1` 能继续算出 7。",
    "函数参数": "若 `price(count, unit=5)` 返回件数乘单价，`price(3)` 用默认单价算出 15，`price(3, unit=8)` 则用传入的单价算出 24。",
    "作用域": "外层 `rate = 2`。函数用同名参数接收 5，内部计算 `rate * 3` 得到 15。函数结束后，外层再算同一表达式得到 6。",
    "递归": "求 3 的阶乘时，调用顺序是 `3 → 2 → 1 → 0`。最深处先返回 1，随后逐层乘回 1、2、3，最终得到 6。每一步都要靠近终止条件。",
    "异常处理": "把 `int(text)` 放进 `try`。输入 `'12'` 时正常得到 12，输入 `'三'` 时转入 `except ValueError`，可以提示重新输入。只捕获预期内的异常才能看见其他错误。",
    "文件": "若文件有两行 `Ada` 和 `Lin`，第一次 `f.readline()` 取第一行并移动读取位置，第二次得到下一行。到末尾再读会得到空字符串。",
    "模块": "`import math` 之后，`math.sqrt(16)` 得到 `4.0`。改用 `from math import sqrt` 后可直接写 `sqrt(16)`。两种方式的区别在于当前作用域多了哪个名字。",
    "类": "小林和小周各有一个 `Reader` 实例。若在 `__init__` 中为每位读者创建 `self.books = []`，小林借书后只有他的列表多一本。把列表放在类上可能让两人共用书单。",
    "排序": "设 `scores = [70, 95, 80]`。`sorted(scores, reverse=True)` 得到 `[95, 80, 70]`，原来的第一项仍是 70。若写 `scores.sort()`，原列表就按升序排列。",
    "算法": "在 `[5, 8, 2, 9]` 中顺序找 2，先排除 5 和 8，第三次比较命中。找 7 则要检查全部 4 项。分析最坏情况时要算上这种未命中。",
    "二分": "在 `[2, 4, 7, 9, 12]` 中找 9。先和中间的 7 比，9 较大，排除左边和中点。只需继续在 `[9, 12]` 中查找。数据无序时无法这样排除。",
    "队列": "`deque(['林', '周'])` 里有两人。用 `append('吴')` 让吴排到队尾，`popleft()` 叫走林，剩下周和吴。误用 `pop()` 就会先叫走吴。",
    "测试": "规则是满 100 元免运费。分别用 99、100、101 检查，预期为假、真、真。如果误写成 `> 100`，只有中间的用例会失败。",
    "生成器": "对 `g = (n * 2 for n in [3, 5])`，第一次 `next(g)` 算出 6，第二次算出 10。此后 `list(g)` 得到 `[]`，因为两项都已经取走。",
    "类型标注": "`twice(n: int) -> int` 约定接收整数。若函数体计算 `n * 2`，传 3 得到 6，传 `'3'` 却会得到 `'33'`，因为字符串乘整数表示重复。",
    "输入校验": "若人数限定为 1 到 20，`' 3 '` 去空格后能转成整数并通过。`'21'` 能转换却超范围，`'3.5'` 则在格式检查时就应拦下。",
    "输入输出": "输入 `12` 后，`input()` 读到 `'12'`。拼接 `'3'` 得到 `'123'`。若先用 `int` 转换，再加数字 3，就得到 15。",
    "第三方库": "假设两个项目分别需要某个库的 1.x 和 2.x。给它们各建一个环境，再分别运行 `python -m pip show 包名`，对比版本和安装路径。",
    "网络": "`parse_qs('tag=py&tag=web')` 会把两个同名参数收集到一起，得到 `{'tag': ['py', 'web']}`。只读下标 0 就会丢掉第二个选项。",
    "项目": "把交通费按分记入字典。先支出 300 分，退款 80 分就加上 −80，净额为 220 分。到展示时才换算成 2.20 元，其他类别单独累计。",
}

# Keep the main explanation short enough for a chat bubble. The second turn
# can show a runnable lesson example, including its input and expected output.
DETAIL = re.compile(r"详细|具体|展开|细讲|讲细|仔细|深入|举.*例|换个例子|再来个例子|再讲|再解释|没看懂|没听懂|没懂|逐行|一步一步|通俗|大白话")
ASK = re.compile(r"讲讲|讲一下|讲解|解释|介绍|什么是|是什么|怎么用|如何使用|怎么理解|为什么|区别|我想学")
COMPREHENSION_FOLLOWUP = re.compile(r"普通.*(?:循环|for)|改写成.*for|if.*(?:最后|后面|前面|放在|位置)|执行顺序|先筛选|先平方", re.I)
PITFALLS = {
    "循环": "`range(5)` 给出 0 到 4。要从 1 数到 5，写 `range(1, 6)`。反向数时还需指定负步长。",
    "列表": "长度为 3 的列表，非负下标最大是 2。访问 `names[3]` 会引发 `IndexError`。",
    "切片": "终点超过列表长度，切片会取到末尾。单独访问越界下标则会报错。步长可以是负数，但不能是 0。",
    "字典读取": "`get` 只读取。若想在键缺失时写入默认值，可以用 `setdefault`。",
    "函数参数": "省略参数才会采用默认值。主动传入 `None` 或 0，也会覆盖默认值。",
    "作用域": "给局部名字重新赋值，只改变这个名字的指向。若两个名字指向同一个列表，调用 `append` 改动的内容在两处都能看见。",
    "模块": "导入也会执行模块顶层语句。把演示代码放在 `if __name__ == '__main__':` 下，导入时就不会执行这段演示。",
    "队列": "空队列调用 `popleft()` 会报错。先检查队列里还有没有元素。",
    "文件": "`'w'` 会清空已有文件，`'a'` 从末尾追加。写入前先确定旧内容是否要保留。",
}

# A learner may ask about a narrower operation than the lesson's default quiz.
# Use the matching note without changing which checkpoint is being assessed.
FOCUS = {
    "字符串": (("split|join|分割|拼接", 2), ("格式化|f-string", 3), ("strip|清理|大小写", 1)),
    "字典": (("items|遍历", 2), ("计数|分组", 3)),
    "类型": (("布尔|bool|真假", 2), ("float|浮点|数字类型", 0)),
    "排序": (("稳定", 2), ("多条件|多字段", 3), ("key|lambda", 1)),
    "输入输出": (("split", 1), ("print|sep|end", 2)),
    "算法": (("空间复杂度", 3), ("嵌套|双重", 2)),
    "生成器": (("迭代器|next", 1), ("惰性", 2), ("耗尽", 3)),
    "运算符": (("比较|等号", 1), ("逻辑|短路", 2), ("优先级", 3)),
    "异常处理": (("finally", 2), ("try|except", 1)),
    "函数": (("定义|调用", 0),),
    "作用域": (("闭包|nonlocal", 2), ("默认参数", 3)),
    "第三方库": (("pip", 1),),
}


def _comprehension(text, expanded):
    if "字典推导" in text:
        return ("**字典推导式** 用 `{键: 值 for 变量 in 数据 if 条件}` 创建新字典。\n\n"
                "**例子**　`{n: n * n for n in [2, 3, 4] if n > 2}`\n\n"
                "先跳过 2。接着用 3 作键、9 作值，再用 4 作键、16 作值，得到 `{3: 9, 4: 16}`。"
                "如果多个元素产生同一个键，后面的值会覆盖前面的值。")
    if "集合推导" in text:
        return ("**集合推导式** 用 `{表达式 for 变量 in 数据 if 条件}` 收集不重复的结果。\n\n"
                "**例子**　`{n * n for n in [-2, 2, 3]}` 依次算出 4、4、9，集合只保留 4 和 9。"
                "改用方括号就会得到列表 `[4, 4, 9]`，重复值也会保留。")
    if "嵌套" in text or "双层" in text:
        return ("**嵌套列表推导式** 可以把多行数据摊成一列。两个 `for` 从左到右对应外层和内层循环。\n\n"
                "给定 `rows = [[1, 2], [], [3]]`，读 `[x for row in rows for x in row]` 时，"
                "先取第一行，依次放入 1 和 2。空行取不到元素，最后一行放入 3。新列表是 `[1, 2, 3]`。")
    if expanded:
        return ("**把列表推导式还原成普通循环**\n\n"
                "列表推导式把遍历、筛选和生成新列表写在一起。读 `[表达式 for 变量 in 数据 if 条件]` 时，"
                "每次先取一个值，再看它是否符合条件，最后才计算最左边的表达式。\n\n"
                "假设要给及格的同学各加 5 分。下面两种写法都会得到 `[65, 85]`。\n\n"
                "```python\nscores = [55, 60, 80]\nbonus = [\n    s + 5 for s in scores\n    if s >= 60\n]\nprint(bonus)\n```\n\n"
                "```python\nscores = [55, 60, 80]\nbonus = []\nfor s in scores:\n    if s >= 60:\n        bonus.append(s + 5)\nprint(bonus)\n```\n\n"
                "**逐项看**　55 未达到 60，直接跳过。60 刚好达标，放入 65。80 也达标，再放入 85。"
                "这就是为什么写在最前面的 `s + 5` 要等条件通过后才计算。\n\n"
                "**如果要保留每个人的位置**，写 `[s + 5 if s >= 60 else s for s in scores]`，"
                "得到 `[55, 65, 85]`。前面的 `if … else …` 决定放什么，末尾的 `if` 决定放不放。")
    return ("**列表推导式** 用一行表达式从已有数据创建一个新列表。比如从一组成绩里挑出及格分数，再给每个及格分数加 5 分。\n\n"
            "**基本写法**　`[表达式 for 变量 in 数据 if 条件]`。只做转换时，可以省略末尾的 `if 条件`。\n\n"
            "**例子**　`[s + 5 for s in [55, 60, 80] if s >= 60]`\n\n"
            "1. **取值**　`for s in …` 让 `s` 依次取 55、60、80。\n"
            "2. **筛选**　每取一个分数，先判断 `s >= 60`。55 跳过，60 和 80 通过。\n"
            "3. **转换**　只对通过的分数计算 `s + 5`，依次放入 65、85。\n\n"
            "**结果**　`[65, 85]`。原来的三个分数保持不变。\n\n"
            "**容易弄反的地方**　虽然 `s + 5` 写在最前面，筛选用的仍是原分数。55 没有机会先加到 60。")


def explanation(text, guide, mode, last):
    topic, track = guide["topic"], guide["track"]
    lesson = GUIDES[BY_SKILL[topic]["id"]]
    expanded = guide["explanation"] == "detail" or mode == "explain"
    pitfall = PITFALLS.get(track, lesson.pitfall)
    if track == "推导式" and not guide.get("example_number"):
        kind = next((x for x in ("字典推导", "集合推导", "嵌套", "双层", "列表推导") if x in text), "")
        if not kind and last.get("track") == track:
            kind = last.get("comprehension_kind", "")
        guide["comprehension_kind"] = kind
        return _comprehension(kind, expanded)
    index = GRAPH[topic].index(guide["subskill"])
    if last.get("track") == track and guide["explanation"] == "detail":
        index = last.get("note_index", index)
    index = next((i for pattern, i in FOCUS.get(track, ()) if re.search(pattern, text, re.I)), index)
    guide["note_index"] = index
    note = lesson.notes[index]
    heading = GRAPH[topic][index]
    if track == "类型" and "变量" in text:
        note = "变量名用来引用一个值。赋值时先算等号右边，再把结果绑定到左边的名字。`n = 3` 后写 `n = n + 1`，右边用原来的 3 算出 4，再把 4 交给 n。"
        heading = "变量与赋值"
    elif track == "条件判断":
        note = lesson.notes[1]
    elif track == "运算符" and index == 0:
        note = "`/` 算普通除法，`//` 得到向下取整的商，`%` 得到余数。整除和取余常用来处理分组和剩余数量。"
    elif track == "函数" and index == 2:
        note = lesson.notes[0] + "`return` 结束本次调用，并把计算结果交给调用者。"
    if not expanded and not guide.get("example_number"):
        return (f"**{topic} · {heading}**　{note}\n\n**举个例子**　{WALKTHROUGHS[track]}\n\n"
                f"**容易出错的地方**　{pitfall}")
    use_second = track in ("语法", "while", "跳过循环", "模块", "二分", "类型标注", "切片", "列表遍历")
    number = guide.setdefault("example_number", 1)
    if number % 2 == 0:
        use_second = not use_second
    ex = lesson.second if use_second else lesson.first
    stdin = f"**标准输入**\n\n```text\n{ex.stdin.rstrip()}\n```\n\n" if ex.stdin else ""
    return (f"**原理**　{note}\n\n**示例**\n\n```python\n{ex.source}\n```\n\n{stdin}"
            f"**预期输出**\n\n```text\n{ex.output}\n```\n\n**逐步拆解**　{ex.reasoning}\n\n"
            f"**容易出错的地方**　{pitfall}")
