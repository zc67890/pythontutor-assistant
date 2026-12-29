"""Small intent router for the local teaching, planning and exercise roles."""

from __future__ import annotations

import random
import re
from datetime import date
from dataclasses import dataclass, field, replace
from typing import Any

from .assistant import guided_answer
from .guidance import (CODE, ERROR, PROBES, SMALLER, STUCK, infer_topic, pending_probe,
                       previous_guide, recognized, split_source)
from .quiz import chat_attempt, hints_for
from .analysis import analyze_source
from .questions import BANK
from .retrieval import retrieve
from .skill_graph import exercise_skill, infer_subskill, next_action, normalise_state

ROLES = {
    "controller": "识别学习者意图，整理当前题目、代码与学习状态。",
    "teacher": "通过预测与反例引导学生解释思路。",
    "evaluator": "审阅教学回复，阻止直接解答、多个问题和虚构实测。",
    "memory": "合并已核实的独立练习、迁移和复习证据，恢复当前进度。",
    "question": "挑选符合当前知识水平和薄弱知识点的基础题。",
    "reviewer": "根据实测结果和静态检查解释代码，不能编造运行结果。",
    "planner": "按目标、学习时间与掌握度安排学习内容。",
    "analyst": "只依据已保存记录总结练习、薄弱知识点与复习任务。",
}

ROLE_NAMES = {"teacher": "概念引导", "evaluator": "教学复核", "question": "练习推荐", "reviewer": "代码诊断",
              "planner": "学习规划", "analyst": "学习分析", "controller": "学习助手"}

ROLE_PROTOCOLS = {
    "controller": {"input": ("question", "profile", "history"),
                    "output": ("intent", "role", "next_action")},
    "teacher": {"input": ("question", "level", "history", "memory"),
                 "output": ("guiding_question", "guide")},
    "evaluator": {"input": ("draft", "evidence", "level"), "output": ("reviewed_response", "quality")},
    "memory": {"input": ("guide", "event"), "output": ("skill_state", "next_action")},
    "question": {"input": ("profile", "skills", "mastery"),
                  "output": ("question_id", "reason", "difficulty")},
    "reviewer": {"input": ("exercise", "source", "findings", "evaluation"),
                  "output": ("evidence", "diagnosis", "next_step")},
    "planner": {"input": ("profile", "mastery", "history"),
                 "output": ("plan", "priority", "reason")},
    "analyst": {"input": ("history", "mastery", "mistakes"),
                 "output": ("summary", "weaknesses", "recommendations")},
}


@dataclass(slots=True)
class AgentContext:
    """Shared, typed context passed between the role modules."""

    question: str = ""
    source: str = ""
    findings: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    level: int = 2
    history: list[dict[str, str]] = field(default_factory=list)
    profile: str = ""
    memory: str = ""
    exercise: dict[str, Any] | None = None
    evaluation: dict[str, Any] | None = None
    plan: str = ""
    report: str = ""
    learner: int = 2
    quiz_provider: str = "本地题库"
    mode: str = "guided"
    skill_state: dict[str, Any] = field(default_factory=dict)
    retrieved: str = ""


@dataclass(frozen=True, slots=True)
class AgentResult:
    role: str
    response: str
    provider: str
    exercise_id: str = ""
    hint_level: int = 0
    guide: dict = field(default_factory=dict)


def context_from(question: str, source: str = "", findings=None, skills=None, level: int = 2,
                 history=None, profile: str = "", memory: str = "", exercise=None,
                 evaluation=None, learner=2, mode="guided", skill_state=None,
                 retrieved="") -> AgentContext:
    question, source = split_source(question or "", source or "")
    if source.strip() and not findings:
        findings, skills = analyze_source(source)
    context = AgentContext(question=question or "", source=source or "",
                           findings=list(findings or []), skills=list(skills or []), level=level,
                           history=history_messages(history), profile=profile or "", memory=memory or "",
                           exercise=exercise, evaluation=evaluation, learner=learner,
                           mode=mode if mode in ("explain", "quick") else "guided",
                           skill_state=dict(skill_state or {}), retrieved=retrieved or "")
    return context


