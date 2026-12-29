"""A compact skill graph used by the tutor state machine.

The graph is deliberately data first. It gives the tutor a stable vocabulary
for subskills, misconceptions and next actions without asking a model to
invent a curriculum on every turn.
"""

from __future__ import annotations

import json
import re



GRAPH = {
    "语法": ("缩进与代码块", "注释", "名称与赋值", "表达式"),
    "类型": ("数字类型", "字符串", "布尔值", "显式转换"),
    "运算符": ("算术运算", "比较运算", "逻辑运算", "优先级"),
    "条件判断": ("布尔条件", "分支顺序", "边界比较", "真值判断"),
    "循环": ("range 与 for", "while 终止", "break 与 continue", "循环累加"),
    "字符串": ("索引与切片", "清理文本", "split 与 join", "格式化"),
    "列表": ("创建与索引", "切片", "append 与 extend", "遍历与修改"),
    "元组": ("序列解包", "单元素元组", "不可变性", "嵌套可变对象"),
    "字典": ("键值读写", "get 默认值", "遍历 items", "计数与分组"),
    "集合": ("去重", "成员判断", "交集并集", "无序性"),
    "函数": ("定义与调用", "参数", "return", "作用域"),
    "作用域": ("局部变量", "全局变量", "闭包与 nonlocal", "可变默认参数"),
    "递归": ("基本情况", "规模缩小", "调用栈", "递归转迭代"),
    "异常处理": ("异常类型", "try except", "finally", "输入错误"),
    "文件": ("with 管理资源", "文件模式", "逐行读取", "编码"),
    "模块": ("import", "模块入口", "项目结构", "循环导入"),
    "类": ("实例属性", "__init__", "实例方法", "类属性"),
    "推导式": ("筛选条件", "表达式变换", "嵌套推导式", "可读性"),
    "排序": ("sorted 与 sort", "key 函数", "稳定排序", "多条件排序"),
    "算法": ("线性扫描", "二分查找", "嵌套复杂度", "空间复杂度"),
    "队列": ("FIFO", "deque", "广度优先搜索", "访问去重"),
    "测试": ("断言", "边界用例", "异常用例", "最小复现"),
    "生成器": ("yield", "迭代器协议", "惰性计算", "耗尽状态"),
    "类型标注": ("基础标注", "容器泛型", "返回值契约", "运行时校验"),
    "输入校验": ("格式校验", "范围校验", "允许值", "资源边界"),
    "输入输出": ("input 类型", "split", "print 格式", "标准输入"),
    "第三方库": ("虚拟环境", "pip", "依赖清单", "版本冲突"),
    "网络": ("URL 组成", "查询参数", "解析响应", "错误处理"),
    "项目": ("数据建模", "拆分函数", "持久化", "项目测试"),
}

ALIASES = {
    "range": "range 与 for", "for": "range 与 for", "while": "while 终止",
    "append": "append 与 extend", "extend": "append 与 extend", "追加": "append 与 extend",
    "切片": "切片", "下标": "创建与索引", "索引": "创建与索引", "get": "get 默认值",
    "items": "遍历 items", "return": "return", "返回": "return", "作用域": "作用域",
    "递归": "基本情况", "终止条件": "基本情况", "try": "try except", "finally": "finally",
    "逐行": "逐行读取", "遍历": "遍历与修改", "break": "break 与 continue",
    "continue": "break 与 continue", "累加": "循环累加", "求和": "循环累加", "默认参数": "可变默认参数",
    "计数": "计数与分组", "分组": "计数与分组", "关键字参数": "参数", "二分": "二分查找", "with": "with 管理资源", "类属性": "类属性", "self": "实例属性",
    "推导式": "筛选条件", "复杂度": "嵌套复杂度", "o(n": "嵌套复杂度", "边界": "边界用例",
    "assert": "断言", "yield": "yield", "input": "input 类型", "split": "split",
    "虚拟环境": "虚拟环境", "parse_qs": "查询参数",
}


def subskills_for(topic: str) -> tuple[str, ...]:
    return GRAPH.get(topic, (topic or "Python 基础",))


