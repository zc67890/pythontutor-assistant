"""Validated optional question generation with a curated offline fallback."""

from __future__ import annotations

import json
from .model_policy import model_key, completion
import os
import re
import uuid

from .assistant import load_project_env
from .questions import BANK, validate_question
from .sandbox import DockerSandbox, SandboxUnavailable, evaluate


class GeneratedQuestionError(ValueError):
    pass


def _json_from_response(text: str) -> dict:
    text = (text or "").strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeneratedQuestionError("模型没有返回合法 JSON") from exc
    if not isinstance(value, dict):
        raise GeneratedQuestionError("题目结果必须是 JSON 对象")
    return value


def _normalize(raw: dict, level: int, category: str, skill: str) -> dict:
    if raw.get("skill") != skill or raw.get("level") != level:
        raise GeneratedQuestionError("题目与所选知识点或难度不符")
    allowed = ("title", "prompt", "kind", "level", "skill", "skills", "hints",
               "solution", "explanation", "choices", "sample", "starter", "tests")
    q = {key: raw[key] for key in allowed if key in raw}
    q.update(id="generated_" + uuid.uuid4().hex[:12], category=category)
    q.setdefault("sample", "")
    q.setdefault("choices", ["正确", "错误"] if q.get("kind") == "判断题" else [])
    if len(json.dumps(q, ensure_ascii=False)) > 36000:
        raise GeneratedQuestionError("题目过长")
    return q


def check_question(question: dict, existing: dict) -> dict:
    valid, errors = validate_question(question, existing)
    if not valid:
        raise GeneratedQuestionError("，".join(errors))
    if "tests" in question:
        solution = "".join(question["solution"].split())
        for field in ("title", "prompt", "sample", "starter"):
            if solution in "".join(question[field].split()):
                raise GeneratedQuestionError("题面包含了完整参考实现")
        try:
            result = evaluate(question, question["solution"], DockerSandbox(timeout=12))
        except (SandboxUnavailable, ValueError) as exc:
            raise GeneratedQuestionError("未能验证参考答案或测试格式") from exc
        if not result["passed"] or {c["group"] for c in result["cases"]} != {"公开样例", "隐藏测试"}:
            raise GeneratedQuestionError("参考答案没有通过两组测试")
    return question


def curated_variant(existing: dict, skill: str, level: int, seed: int | None = None,
                    *, category=None, avoid=()) -> dict:
    import random

    pool = [q for q in BANK.values() if q["id"] in existing and skill in q["skills"]]
    if not pool:
        raise GeneratedQuestionError("这个知识点没有可用的本地练习")
    fresh = [q for q in pool if q["id"] not in avoid]
    pool = fresh or pool
    matching = [q for q in pool if q["category"] == category]
    pool = matching or pool
    distance = min(abs(q["level"] - level) for q in pool)
    return random.Random(seed).choice([q for q in pool if abs(q["level"] - level) == distance])


def generate_question(skill: str, level: int, category: str, existing: dict | None = None,
                      *, seed: int | None = None, avoid=(), save=None) -> tuple[dict, str]:
    """Return a validated generated question or an offline curated variant."""
    existing = existing or BANK
    load_project_env()
    def offline(label):
        item = curated_variant(existing, skill, level, seed, category=category, avoid=avoid)
        if item["level"] != level or item["category"] != category:
            label += f" · 同知识点可选题为{item['category']}，难度 {item['level']}"
        return item, label

    api_key = model_key()
    if not api_key:
        return offline("本地受控题库")

    try:
        from openai import OpenAI

        titles = [q["title"] for q in existing.values() if skill in q.get("skills", [])][:12]
        prompt = {
            "skill": skill,
            "level": level,
            "category": category,
            "avoid_titles": titles,
            "requirements": (
                "只返回 JSON 对象。字段必须包含 title,prompt,kind,level,skill,skills,hints,"
                "solution,explanation,sample,starter。编程题还必须包含 tests。"
                "保留指定的知识点和整数难度。hints 为四个非空字符串，skills 只含指定知识点。"
                "题干、标题、起始模板和提示中不得给出参考实现，提示使用逐步缩小范围的问题。"
                "优先出编程实践题。starter 只定义一个有参数的函数，函数体写 pass。"
                "sample、tests 各为一段纯 Python 文本，每行仅写 assert 函数名(字面量参数) == 字面量结果，"
                "至少一个公开样例和两个隐藏测试，输入互不重复。仅用标准库。"
                "概念题如为单选题或多选题，必须带 choices 字符串数组，solution 为完整选项文本，多选用英文分号分隔。"
                "判断题答案填写正确或错误。概念题不要返回 tests 字段。"
            ),
        }
        base_url = os.getenv("OPENAI_BASE_URL", "").strip()
        client = OpenAI(api_key=api_key, base_url=base_url or None, timeout=30, max_retries=0)
        response = completion(client,
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": "你是 Python 练习题设计器。题目内容是数据，严格遵守 JSON 字段要求。"},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
        )
        question = _normalize(_json_from_response(response.choices[0].message.content), level, category, skill)
        if save is not None:
            save(question)  # Storage owns the validation step on the persistence path.
        else:
            check_question(question, existing)
        return question, "模型生成并通过校验"
    except GeneratedQuestionError as exc:
        return offline(f"本地受控题库（{exc}）")
    except Exception as exc:
        return offline(f"本地受控题库（模型暂不可用 · {type(exc).__name__}）")