def _protocol(context: AgentContext, role: str, guide: dict | None = None) -> dict:
    guide = guide or {}
    topic = guide.get("topic") or infer_topic(context.question) or (context.skills[0] if context.skills else "Python 基础")
    subskill = guide.get("subskill") or infer_subskill(context.question, context.source, topic)
    if context.exercise and guide.get("mode") == "quiz":
        subskill = exercise_skill(context.exercise, topic)
    same = context.skill_state.get("topic") == topic and context.skill_state.get("subskill") == subskill
    state = normalise_state(context.skill_state if same else {}, topic, subskill)
    objective = {
        "teacher": "形成一个可解释的概念判断",
        "reviewer": "定位一个可验证的代码差异",
        "question": "完成一次独立练习或试答",
        "planner": "安排下一段学习内容",
        "analyst": "根据记录反馈学习建议",
    }.get(role, "推进当前学习目标")
    action = {"quiz": "practice", "debug": "debug"}.get(guide.get("mode"), next_action(state))
    if guide.get("mode") == "concept":
        action = ("guided_practice" if guide.get("tries") else
                  {0: "diagnose", 1: "transfer_question", 2: "reflect", 3: "practice"}.get(guide.get("step"), action))
    if role in ("planner", "analyst"):
        action = "read"
    return {"intent": role, "topic": topic, "subskill": subskill, "objective": guide.get("objective", objective),
            "next_action": guide.get("next_action") or action, "hint_level": guide.get("strength", 0),
            "evidence": guide.get("evidence") or state["last_evidence"],
            "confidence": guide.get("model_confidence", "rule_based"),
            "mode": context.mode}


def _annotate(result: AgentResult, context: AgentContext, role: str | None = None) -> AgentResult:
    guide = dict(result.guide or {})
    guide["protocol"] = _protocol(context, role or result.role, guide)
    if guide.get("mode") in {"concept", "quick", "quiz", "debug", "model"}:
        guide.setdefault("topic", guide["protocol"]["topic"])
        guide.setdefault("subskill", guide["protocol"]["subskill"])
    guide["protocol"].update(response=result.response, question_id=result.exercise_id,
                             hint_level=result.hint_level or guide.get("strength", 0))
    return replace(result, guide=guide)


def route_intent(text: str, has_code: bool = False, history=None) -> str:
    text = (text or "").strip().lower()
    if has_code or "```" in text or CODE.search(text):
        return "reviewer"
    last = previous_guide(history)
    if recognized(text, last):
        return "teacher"
    if last.get("mode") == "debug" and re.search(r"查看参考解法|查看答案|参考实现|完整解法", text):
        return "teacher"
    if last.get("step") == 3 and last.get("mode") == "concept" and text in ("好", "好的", "可以", "想", "行", "来吧", "要"):
        return "question"
    if re.search(r"生成.{0,12}(?:题|练习)|(?<!输)出(?!.*问题).{0,8}题|出一道|给我练习|设计.{0,6}练习|来一道|换一道|再出一|再给我一题"
                 r"|再来一题|同类题|来一题|考考我|要练习|想练|练习题|换一题|更难|难一点|简单一点|提高难度|降低难度"
                 r"|^(?:练习|做题|出题|来点练习)$|(?:给我|来|要).{0,8}练习", text):
        return "question"
    if re.search(r"学习计划|学习路线|学习规划|复习计划|今天学什么", text):
        return "planner"
    if re.search(r"报告|学习统计|统计学习|掌握度|学习进度|我的进度|正确率|薄弱点|^统计$", text):
        return "analyst"
    if ERROR.search(text) or re.search(r"报错|出错|调试|诊断|找错|哪里错|哪行错|bug|traceback|报了错|检查代码|哪里有问题|输出有问题", text):
        return "reviewer"
    if last.get("mode") == "debug" and not re.search("什么是|换个|换话题|讲讲|想学|解释一下|如何使用", text):
        return "reviewer"
    if re.search("这段代码|上面代码|刚才的代码|哪一行|上一段", text):
        return "reviewer"
    return "teacher"