def infer_subskill(text: str = "", source: str = "", topic: str = "") -> str:
    haystack = f"{text}\n{source}".lower()
    choices = subskills_for(topic)
    for name in choices:
        if name.lower() in haystack:
            return name
    for alias, subskill in sorted(ALIASES.items(), key=lambda pair: len(pair[0]), reverse=True):
        if subskill not in choices:
            continue
        if (re.search(rf"(?<![a-z_]){re.escape(alias)}(?![a-z_])", haystack)
                if alias.isascii() else alias in haystack):
            return subskill
    return subskills_for(topic)[0]


def normalise_state(row: dict | None, topic: str, subskill: str) -> dict:
    row = dict(row or {})
    return {
        "topic": row.get("topic") or topic,
        "subskill": row.get("subskill") or subskill,
        "level": max(0, min(5, int(row.get("level", 0) or 0))),
        "attempts": int(row.get("attempts", 0) or 0),
        "independent_checks": int(row.get("independent_checks", 0) or 0),
        "transfer_checks": int(row.get("transfer_checks", 0) or 0),
        "misconceptions": json.loads(row["misconceptions"]) if isinstance(row.get("misconceptions"), str) else list(row.get("misconceptions", []) or []),
        "next_action": row.get("next_action") or "diagnose",
        "last_evidence": row.get("last_evidence") or "",
        "seen_checks": json.loads(row["seen_checks"]) if isinstance(row.get("seen_checks"), str) else list(row.get("seen_checks", []) or []),
    }


def choose_focus(states: list[dict], topic: str = "") -> dict:
    candidates = [normalise_state(row, row.get("topic", topic), row.get("subskill", "")) for row in states]
    if topic:
        candidates = [row for row in candidates if row["topic"] == topic]
    if not candidates:
        topic = topic or "循环"
        subskill = subskills_for(topic)[0]
        return normalise_state(None, topic, subskill)
    return min(candidates, key=lambda row: (row["level"], -row["attempts"], row["subskill"]))


ACTIONS = {
    "diagnose": "预测结果", "independent_check": "独立作答", "transfer_question": "变式检验",
    "guided_practice": "带提示重试", "spaced_review": "间隔复习", "debug": "核对报错",
    "reflect": "解释思路", "practice": "练习验证", "read": "查看建议",
}

TRACK_SKILLS = {"追加": "append 与 extend", "切片": "切片", "列表": "创建与索引",
                "字典": "键值读写", "新增键": "键值读写", "函数": "return", "循环": "range 与 for",
                "while": "while 终止", "算法": "线性扫描", "类型": "显式转换", "测试": "边界用例",
                "元组": "单元素元组", "条件判断": "边界比较", "输入输出": "input 类型",
                "推导式": "筛选条件", "字典读取": "get 默认值", "跳过循环": "break 与 continue",
                "累加": "循环累加", "列表遍历": "遍历与修改", "函数参数": "参数", "二分": "二分查找"}
REVIEW_POINTS = {
    "追加": "整体追加与逐项扩展", "循环": "range 的右端点", "列表": "下标从零开始",
    "切片": "切片的右端点", "字典": "同名键覆盖", "函数": "打印值与返回值",
    "推导式": "筛选与变换的顺序", "while": "首次条件判断", "算法": "输入规模与循环次数",
}
# The order corresponds to the three curated cards per subject.
CARD_SKILLS = {
    "语法": (1, 0, 0), "类型": (0, 0, 3), "运算符": (3, 0, 0), "条件判断": (1, 2, 3),
    "循环": (0, 2, 2), "字符串": (0, 1, 2), "列表": (2, 3, 3), "元组": (1, 0, 3),
    "字典": (1, 0, 0), "集合": (0, 2, 0), "函数": (2, 2, 1), "作用域": (0, 3, 2),
    "递归": (1, 2, 1), "异常处理": (0, 2, 1), "文件": (1, 0, 2), "模块": (0, 0, 1),
    "类": (1, 3, 3), "推导式": (0, 1, 2), "排序": (0, 0, 2), "算法": (1, 2, 0),
    "队列": (1, 1, 3), "测试": (0, 1, 1), "生成器": (0, 3, 3), "类型标注": (3, 1, 2),
    "输入校验": (2, 1, 3), "输入输出": (0, 2, 1), "第三方库": (0, 1, 2), "网络": (0, 1, 1),
    "项目": (0, 0, 0),
}


