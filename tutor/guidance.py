"""Small, stateful teaching steps. No student code is executed here."""

from __future__ import annotations

import re

from .knowledge import BY_SKILL
from .explanations import ASK, DETAIL, COMPREHENSION_FOLLOWUP


def infer_topic(text):
    text = re.sub(r"同类|类似|这类|分类|类别|种类|哪类|之类", "", (text or "").lower())
    aliases = {
        "列表推导": "推导式", "集合推导": "推导式", "复杂度": "算法", "冒泡": "排序", "二分查找": "算法",
        "列表解析": "推导式", "list comprehension": "推导式", "推导式": "推导式",
        "迭代器": "生成器", "虚拟环境": "第三方库", "pip": "第三方库", "import": "模块",
        "try": "异常处理", "except": "异常处理", "finally": "异常处理", "assert": "测试",
        "split": "字符串", "join": "字符串", "strip": "字符串", "格式化": "字符串",
        "布尔": "类型", "bool": "类型", "float": "类型",
        "append": "列表", "extend": "列表", "追加": "列表", "切片": "列表",
        "list": "列表", "dict": "字典", "tuple": "元组", "set": "集合", "range": "循环",
        "while": "循环", "for": "循环", "break": "循环", "continue": "循环",
        "input": "输入输出", "print": "输入输出", "对象": "类", "class": "类",
        "return": "函数", "def": "函数", "参数": "函数", "变量": "类型", "str": "字符串", "int": "类型",
        "get": "字典", "sorted": "排序", "sort": "排序", "累加": "循环",
        "条件": "条件判断", "if": "条件判断", "异常": "异常处理", "yield": "生成器",
        "下标": "列表", "索引": "列表", "缩进": "语法", "字典推导": "推导式",
    }
    # Explicit subject names take precedence over incidental function names.
    for word in ("列表推导", "字典推导", "集合推导", "推导式", "列表解析", "list comprehension",
                 "复杂度", "条件判断", "边界条件", "类型标注", "递归", "生成器", "作用域"):
        if word in text:
            return aliases.get(word, word)
    for word in sorted(BY_SKILL, key=len, reverse=True):
        if word in text:
            return aliases.get(word, word)
    for word, topic in aliases.items():
        if (re.search(rf"(?<![a-z_]){word}(?![a-z_])", text) if word.isascii() else word in text):
            return topic
    return None


ERROR = re.compile(r"\b([A-Za-z]*Error|[A-Za-z]*Exception)\b", re.I)
CODE = re.compile(r"^[ \t]*(?:(?:async\s+)?(?:def|class|for|while|if|from|import|return)\s+(?=[a-zA-Z_0-9('\"\[])"
                  r"|(?:print|input)\s*\((?!\)\s*[\u4e00-\u9fff])|[a-zA-Z_]\w*\s*(?:[+\-*/]?=(?!=)|\.[a-zA-Z_]\w*\())", re.M)


def split_source(text, attached=""):
    """Accept code from attachments, markdown fences and plain chat pastes."""
    if attached.strip():
        return text, attached
    block = re.search(r"```(?:python|py)?[ \t]*\n?(.*?)```", text, re.I | re.S)
    if block:
        return (text[:block.start()] + text[block.end():]).strip() or "帮我检查这段代码", block[1].strip("\n")
    if match := CODE.search(text):
        return text[:match.start()].strip() or "帮我检查这段代码", text[match.start():].strip("\n")
    return text, ""


def previous_guide(history):
    if not history or isinstance(history, str):
        return {}
    return next((item.get("guide", {}) for item in reversed(history) if item.get("role") == "assistant"), {})


def prior_topic(history):
    if isinstance(history, str):
        return next((topic for line in reversed(history.splitlines()) if (topic := infer_topic(line))), "")
    for item in reversed(history or []):
        if topic := item.get("guide", {}).get("topic"):
            return topic
        if item.get("role") == "user" and (topic := infer_topic(item.get("content", ""))):
            return topic
    return ""


