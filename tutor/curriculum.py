"""Sequence study, practice and projects, placing due reviews before new work."""
from collections import defaultdict
from datetime import date, timedelta
from .knowledge import TOPICS, LESSON_BY_ID
from .projects import PROJECT_FOR, PROJECT_BY_ID

NEEDS = {
    "语法": (), "类型": ("语法",), "运算符": ("类型",), "输入输出": ("类型",),
    "条件判断": ("运算符", "输入输出"), "循环": ("条件判断",),
    "字符串": ("类型",), "列表": ("循环",), "元组": ("列表",),
    "字典": ("列表", "字符串"), "集合": ("列表",), "函数": ("循环",),
    "作用域": ("函数",), "异常处理": ("函数", "输入输出"),
    "文件": ("字符串", "异常处理"), "模块": ("函数",),
    "类": ("函数", "字典"), "推导式": ("循环", "列表"),
    "排序": ("列表", "元组"), "算法": ("列表", "函数"),
    "递归": ("函数", "条件判断"), "队列": ("算法", "字典", "集合"),
    "测试": ("函数", "条件判断"), "生成器": ("循环", "函数"),
    "类型标注": ("函数", "类型"), "输入校验": ("字符串", "异常处理"),
    "第三方库": ("模块",), "网络": ("字符串", "字典", "模块"),
    "项目": ("字典", "函数", "文件", "测试"),
}
GOALS = {
    "掌握 Python 基础": ("语法", "类型", "运算符", "输入输出", "条件判断", "循环"),
    "开发个人项目": ("函数", "模块", "项目", "异常处理", "文件", "测试", "字典"),
    "数据分析入门": ("列表", "字典", "文件", "第三方库", "排序"),
    "完成课程作业": ("函数", "条件判断", "循环", "输入输出"),
    "准备编程面试": ("算法", "排序", "队列", "递归", "集合"),
}
EXTRA = {"headline": ("类",), "gate": ("集合",), "quiz": ("函数",), "rover": ("元组", "模块"),
         "postcard": ("模块",), "rank": ("函数",), "tickets": ("字符串",), "mosaic": ("字符串",)}
TITLES = {"lesson": "学", "practice": "练", "build": "做", "review": "复习"}


def requirements(key):
    project = PROJECT_BY_ID[PROJECT_FOR[key]]
    return set(project.skills).union(EXTRA.get(project.id, ()))


def sequence(done, weak, goal):
    known = {TOPICS[k] for k in done if k in TOPICS}
    pending = list(TOPICS)
    builds = list(TOPICS)
    focus = GOALS.get(goal, ())
    while pending:
        ready = [k for k in pending if k in done or known.issuperset(NEEDS[TOPICS[k]])]
        if not ready:
            raise ValueError("课程先修关系出现循环")
        key = min(ready, key=lambda k: (k not in done, TOPICS[k] not in weak, TOPICS[k] not in focus))
        pending.remove(key)
        if key not in done:
            yield "lesson", key, LESSON_BY_ID[key]["minutes"]
        known.add(TOPICS[key])
        yield "practice", key, 5
        for k in builds.copy():
            if k not in pending and known.issuperset(requirements(k)):
                builds.remove(k)
                yield "build", k, PROJECT_BY_ID[PROJECT_FOR[k]].minutes


def calendar(profile, done, weak, work, reviews):
    today = date.today()
    budget = max(1, profile["minutes"])
    used, finished, days = defaultdict(int), defaultdict(int), defaultdict(list)
    for row in work:
        if row["day"] == today.isoformat():
            used[today] += row["minutes"]
        # A review consumes today's budget. Its next occurrence comes from
        # the new due date and must always start with a fresh time slot.
        if row["kind"] != "review":
            finished[row["kind"], row["item"]] += row["minutes"]

    def place(start, kind, key, total):
        offset = finished[kind, key]
        day = start
        while offset < total:
            left = budget - used[day]
            if left < min(5, total-offset, budget) or (total-offset <= budget and total-offset > left and kind != "review"):
                day += timedelta(days=1)
                continue
            if left > 0:
                size = min(left, total - offset)
                days[day].append(dict(day=day.isoformat(), kind=kind, item=key, minutes=size,
                                      offset=offset, total=total))
                used[day] += size
                offset += size
            if offset < total:
                day += timedelta(days=1)
        return day

    for row in sorted(reviews, key=lambda r: r["due"] or ""):
        day = max(today, date.fromisoformat(row["due"])) if row["due"] else today
        place(day, "review", row["exercise_id"], 5)
    day = today
    for kind, key, minutes in sequence(done, weak, profile["goal"]):
        day = place(day, kind, key, minutes)
    return [task for day in sorted(days) for task in days[day]]
