"""Selection and grading for complete, non-duplicated practice sheets."""
import random
from collections import Counter

from .questions import matches
from .quiz import hints_for
from .sandbox import evaluate
from .skill_graph import exercise_skill

OUTPUT = "读代码选输出"
MIXED = "综合练习"
PROGRAM = "编程实战"
SINGLE = "单题精练"


def candidates(bank, mode, topic=None, category=None):
    return [q for q in bank.values()
            if (not topic or topic in q["skills"])
            and (not category or category == q["category"])
            and (q["id"].startswith("output_") if mode == OUTPUT else
                 ("tests" in q) == (mode == PROGRAM))]


def choose(pool, size, target, history=(), previous=(), due=(), weak=(), seed=None):
    """Prefer fresh questions, then weak skills and a spread of topics and formats."""
    attempts = Counter(row["exercise_id"] for row in history)
    previous, due, weak = set(previous), set(due), set(weak)
    todo = {q["id"]: q for q in pool}
    topics, skills, kinds = Counter(), Counter(), Counter()
    rng = random.Random(seed)
    tie = {key: rng.random() for key in todo}
    result = []

    def rank(key):
        q = todo[key]
        topic = q["skill"]
        sub = exercise_skill(q, topic)
        kind = "output" if key.startswith("output_") else q["kind"]
        return (key in previous, key not in due, bool(attempts[key]), abs(q["level"] - target),
                topics[topic], kinds[kind], skills[topic, sub],
                topic not in weak, attempts[key], tie[key])

    while todo and len(result) < size:
        key = min(todo, key=rank)
        q = todo.pop(key)
        topic = q["skill"]
        topics[topic] += 1
        skills[topic, exercise_skill(q, topic)] += 1
        kinds["output" if key.startswith("output_") else q["kind"]] += 1
        result.append(key)
    return result


def score_concept(q, value):
    passed = matches(q, value)
    return {"passed": passed, "score": 100 if passed else 0, "error": "概念题答案不匹配",
            "feedback": hints_for(q)[1] if not passed else "回答正确。" + q["explanation"],
            "detail": "", "dimensions": {"功能正确性": 100 if passed else 0}}


def answered(q, value):
    if isinstance(value, str):
        return bool(value.strip()) and value.strip() != q.get("starter", "").strip()
    return bool(value)


def grade_sheet(store, cards, answers, elapsed, *, ticket=None, progress=None, cache=None):
    """Evaluate all before persisting anything, including when Docker is unavailable."""
    if not cards:
        raise ValueError("题组为空，请重新选题。")
    if len({q["id"] for q in cards}) != len(cards):
        raise ValueError("题组包含重复题目，请重新选题。")
    missing = [str(i) for i, q in enumerate(cards, 1) if not answered(q, answers.get(q["id"]))]
    if missing:
        raise ValueError("请先完成第 " + "、".join(missing) + " 题，已填写的答案会保留。")
    if ticket:
        items = [(q["id"], answers[q["id"]]) for q in cards]
        prior = store.receipt(ticket, store.fingerprint(
            [(key, ";".join(value) if isinstance(value, list) else value) for key, value in items]))
        if prior is not None:
            return prior
    seconds, extra = divmod(max(0, int(elapsed)), len(cards))
    entries = []
    depths = store.hint_depths()
    for i, q in enumerate(cards):
        value = answers[q["id"]]
        if progress:
            progress(i + 1, len(cards))
        if "tests" in q:
            version = store.fingerprint([q, value]) if cache is not None else None
            if cache is not None and cache.get(q["id"], (None,))[0] == version:
                result = cache[q["id"]][1]
            else:
                result = evaluate(q, value)
                if cache is not None and result.get("cases"):
                    cache[q["id"]] = (version, result)
        else:
            result = score_concept(q, value)
        if isinstance(value, list):
            value = ";".join(value)
        entries.append((q, value, result, depths.get(q["id"], 0), seconds + int(i < extra)))
    return store.submit_group(entries, ticket=ticket)