STUCK = re.compile(r"不懂|不会|不太会|不清楚|不知道|不明白|没懂|卡住|没思路|新手|零基础|提示|线索|直接给|答案|完整代码|代写|看不懂")
ADVANCED = re.compile(r"已掌握|我会了|我懂了|有基础|熟悉|太简单|提高难度|只提问")
LEVEL_NAMES = {0: "自动调整", 1: "只提问", 2: "给线索", 3: "拆步骤", 4: "举例验证"}


def intensity(level, learner, text, last):
    if level:
        return max(1, min(4, level))
    if ADVANCED.search(text):
        return 1
    base = {1: 3, 2: 2, 3: 2, 4: 1}.get(learner, 2)
    if STUCK.search(text):
        return min(4, max(2, last.get("strength", base) + 1))
    if last.get("confirmed"):
        return max(1, last.get("strength", base) - 1)
    return last.get("strength", base)


# Each checkpoint contains a prediction, recognized short answers, a clue, and
# a contrasting example. Long/free-form explanations are never auto-certified.
PROBES = {
    "字典读取": ("字典为空时，用 get 读取键 tea 并指定默认值 5，得到什么？", "5|五", "区分查到键和没有查到键两种情况。", "读取完成后，这个空字典里有几个键？"),
    "跳过循环": ("依次访问 1、2、3，遇到 2 时先 continue 再到打印语句，最终打印哪些数？", "1,3", "注意 continue 跳过的是哪一段。", "把 continue 换成 break，还会打印哪些数？"),
    "累加": ("从 0 开始，依次加上 2、4、6，最后是多少？", "12|十二", "逐轮写下累计值。", "如果每轮开头都重置为 0，最后是多少？"),
    "列表遍历": ("列表有 3 个元素，遍历时不修改它，循环体执行几次？", "3|三", "一次取一个元素。", "若列表最初为空，循环体执行几次？"),
    "函数参数": ("函数有一个默认值为 8 的参数，调用时传入 3，函数内读到的值是多少？", "3|三", "先看调用时有没有提供实参。", "如果省略这个参数，会读到几？"),
    "二分": ("从 16 个候选项开始，每次恰好排除一半，两轮后剩几个？", "4|四", "逐轮把候选数减半。", "同样两轮，若开始有 32 项，还剩几个？"),
    "语法": ("同一个 if 分支里的两行应该对齐吗？", "应该|要|是|对齐|应该对齐", "留意每行开头的空格。", "第二行向左退一层后，它还属于这个分支吗？"),
    "类型": ("给数字 7 加上引号后，它的类型是什么？", "str|字符串|文本", "先看这个值的写法。", "两个带引号的数字用加号连接会发生什么？"),
    "运算符": ("17 除以 5 的余数是多少？", "2|二", "先找出不超过 17 的最大 5 的倍数。", "余数为零说明了什么？"),
    "条件判断": ("规则是满 60 分及格，恰好 60 分算及格吗？", "算|是|算及格|及格|是的", "先看边界上的等号。", "如果改成超过 60 分才及格，哪一个整数分数的结果变了？"),
    "循环": ("`range(1, 4)` 依次产生哪些数？", "1,2,3|一二三", "留意循环在哪个数之前停下。", "把起点改成 4，也就是 `range(4, 4)`，循环体会执行几次？"),
    "while": ("当 while 的条件一开始就是假时，循环体执行几次？", "0|零|不会执行", "想想先检查条件还是先执行循环体。", "如果条件一直为真又没有退出语句，会出现什么现象？"),
    "字符串": ("字符串 `'Python'` 的第一个字符下标是多少？", "0|零", "位置编号和日常计数的起点可能不同。", "如果只取前三个字符，切片的右端点该写几？"),
    "列表": ("列表 `[10, 20, 30]` 中，20 的下标是多少？", "1|一", "试着给三个元素从左到右标号。", "列表只剩一个元素时，访问下标 1 会发生什么？"),
    "切片": ("对列表 `[10, 20, 30, 40]` 取切片 `[1:3]`，得到哪些元素？", "20,30", "分别标出从哪里开始和在哪里停止。", "把右端点再往右移一格，会多出哪个元素？"),
    "追加": ("列表 `[1]` 用 `append` 追加整个 `[2, 3]` 后，外层有几个元素？", "2|二|两个|两", "先分清外层列表和内层列表。", "如果从同一个初始列表改用 `extend`，外层长度会变成多少？"),
    "元组": ("`(3)` 和 `(3,)` 中哪个是元组？", "(3,)|后者|第二个|第二种", "观察括号里面的标点。", "元组里有一个列表时，能改变那个列表的内容吗？"),
    "字典": ("字典里只有键 `'茶'`，再给同一个键赋新值后有几个键？", "1|一|一个|还是一个", "关注键是否发生变化。", "如果读取一个从未存入的键，怎样给它一个默认值？"),
    "新增键": ("字典里只有键 `'茶'`，再给新键 `'水'` 赋值后有几个键？", "2|二|两个|两", "先列出赋值操作前后的键名。", "如果接下来只修改水的价格，键的总数会改变吗？"),
    "集合": ("把 1、1、2 放入集合后，会留下几个元素？", "2|二|两个|两", "先圈出重复的值。", "能用下标稳定地取出集合的第一个元素吗？"),
    "函数": ("一个普通函数只打印数字，没有写 `return`，调用者拿到的返回值是什么？", "none|空值", "屏幕显示的内容和调用者收到的值可能不同。", "如果下一步要把这个数字加一，函数应该把值交给谁？"),
    "作用域": ("在函数里给普通局部变量重新赋值，同名全局变量会跟着改变吗？", "不会|不变|否|不会改变", "看看赋值发生在哪个作用域。", "如果修改的是两个作用域共享的列表内容，会有什么不同？"),
    "递归": ("递归每次都用同样的正整数调用自己，能靠减到零来结束吗？", "不能|不会|否", "相邻两次调用之间，参数发生了什么变化。", "如果输入可能为负数，怎样保证下一步离终点更近？"),
    "异常处理": ("把文本 `'abc'` 转成整数时，你预期会遇到哪种异常？", "valueerror|值错误", "区分参数类型不对和文本内容不合要求。", "如果输入变成空字符串，原先的处理方式还适用吗？"),
    "文件": ("想保留旧内容并在末尾写入，应该考虑哪种文件模式？", "a|追加|追加模式", "先确定能否覆盖原内容。", "遇到空文件时，逐行读取会得到几行？"),
    "模块": ("只在直接运行脚本时执行的入口，通常检查哪个内置变量？", "__name__", "同一个文件既能直接运行，也能被导入。", "如果把入口判断去掉，导入模块时会有什么变化？"),
    "类": ("创建两个独立实例后，修改其中一个的普通实例属性会影响另一个吗？", "不会|否|不会影响", "关注数据究竟保存在实例上还是类上。", "如果把可变列表放在类上，两个实例各追加一次会怎样？"),
    "推导式": ("列表推导式从 1、2、3、4 中只保留偶数，再平方，会得到哪些值？", "4,16", "先筛选，再变换。", "对于 1、2、3、4，如果改成先平方再保留大于 5 的值，会留下哪些数？"),
    "排序": ("用 `sorted` 得到结果后，原列表的顺序会自动改变吗？", "不会|否|不会改变|不变", "区分新对象与原地操作。", "需要保留原顺序时，你会怎样验证这件事？"),
    "算法": ("一层循环恰好访问 n 个元素，输入翻倍后访问次数变成原来的几倍？", "2|两|二|两倍", "按每个元素被访问的次数来数。", "若每轮还要遍历全部 n 个元素，输入翻倍后总访问次数变成几倍？"),
    "队列": ("A、B、C 依次进入先进先出队列，谁先离开？", "a", "想想排队买东西时的顺序。", "如果每次从刚加入的那一端取出，会变成哪种顺序？"),
    "测试": ("规则是年满 18 岁可以报名，最接近边界的两个整数年龄是哪两个？", "17,18|18,17", "在允许与拒绝两边各挑一个值。", "若条件误写成大于 18，哪个用例能暴露问题？"),
    "生成器": ("生成器暂停并交出一个值时会用哪个关键字？", "yield", "想想下一次获取元素时如何从原位置继续。", "当生成器已经耗尽，再取一个元素会怎样？"),
    "类型标注": ("只写上 int 类型标注，Python 会自动把字符串转成整数吗？", "不会|否|不", "区分类型说明与运行时操作。", "在函数入口，怎样验证调用者传来的值符合要求？"),
    "输入校验": ("只允许 1 到 10 的整数，输入 11 应被接受吗？", "不|不应|不应该|否|不能|不接受", "格式合法与数值范围是两件事。", "如果输入是空文本，最先遇到的检查是什么？"),
    "输入输出": ("在键盘输入 18，`input` 读到的值是什么类型？", "str|字符串|文本", "留意终端读进来的原始内容。", "想让这个值参与加法，计算前需要做哪一步？"),
    "第三方库": ("两个项目依赖的库版本互相冲突，怎样隔离安装环境？", "虚拟环境|venv", "先确认每个项目使用哪个解释器。", "换一台电脑后，怎样知道需要安装哪些依赖？"),
    "网络": ("链接里有 `q=tea&q=milk`，键 q 对应几个值？", "2|二|两|两个", "同名参数可能出现多次。", "只保留第一个值时，会丢掉哪部分信息？"),
    "项目": ("按类别汇总开销，同类有 8 元和 3 元两笔，累计金额是多少？", "11|十一", "先按同一类别归组。", "再来一笔同类退款，怎样在原有汇总上更新？"),
}


