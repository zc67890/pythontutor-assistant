"""Adaptive quiz selection, ungraded chat attempts and non-solution hints."""

from __future__ import annotations

import re

from .hints import build_hints
from .questions import BANK, matches
from .skill_graph import exercise_skill


def hints_for(q):
    if q["id"] in BANK:
        return BANK[q["id"]]["hints"]
    return build_hints(q)


HARDER = re.compile("难一|更难|提高难度|进阶|挑战")
EASIER = re.compile("简单|容易|降低|基础|入门")


def related_questions(bank, current):
    main = current["skill"]
    name = exercise_skill(current, main)
    code = "tests" in current
    def rank(q):
        return (q["skill"] != main, exercise_skill(q, q["skill"]) != name,
                ("tests" in q) != code, abs(q["level"]-current["level"]))
    options = [q for q in bank.values() if q["id"] != current["id"]
               and set(current["skills"]).intersection(q["skills"])]
    ordered = sorted(options, key=rank)
    selected = ordered[:3]
    if code and not any("tests" in q for q in selected):
        alternative = next((q for q in ordered[3:] if "tests" in q and q["skill"] == main), None)
        if alternative:
            selected[-1] = alternative
    return selected


def select_quiz(bank, history, topic, profile_level, mastery, text, active=None, target=None):
    preferred = next((m["current_level"] for m in mastery if m["topic"] == topic), None)
    base = preferred or max(1, min(3, profile_level - 1))
    if target and target["topic"] == topic:
        if target["next_action"] == "guided_practice":
            base = max(1, base - 1)
        elif target["level"] >= 4:
            base = min(3, base + 1)
    prev = history[-1].get("guide", {}) if history else {}
    if active and (not topic or topic in active["skills"]):
        if re.search("难一|更难|提高难度|进阶|挑战", text) or prev.get("quiz_correct") is True:
            base = min(3, active["level"] + 1)
        if re.search("简单|容易|降低|基础|入门", text) or (prev.get("quiz_correct") is False and "难" not in text):
            base = max(1, active["level"] - 1)
    elif re.search("简单|入门|基础", text):
        base = 1
    elif re.search("难一|更难|提高难度|进阶|挑战", text):
        base = min(3, base + 1)
    pool = [q for q in bank.values() if not topic or topic in q["skills"]]
    if re.search("编程题|写代码|实践题", text):
        pool = [q for q in pool if "tests" in q]
    if active and (not topic or topic in active["skills"]):
        if HARDER.search(text):
            pool = [q for q in pool if q["level"] > active["level"] and q["skill"] == active["skill"]]
        elif EASIER.search(text):
            pool = [q for q in pool if q["level"] < active["level"] and q["skill"] == active["skill"]]
    if not pool:
        return None
    recent = [m.get("exercise_id") for m in history[-16:]]
    if active and len(pool) > 1:
        pool = [q for q in pool if q["id"] != active["id"]]
    if target and target["topic"] == topic and not re.search("更难|难一|简单|容易|提高难度", text):
        matching = [q for q in pool if q["skill"] == topic and exercise_skill(q, topic) == target["subskill"]]
        fresh = [q for q in matching if "exercise:" + q["id"] not in target["seen_checks"]]
        pool = fresh or matching or pool
    if active and (HARDER.search(text) or EASIER.search(text)):
        same = [q for q in pool if q["skill"] == active["skill"] and
                exercise_skill(q, q["skill"]) == exercise_skill(active, active["skill"])]
        pool = same or pool
    return min(pool, key=lambda q: (abs(q["level"] - base), q["id"] in recent,
                                    q["skill"] != topic, recent.count(q["id"]), q["level"]))


def chat_attempt(q, text):
    """Grade exact, short practice answers only. Official results require submission."""
    if "tests" in q:
        return None
    raw = re.sub(r"^(?:我选|我猜|我觉得|答案是|应该是|选|是)\s*", "", text.strip().rstrip("。")).strip("` ")
    choices = q.get("choices", [])
    if choices and re.fullmatch(r"[A-Ja-j、,，\s]+", raw) and raw not in choices:
        indices = [ord(v) - 65 for v in raw.upper() if v.isalpha()]
        if indices and max(indices) < len(choices):
            raw = ";".join(choices[i] for i in indices)
    if q["kind"] == "多选题":
        values = re.split(r"[;；、，]", raw)
        return matches(q, values) if all(v in choices for v in values) else None
    if q["kind"] == "判断题":
        raw = {"对": "正确", "错": "错误"}.get(raw, raw)
    if choices and raw not in choices:
        return None
    if not choices and (len(raw) > 40 or re.search(r"[？?]|怎么|为什么|思路|继续|解释", raw)):
        return None
    return matches(q, raw)