def exercise_skill(q, topic):
    if q.get("subskill") in GRAPH.get(topic, ()):
        return q["subskill"]
    key = q["id"]
    if key.startswith("card_") and key[5:].isdigit() and topic in CARD_SKILLS:
        return GRAPH[topic][CARD_SKILLS[topic][int(key[5:]) % 3]]
    overrides = {("sum_even", "列表"): "遍历与修改", ("count_words", "字典"): "计数与分组",
                 ("basic_grade", "条件判断"): "分支顺序", ("basic_sum_digits", "循环"): "循环累加",
                 ("func_flatten_once", "列表"): "遍历与修改", ("ds_two_sum", "列表"): "遍历与修改",
                 ("network_parse_response", "网络"): "解析响应", ("project_expense_report", "字典"): "计数与分组"}
    return overrides.get((key, topic), infer_subskill(q.get("prompt", ""), topic=topic))


def next_action(state):
    if not state["attempts"]:
        return "diagnose"
    if state.get("last_evidence", "").startswith("未通过"):
        return "guided_practice"
    if not state["independent_checks"]:
        return "independent_check"
    if not state["transfer_checks"]:
        return "transfer_question"
    if state["independent_checks"] < 2:
        return "independent_check"
    return "spaced_review"


def transition(state, event, seen):
    """Accumulate an assessed event, never cumulative counts supplied by a chat or model."""
    state = dict(state)
    if not event:
        return state
    passed, key = event["passed"], event["key"]
    transfer = event["transfer"]
    assisted = event["assisted"]
    kind = "迁移题" if transfer else "基础题"
    if event.get("review"):
        kind = "到期复习"
    state["attempts"] += 1
    state["last_evidence"] = ("通过" if passed else "未通过") + kind + ("（有帮助）" if assisted else "（独立）")
    if not passed:
        point = event.get("point", "")
        if point:
            state["misconceptions"] = list(dict.fromkeys([point, *state["misconceptions"]]))[:5]
        state["level"] = max(0, state["level"] - 1)
    else:
        if not assisted:
            if key not in seen:
                state["independent_checks"] += 1
                seen.add(key)
            if transfer and "transfer:" + key not in seen:
                state["transfer_checks"] += 1
                seen.add("transfer:" + key)
        independent = min(2, state["independent_checks"])
        transferred = int(bool(state["transfer_checks"]))
        grade = 1 + independent + transferred
        if event.get("review") and not assisted and grade == 4:
            grade = 5
        state["level"] = max(state["level"], grade)
    state["seen_checks"] = sorted(seen)
    state["next_action"] = next_action(state)
    return state


def concept_event(guide, previous, text):
    """Only keyed replies to a previously asked question count."""
    from .guidance import TRANSFER, STUCK, recognized
    if (previous.get("mode") != "concept" or guide.get("track") != previous.get("track")
            or previous.get("resumed") and "protocol" not in previous
            or previous.get("smaller") or previous.get("step", 0) > 1):
        return None
    track = previous["track"]
    transfer = previous.get("step") == 1
    if transfer and track not in TRANSFER:
        return None
    passed = recognized(text, previous)
    if not passed and (STUCK.search(text) or not re.fullmatch(
            r"[\s\d.,，、\[\]]+|[a-zA-Z_]+|(?:是|否|不对|对|错|可以|不能|会|不会)", text.strip())):
        return None
    return dict(passed=passed, key=f"probe:{track}:{int(transfer)}", transfer=transfer,
                assisted=bool(previous.get("tries") or previous.get("assisted")
                              or previous.get("strength", 2) >= 3 or previous.get("mode_setting") == "explain"),
                point=REVIEW_POINTS.get(track, previous.get("subskill", track)))