TRANSFER = {
    "字典读取": ("0|零", "读取默认值和写入键是两个不同操作。"),
    "跳过循环": ("1|一", "考虑循环退出时已经访问了哪些值。"),
    "累加": ("6|六", "看最后一次重置后的值。"),
    "列表遍历": ("0|零", "先看是否有第一个元素。"),
    "函数参数": ("8|八", "回到定义时的默认值。"),
    "二分": ("8|八", "把第一次的候选数也翻倍。"),
    "循环": ("0|零|一次也不执行|不执行|不会执行", "起点和终点重合，检查能不能取到第一个值。"),
    "列表": ("越界|下标越界|索引越界|报错|会报错|indexerror|会越界|抛出indexerror", "对比元素个数和最大的合法下标。"),
    "推导式": ("9,16", "先写出每个数的平方，再对平方后的值做比较。"),
    "追加": ("3|三", "想想逐项添加和整体添加的差别。"),
    "切片": ("40", "找到原先第一个没有被取到的元素。"),
    "字符串": ("3|三", "切片不含右端点。"),
    "函数": ("调用者|调用它的代码|调用方|调用者手里", "想想接下来是谁需要用到这个数字。"),
    "字典": ("get|用get|dict.get|用dict.get|使用get|get方法|使用get方法", "找一个允许指定默认值的读取方法。"),
    "新增键": ("不会|不变|否|不会改变", "价格是键还是值，先区分这两者。"),
    "算法": ("4|四", "分别看外层和内层执行的次数，再把它们相乘。"),
    "条件判断": ("60|60分", "比较刚好达到标准与严格超过标准。"),
    "集合": ("不|不能|不可以|否", "想一想集合是否约定了顺序。"),
    "测试": ("18|18岁", "选恰好能区分两个比较符的值。"),
    "输入输出": ("转成整数|转换成整数|转为整数|转成数字|int|用int|类型转换", "想想需要数值加法还是文本拼接。"),
}

