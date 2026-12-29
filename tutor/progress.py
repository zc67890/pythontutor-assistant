"""Recompute primary topic evidence without modifying submission history."""
from collections import defaultdict
from datetime import date
from .skill_graph import exercise_skill, GRAPH


def summarize(rows, bank, details=False):
    topics = defaultdict(list)
    for row in rows:
        q = bank.get(row["exercise_id"])
        if q and q["skill"] in GRAPH:
            topics[q["skill"]].append((row, q))
    for topic, items in topics.items():
        independent, helped, reviewed, unresolved, seen = set(), set(), set(), set(), set()
        first_pass = {}
        right = wrong = total = 0
        difficulty = 1
        for r, q in items:
            key = (exercise_skill(q, topic), q["id"])
            if r["passed"]:
                total += 1
                wrong = 0
                unresolved.discard(key)
                if r["hints"]:
                    helped.add(key)
                    right = 0
                else:
                    if key not in seen:
                        right += 1
                        if right % 2 == 0:
                            difficulty = min(3, difficulty + 1)
                        seen.add(key)
                    independent.add(key)
                    if r["review"] or first_pass.setdefault(key, r["day"]) < r["day"]:
                        reviewed.add(key)
            else:
                right = 0
                wrong += 1
                if wrong % 2 == 0:
                    difficulty = max(1, difficulty - 1)
                unresolved.add(key)
                first_pass.pop(key, None)
                independent.discard(key)
                helped.discard(key)
                reviewed.discard(key)
        points = covered = 0
        breakdown = []
        for name in GRAPH[topic]:
            checks = {k for k in independent if k[0] == name}
            score = 0
            if checks:
                covered += 1
                score = 60 + 25 * (len(checks) >= 2) + 15 * bool(checks & reviewed)
            elif any(k[0] == name for k in helped):
                score = 25
            points += score
            if details:
                breakdown.append(dict(name=name, score=score, passed=sorted(k[1] for k in checks),
                                      reviewed=bool(checks & reviewed),
                                      errors=sorted(k[1] for k in unresolved if k[0] == name)))
        result = dict(topic=topic, score=round(points / len(GRAPH[topic]), 1), attempts=len(items),
                   correct=total, last_day=items[-1][0]["day"], current_level=difficulty,
                   streak_correct=right, streak_wrong=wrong, covered=covered,
                   unique_passes=len(independent), unresolved=len(unresolved))
        if details:
            result["details"] = breakdown
        yield result


def next_practice(topic, detail, bank, history, hinted):
    """Offer one concrete next step without treating same-day repetition as review."""
    passed = detail["passed"]
    if detail["errors"]:
        return "纠正上次错误", detail["errors"][0]
    if len(passed) < 2:
        pool = [q for q in bank.values() if q["skill"] == topic and q["id"] not in passed
                and exercise_skill(q, topic) == detail["name"]]
        if pool:
            q = min(pool, key=lambda q: (q["id"] in hinted, q["level"]))
            return ("换题验证" if passed else "独立练习"), q["id"]
    if passed and not detail["reviewed"]:
        today = date.today().isoformat()
        for r in history:
            if r["exercise_id"] in passed and r["exercise_id"] not in hinted and r["day"] < today and r["passed"] and not r["hints"]:
                return "跨日复习", r["exercise_id"]
        return "明天再独立复习", None
    return "已完成验证" if detail["score"] == 100 else "暂无新题", None