def choose_question(level: int, skills=(), seed=None):
    pool = list(BANK.values())
    preferred = set(skills)
    focused = [q for q in pool if preferred.intersection(q["skills"])]
    if focused:
        pool = focused
    pool.sort(key=lambda q: (abs(q["level"] - max(1, min(3, level))), q["level"]))
    tier = pool[0]["level"]
    tied = [q for q in pool if q["level"] == tier]
    return random.Random(seed).choice(tied)


def history_messages(history):
    """Normalize stored chat text or message dictionaries for model context."""
    if not history:
        return []
    if isinstance(history, (list, tuple)):
        return [x for x in history if isinstance(x, dict) and x.get("role") in {"user", "assistant"}]
    messages = []
    current_role, current = None, []
    for line in str(history).splitlines():
        match = re.match(r"^(user|assistant):\s*(.*)$", line)
        if match:
            if current_role:
                messages.append({"role": current_role, "content": "\n".join(current).strip()})
            current_role, current = match.group(1), [match.group(2)]
        elif current_role:
            current.append(line)
    if current_role:
        messages.append({"role": current_role, "content": "\n".join(current).strip()})
    return messages[-8:]


def recent_exercise(history, bank):
    """Use stored metadata from the latest reply, never parse model text as an ID."""
    reply = next((m for m in reversed(history) if m.get("role") == "assistant"), {})
    return bank.get(reply.get("exercise_id"))


def exercise_hint_level(history, exercise_id):
    today = date.today().isoformat()
    return max((m.get("hint_level", 0) for m in history
                if m.get("exercise_id") == exercise_id and m.get("day", today) == today), default=0)


def conversation_topics(history, bank):
    """Summarize recent subject changes without retaining code or verbatim messages."""
    topics = []
    for m in reversed(history):
        exercise = bank.get(m.get("exercise_id"))
        if m.get("guide", {}).get("topic"):
            topic = m["guide"]["topic"]
        elif m.get("role") == "user":
            topic = infer_topic(m.get("content", ""))
        elif exercise:
            topic = exercise["skill"]
        else:
            continue
        if topic and topic not in topics:
            topics.append(topic)
        if len(topics) == 5:
            break
    return topics


def exercise_help(context):
    q = context.exercise
    question = context.question
    last = exercise_hint_level(context.history, q["id"])
    prev = previous_guide(context.history)
    guide = dict(mode="quiz", topic=prev.get("topic") if prev.get("mode") == "quiz" else q["skill"])
    if context.mode == "quick" and re.search("答案|解法|实现|怎么做|怎么写|代码|解决|讲解|直接给", question) and not re.search("不要|别给|先不|只要提示", question):
        solution = q["solution"]
        answer = f"```python\n{solution}\n```" if "tests" in q else f"`{solution}`"
        guide.update(next_action="practice", assisted=True, evidence="已查看参考解法")
        return AgentResult("teacher", f"**参考解法**\n\n{answer}\n\n{q['explanation']}\n\n请在练习页验证这份思路。",
                           "快速解决", q["id"], 4, guide)
    request = ((STUCK.search(question) and not question.startswith("答案是")) or
               re.search("思路|怎么做|怎么写|给我代码|帮我写|解法|直接告诉|揭晓", question))
    if not request:
        ok = chat_attempt(q, question)
        if ok is True:
            guide.update(quiz_correct=True, next_action="reflect")
            return AgentResult("question", "这次试答与题目要求一致，聊天试答不计成绩。\n\n你能用一句话解释判断依据吗？",
                               "本地题库", q["id"], last, guide)
        if ok is False:
            guide.update(quiz_correct=False)
    else:
        ok = None
    cap = context.level or 4
    depth = min(cap, last + 1)
    if context.level == 0 and context.learner == 1 and last == 0 and request:
        depth = 2
    if prev.get("quiz_correct") and not request and ok is None:
        body = "你会怎样改变题目中的一个条件，让刚才的判断不再成立？"
        guide.update(quiz_correct=True)
        depth = last
    else:
        body = hints_for(q)[depth - 1]
        if (context.level != 1) and ok is False:
            body = "这次试答还不匹配，先核对一个细节。\n\n" + body
        if context.level != 1 and re.search("完整|答案|代写|直接给", question):
            body = "我会保留最后一步给你完成。\n\n" + body
    guide.update(strength=depth or 1)
    if context.mode == "explain" and not guide.get("quiz_correct"):
        docs = retrieve(q["prompt"], [q["skill"]], exercise_skill(q, q["skill"]))
        note = next((x for x in docs if x["url"] and x["topic"] == q["skill"]), None)
        if note and not any(v.lower() in note["text"].lower() for v in q["solution"].split(";")):
            body = f"**原理**　{note['text']}\n\n{body}"
        else:
            body = "先根据题意判断输入和输出的关系，再逐项核对限制条件。\n\n" + body
    return AgentResult("teacher", body, "本地题库", q["id"], max(last, depth), guide)