SMALLER = {
    "循环": ("只看右端点，`range(1, 4)` 会取到 4 吗？", "不|不会|不能|不包括|不包含|否|取不到"),
    "列表": ("先看第一项，10 的下标是多少？", "0|零"),
    "推导式": ("先不算平方，原来的四个数中哪些是偶数？", "2,4"),
    "字典": ("两次赋值用的是同一个键吗？", "是|是的|同一个"),
    "追加": ("`append` 一次接收几个待追加的对象？", "1|一"),
    "函数": ("屏幕上看到的数字一定是函数返回值吗？", "不|不一定|不是|否"),
    "算法": ("从 5 项增到 10 项，遍历的次数变为原来的几倍？", "2|两|二"),
}


def _short(text):
    text = text.strip().lower().rstrip("。！!吧呢")
    cleaned = re.sub(r"^(?:我觉得|我认为|我猜)?(?:应该是|答案是|下标是|有|返回值是|返回|输出(?:应该)?(?:是|为)?|结果是|是)?", "", text)
    if text in ("是", "是的"):
        return "是"
    cleaned = re.sub(r"(?<=\d)(?:\s+|和|及)(?=\d)", ",", cleaned)
    return re.sub(r"[\s\[\]`'\"“”]|(?:次|个|倍|元)$", "", cleaned.replace("，", ",").replace("、", ",")) or text


def pending_probe(guide):
    track = guide["track"]
    if guide.get("smaller"):
        return SMALLER[track]
    probe, answers, _, transfer = PROBES[track]
    if guide["step"] == 1:
        return transfer, TRANSFER.get(track, ("", ""))[0]
    if guide["step"] >= 2:
        return f"你会用什么最小例子来验证刚才关于「{guide['topic']}」的推理？", ""
    return probe, answers


def reasoned_prediction(text, guide):
    """Keep free-form reasoning separate from objectively checkable results."""
    if guide.get("mode") != "concept" or guide.get("step", 0) > 1:
        return "", ""
    parts = re.split(r"[，,。；;\s]*(?:因为|理由是|由于|所以我认为)", text, maxsplit=1)
    if len(parts) != 2:
        return "", ""
    expected = {_short(v) for v in pending_probe(guide)[1].split("|") if v}
    if _short(parts[0]) not in expected:
        return "", ""
    reason = parts[1].strip(" 。！")
    if guide.get("track") == "循环" and not guide.get("step") and not guide.get("smaller"):
        if re.fullmatch(r"(?:range(?:\(1[,，]\s*4\))?\s*)?(?:是左闭右开(?:的)?(?:区间)?|(?:不包含|不包括|不含|取不到|不取)(?:右端点|结束值|终点|上限)?\s*4?|(?:右端点|终点)4?不取)", reason, re.I) and reason:
            return "verified", reason
        if re.search(r"(?<!不)(?:包含|包括|取到|取了|包含了)(?:右端点|终点)?\s*4", reason):
            return "conflict", reason
    return "uncertain", reason


def recognized(text, guide):
    if guide.get("mode") != "concept":
        return False
    _, expected = pending_probe(guide)
    return bool(expected and (_short(text) in {_short(x) for x in expected.split("|")}
                              or reasoned_prediction(text, guide)[0] == "verified"))