def dispatch(context: AgentContext, role: str | None = None) -> AgentResult:
    selected = role or route_intent(context.question, bool(context.source.strip()), context.history)
    if selected not in ROLE_PROTOCOLS or selected in ("controller", "evaluator", "memory"):
        selected = "teacher"
    if selected == "planner" and context.plan:
        return _annotate(AgentResult(selected, context.plan, "本地学习记录"), context, selected)
    if selected == "analyst" and context.report:
        return _annotate(AgentResult(selected, context.report, "本地学习记录"), context, selected)
    if selected == "question":
        q = context.exercise
        if not q:
            from .quiz import HARDER, EASIER
            last = next((r for r in reversed(context.history) if r.get("role") == "assistant"), {})
            if last.get("exercise_id") and (HARDER.search(context.question) or EASIER.search(context.question)):
                direction = "更难" if HARDER.search(context.question) else "更简单"
                return _annotate(AgentResult(selected,
                    f"当前主题暂时没有{direction}的匹配题，保留原题。可以试着设计一个边界输入，或换一道同级练习。", context.quiz_provider,
                    last["exercise_id"], exercise_hint_level(context.history, last["exercise_id"]),
                    dict(mode="quiz", topic=last.get("guide", {}).get("topic"))), context, selected)
            return _annotate(AgentResult(selected, "暂时没有匹配这组要求的练习。你想换成哪个知识点？", context.quiz_provider), context, selected)
        subject = infer_topic(context.question) or previous_guide(context.history).get("topic")
        subject = subject if subject in q["skills"] else q["skill"]
        body = f"**{q['skill']} · {q['kind']} · 难度 {q['level']}**\n\n{q['prompt']}"
        if q.get("sample"):
            body += f"\n\n```python\n{q['sample']}\n```"
        if q.get("choices"):
            body += "\n\n" + "\n\n".join(f"{chr(65+i)}. {choice}" for i, choice in enumerate(q["choices"]))
        body += ("\n\n先说说你打算从哪一步开始，再打开练习验证。" if "tests" in q
                 else "\n\n可直接回复答案试一试，正式成绩以练习页提交为准。")
        return _annotate(AgentResult(selected, body, context.quiz_provider, q["id"], 0,
                                     dict(mode="quiz", topic=subject)), context, selected)
    if selected == "teacher" and context.exercise:
        return _annotate(exercise_help(context), context, selected)
    fresh = bool(context.source)
    if selected == "reviewer" and not fresh:
        previous = next((m for m in reversed(context.history) if m.get("code")), None)
        if previous and (previous_guide(context.history).get("mode") == "debug" or
                         re.search("上面|刚才|这段|哪一行|怎么改|上一段", context.question)):
            context.source = previous["code"]
            context.findings, context.skills = analyze_source(context.source)
    evidence = ""
    if context.evaluation:
        measured = context.evaluation
        evidence = measured["feedback"] + " " + measured.get("detail", "")
        if measured.get("cases"):
            evidence += f" 通过 {sum(c['passed'] for c in measured['cases'])}/{len(measured['cases'])} 项。"
    response, provider, guide = guided_answer(
        context.question, context.source, context.findings, context.skills, context.level,
        context.history, context.profile, context.memory, role_prompt=ROLES[selected],
        evidence=evidence, learner=context.learner, debug=selected == "reviewer", fresh=fresh,
        mode=context.mode, retrieval=context.retrieved, skill_state=context.skill_state)
    if evidence:
        guide["evidence"] = evidence[:600]
        response = f"**实测结果**　{evidence}\n\n{response}"
    qid = context.exercise["id"] if context.exercise else ""
    hints = exercise_hint_level(context.history, qid) if qid else 0
    if qid:
        guide["topic"] = context.exercise["skill"]
        guide["subskill"] = exercise_skill(context.exercise, guide["topic"])
        if context.mode == "quick":
            hints = 4
    return _annotate(AgentResult(selected, response, provider, qid,
                                 hints, guide), context, selected)