def concept_step(text, history, skills, level, learner, skill_state=None):
    prev = previous_guide(history)
    explicit = infer_topic(text)
    prior = prior_topic(history)
    followup = (prev.get("mode") == "concept" and prior == "推导式"
                and COMPREHENSION_FOLLOWUP.search(text) and not re.search("换话题|改讲", text))
    if followup:
        explicit = prior
    if reasoned_prediction(text, prev)[0] or recognized(text, prev) or (prev.get("mode") == "concept" and prev.get("smaller") and
                                   recognized(text, dict(prev, smaller=False))):
        explicit = None
    topic = explicit or prior or next((s for s in skills if s in BY_SKILL), "")
    topic = {"边界条件": "测试", "异常": "异常处理"}.get(topic, topic)
    if topic not in PROBES:
        return "你现在想弄懂哪个 Python 概念，或者哪一步让你卡住了？", {"mode": "start", "strength": level or 2}
    track = topic
    if topic == "列表":
        if re.search("追加|添加|append|extend", text, re.I):
            track = "追加"
        elif "切片" in text:
            track = "切片"
        elif "遍历" in text:
            track = "列表遍历"
    elif topic == "循环" and "while" in text.lower():
        track = "while"
    elif topic == "循环" and re.search("break|continue|跳过", text, re.I):
        track = "跳过循环"
    elif topic == "循环" and re.search("累加|求和", text):
        track = "累加"
    elif topic == "字典" and re.search("get|默认值", text, re.I) and not recognized(text, prev):
        track = "字典读取"
    elif topic == "字典" and re.search("新增|添加|赋值|更新", text):
        track = "新增键"
    elif topic == "函数" and "参数" in text:
        track = "函数参数"
    elif topic == "算法" and "二分" in text:
        track = "二分"
    continuing = prev.get("mode") == "concept" and topic == prev.get("topic")
    if continuing and track == topic and not (explicit and ASK.search(text)):
        track = prev["track"]
    same = continuing and track == prev.get("track") and not re.search("重新|从头", text)
    strength = intensity(level, learner, text, prev if same else {})
    state = dict(mode="concept", topic=topic, track=track, strength=strength, tries=0, step=0,
                 checks=prev.get("checks", 0) if same else 0)
    probe, _, clue, transfer = PROBES[track]
    prefix = ""
    from .skill_graph import TRACK_SKILLS
    known = (skill_state and skill_state.get("topic") == topic and
             skill_state.get("subskill") == TRACK_SKILLS.get(track) and
             skill_state.get("next_action") == "transfer_question" and
             not re.search("从头|重新|基础", text))
    # A request to explain the checkpoint is not a prediction or a failed try.
    more = DETAIL.search(text) or followup
    asking = more or ASK.search(text)
    if not level and asking and strength == 1 and not ADVANCED.search(text):
        state["strength"] = strength = 2
    if same and asking and not recognized(text, prev) and not reasoned_prediction(text, prev)[0]:
        for key in ("step", "tries", "smaller", "negative"):
            if key in prev:
                state[key] = prev[key]
        state.update(assisted=True, explanation="detail")
        if "例" in text or (prev.get("explanation") == "detail" and not followup):
            state["example_number"] = prev.get("example_number", 0) + 1
        if state["step"] >= 2:
            state["step"] = 3
            return f"想用一道「{topic}」练习检验这个想法吗？", state
        return pending_probe(state)[0], state
    if not same and (explicit or asking) and not re.search("提示|线索|直接给|完整代码|代写|只提问", text):
        state["explanation"] = "detail" if more else "intro"
        if more:
            state["assisted"] = True
    if not same and (ADVANCED.search(text) or known):
        state.update(step=1)
        return transfer, state
    if same:
        step = prev.get("step", 0)
        reason, _ = reasoned_prediction(text, prev)
        if reason in ("conflict", "uncertain"):
            state.update(step=step, smaller=prev.get("smaller", False), assisted=True)
            if reason == "conflict":
                return "列出的数字对了，但理由提到会取到 4。若包含 4，你的列表最后还应多出哪个数？", state
            return "预测值匹配。理由还需要单独核对。你能用一个更小的输入验证它吗？", dict(state, step=2, smaller=False)
        if track == "递归" and step == 1 and re.search("减一|减1|减去1|- *1", text):
            state.update(step=1, assisted=True)
            return "从 −2 再减 1 得到 −3，离 0 更远了。若每次只走一步，你会让 −2 变成多少？", dict(state, negative=True)
        if prev.get("negative") and text.strip().replace("−", "-") == "-1":
            return "从 −2 到 −1 缩短了距离。正数和负数分别应该朝哪个方向走？", dict(state, step=2)
        if step == 0 and not prev.get("smaller") and recognized(text, prev):
            state.update(step=1, checks=state["checks"] + 1, confirmed=True)
            return ("" if strength == 1 else "这次预测对了。换一个条件试试。\n\n") + transfer, state
        if step == 0 and prev.get("smaller") and recognized(text, prev):
            state.update(confirmed=True, assisted=True)
            return ("" if strength == 1 else "这一步对了，回到原来的问题。\n\n") + probe, state
        if step == 1 and recognized(text, prev):
            state.update(step=2, checks=state["checks"] + 1, confirmed=True)
            feedback = "两次预测都对了。" if state["checks"] == 2 else "这次预测对了。"
            return ("" if strength == 1 else feedback + "\n\n") + pending_probe(state)[0], state
        if step == 1 and track not in TRANSFER and not STUCK.search(text):
            state.update(step=2)
            return pending_probe(state)[0], state
        if step >= 2:
            state.update(step=3)
            if STUCK.search(text):
                return "只改变刚才例子中的一个值，你会选哪个值？", state
            return (f"想用一道「{topic}」练习检验这个想法吗？" if step == 2 else
                    f"关于「{topic}」，你还想弄清哪一个细节？"), state
        state.update(step=step, tries=prev.get("tries", 0) + 1)
        if not level and not ADVANCED.search(text):
            strength = state["strength"] = min(4, max(2, prev.get("strength", 2) + 1))
        if strength > 1 and (state["tries"] >= 2 or re.search("生活中|打比方|换个方式|举个例", text)):
            state.update(assisted=True, smaller=False)
            if track == "循环" and step == 0:
                analogies = [
                    "把 4 号门当成停车线。你从 1 号门出发，在 4 号门前停下，依次走过哪些门？",
                    "把数轴写成 1 → 2 → 3 ｜ 4，竖线处停止。竖线左边有哪些数字？",
                    "试着在动手实验中打印 list(range(1, 4))。你看到哪些数字？",
                ]
                return analogies[max(0, state["tries"]-2) % len(analogies)], state
            if step == 0:
                from .lesson_guides import GUIDES
                guide = GUIDES[BY_SKILL[topic]["id"]]
                example = (guide.first, guide.second)[state["tries"] % 2]
                return f"我们先看一个具体例子。{example.reasoning}\n\n{probe}", state
        if step == 1:
            probe = transfer
            clue = TRANSFER.get(track, ("", clue))[1]
        elif track in SMALLER and not prev.get("smaller"):
            probe = SMALLER[track][0]
            state.update(smaller=True)
        if not STUCK.search(text):
            prefix = "先核对一下推理过程。"
    if strength == 1:
        return probe, state
    if not same and not STUCK.search(text):
        prefix = f"先用一个小问题看看你对「{topic}」的理解。"
    if same or strength >= 3 or STUCK.search(text):
        prefix += clue
    if strength >= 3 and not state.get("smaller") and not state.get("step"):
        prefix += {
            "循环": "从起点开始，每次加 1，碰到终点前停下。",
            "列表": "把第一个位置标为 0，再往后数。",
            "追加": "把传入的整个对象画成一个方框，再数外层的方框。",
            "切片": "左端点要取，右端点不取。",
            "函数": "在纸上分两栏记下屏幕输出和返回值。",
            "推导式": "在纸上先划掉奇数，再单独处理剩下的数。",
            "字典": "分别列出修改前和修改后的键，再比较两列。",
        }.get(track, BY_SKILL[topic]["summary"].split("。")[0] + "。")
    if strength == 4 and not state.get("step"):
        prefix += {"循环": "例如从 5 到 7 之前只经过 5、6。",
                   "列表": "例如两个元素的位置分别是 0 和 1。",
                   "追加": "例如放入一整盒积木，外层只多了一盒。",
                   "算法": "例如先比较 5 项和 10 项的访问次数。"}.get(track, "可以换一个更小的输入，先预测再验证。")
    if same and state["tries"] > 1 and step == 0:
        prefix += "这次只写出你的预测，暂时不用解释。"
    return prefix + "\n\n" + probe, state


# A diagnosis starts from the student's hypothesis. Follow-up turns narrow
# the observation to one value or boundary; only a real submission is evidence.
DIAGNOSTICS = {
    "indexerror": ("列表", "对照下标和序列长度。", "长度为 3 时，最后一个合法的非负下标是多少？"),
    "keyerror": ("字典", "先列出当时实际存在的键。", "读取之前，怎样确认目标键已经存在？"),
    "typeerror": ("类型", "把参与这次操作的值和类型分开写。", "哪个操作数的类型可能和你预期的不同？"),
    "valueerror": ("类型", "区分值的类型与内容。", "什么最短输入能让这次转换失败？"),
    "zerodivisionerror": ("条件判断", "检查除法发生前的两个操作数。", "哪一种除数会让这个运算失去意义？"),
    "nameerror": ("作用域", "按执行顺序查找第一次赋值。", "第一次使用这个名字时，程序已经执行了哪一次赋值？"),
    "syntaxerror": ("语法", "对照报错行和上一行的标点，检查括号与冒号。", "哪一处语句还没写完整？"),
    "indentationerror": ("语法", "比较相邻语句的缩进层级。", "这条语句应该归到哪个代码块？"),
    "attributeerror": ("类型", "确认调用方法前变量指向的对象。", "该对象的实际类型提供这个方法吗？"),
    "loop": ("循环", "只跟踪进入循环的第一轮和最后一轮。", "最后一次更新变量后，循环条件还成立吗？"),
    "return": ("函数", "分别追踪打印内容和函数返回值。", "走到这条路径末尾时，调用者会收到什么？"),
    "input": ("输入输出", "关注从终端读到的数据类型。", "读取后第一次参与运算时，这个值是什么类型？"),
    "division": ("运算符", "检查分母的取值范围。", "分母取哪个值时需要单独处理？"),
    "index": ("列表", "先写下容器长度和正在访问的位置。", "这个位置在容器允许的范围内吗？"),
    "generic": ("", "选一个能复现问题的最小输入，逐行记录变量。", "第一次和预期不同的中间值是什么？"),
}