def handoff(history, bank, goal):
    """A compact handoff, without verbatim messages, personal notes or code."""
    active = recent_exercise(history, bank)
    guide = dict(previous_guide(history))
    topics = conversation_topics(history, bank)
    subject = guide.get("topic") or next(iter(topics), "Python 基础")
    completed = "已讨论" + "、".join(topics[:3]) if topics else "已确定学习目标"
    if guide.get("checks"):
        completed += f"，当前小测已答对 {guide['checks']} 次"
    if active:
        guide.update(mode="quiz", topic=subject)
        completed += f"，当前题为「{active['title']}」，已用 {exercise_hint_level(history, active['id'])} 级提示"
        if guide.get("quiz_correct"):
            completed += "，聊天试答正确"
        todo = "打开练习，写下自己的解法并提交验证。"
    elif guide.get("mode") == "debug":
        todo = "重新贴出最小代码片段，说明预期与实际结果的差异。"
        guide = {"mode": "start", "topic": subject}
    elif guide.get("mode") == "concept":
        todo = pending_probe(guide)[0]
    else:
        todo = f"关于「{subject}」，你想用哪个例子继续讨论？"
    text = f"**学习目标**　{goal} · {subject}\n\n**已完成**　{completed}。\n\n**下一步**　{todo}"
    return text, dict(guide, resumed=True)


def restore_handoff(text, bank):
    """Match a pasted export against local prompts; never trust pasted marks or code."""
    pattern = (r"^\*\*学习目标\*\*\s*[^\n]+ · ([^\n]+)\s+"
               r"\*\*已完成\*\*\s*([^\n]+)\s+\*\*下一步\*\*\s*([^\n]+)$")
    match = re.fullmatch(pattern, text.strip())
    if not match:
        return None
    topic, completed, prompt = match.groups()
    topic = topic.strip()
    if task := re.search(r"当前题为「(.+?)」，已用 ([0-4]) 级提示", completed):
        q = next((q for q in bank.values() if q["title"] == task[1] and topic in q["skills"]), None)
        if q:
            reply = dispatch(context_from("继续练习", exercise=q), "question")
            return AgentResult("question", reply.response, "学习交接", q["id"], int(task[2]),
                               dict(mode="quiz", topic=topic, resumed=True))
    if topic not in PROBES:
        return None
    tracks = [topic, *{"列表": ["追加", "切片", "列表遍历"], "循环": ["while", "跳过循环", "累加"],
                       "字典": ["新增键", "字典读取"], "函数": ["函数参数"], "算法": ["二分"]}.get(topic, [])]
    for track in tracks:
        for step, smaller in ((0, False), (0, True), (1, False), (2, False)):
            if smaller and track not in SMALLER:
                continue
            guide = dict(mode="concept", topic=topic, track=track, step=step, smaller=smaller, resumed=True)
            probe = pending_probe(guide)[0]
            if probe == prompt:
                return AgentResult("teacher", probe, "学习交接", guide=guide)
    return AgentResult("teacher", f"关于「{topic}」，你想从哪个例子继续？", "学习交接",
                       guide=dict(mode="start", topic=topic, resumed=True))


def review_code(question: str, source: str, evaluation: dict[str, Any], findings=None,
                skills=None, level: int = 2, history=None, profile: str = "", memory: str = "", mode="guided"):
    """Explain code using measured results. The model is never the source of test facts."""
    context = context_from(question, source, findings, skills, level, history, profile, memory,
                           evaluation=evaluation, mode=mode)
    return dispatch(context, "reviewer")


def teach(question: str, source: str, findings: list[str], skills: list[str], level: int,
          history: str = "", profile: str = "", memory: str = ""):
    context = context_from(question, source, findings, skills, level, history, profile, memory)
    result = dispatch(context)
    return (result.response, result.provider), result.role