def diagnostic_step(text, source, findings, skills, history, level, learner, evidence="", fresh=False):
    prev = previous_guide(history)
    same = prev.get("mode") == "debug" and not fresh
    strength = intensity(level, learner, text, prev if same else {})
    syntax = next((s for s in findings if "语法错误" in s), "")
    error = ERROR.search(evidence or text)
    if syntax:
        kind = "indentationerror" if "indent" in syntax else "syntaxerror"
    elif error:
        kind = error[1].lower()
    elif same:
        kind = prev["issue"]
    else:
        kind = next((k for token, k in (("input(", "input"), ("[", "index"), ("/", "division"),
                                         ("for ", "loop"), ("while ", "loop"), ("def ", "return"))
                     if token in source), "generic")
    topic, clue, probe = DIAGNOSTICS.get(kind, DIAGNOSTICS["generic"])
    step = prev.get("step", 0) + 1 if same else 0
    state = dict(mode="debug", issue=kind, topic=topic or next(iter(skills), ""), strength=strength, step=step)
    if evidence and "所有测试通过" in evidence:
        return "如果输入规模增加十倍，哪一步的时间或内存开销最值得复查？", state
    if not source and not error and not same and not evidence:
        return "能贴出最短的相关代码或报错的最后一行吗？", state
    if not step and not evidence and not STUCK.search(text):
        if strength == 1:
            return "你最怀疑哪一行先偏离了预期？", state
        observation = "我只做了静态检查，还没有运行代码。" if source else "我们先看你提供的报错。"
        if syntax and strength >= 3:
            observation += syntax.split("：")[0] + "。"
        if error and not syntax:
            observation += f"先看 `{error[1]}` 出现的位置。"
        return observation + "\n\n你觉得最可能出问题的是哪一行？", state
    if step >= 2 and not STUCK.search(text):
        probe = ("改动后，你打算用哪个边界输入验证猜想？" if step == 2 else
                 "把你的预测和实际结果对照，最早在哪一步出现了差异？")
    if strength == 1:
        return probe, state
    note = (syntax.split("：")[0] + "。" if syntax else "") + clue
    if strength >= 3:
        note += "先写出期望值，再和这一行的实际值对照。"
    if strength == 4:
        note += "例如只保留一个元素，或只让循环走一轮。"
    return note + "\n\n" + probe, state
