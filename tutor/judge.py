"""Parse a limited case format, then compare untrusted JSON with private answers.

The host only inspects syntax and literals. It never imports submitted programs
or executes model-supplied Python. Curated fixtures are sent only to Docker.
"""
from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from pathlib import Path

from .questions import BANK
from .runner import wire

WORKER = Path(__file__).with_name("runner.py").read_text(encoding="utf-8")
ERROR_NAMES = {"SyntaxError", "IndentationError", "TabError", "NameError", "AttributeError",
               "IndexError", "TypeError", "ValueError", "KeyError", "ZeroDivisionError",
               "AssertionError", "MemoryError", "RecursionError", "OverflowError",
               "FileNotFoundError", "PermissionError", "EOFError", "SystemExit",
               "UnboundLocalError", "ModuleNotFoundError", "RuntimeError", "StopIteration"}


class CaseFormatError(ValueError):
    pass


@dataclass(frozen=True)
class Check:
    group: str
    index: int
    setup: str
    invocation: str
    expected: object
    exception: str = ""


def _parse_cases(question):
    # Only the original, unchanged in-memory tasks can use stateful fixtures.
    bank_item = BANK.get(question.get("id"))
    trusted = bank_item is not None and all(
        question.get(k) == bank_item.get(k) for k in ("tests", "sample"))
    function = None
    if not trusted:
        starter = ast.parse(question["starter"]).body
        if (len(starter) != 1 or not isinstance(starter[0], ast.FunctionDef)
                or len(starter[0].body) != 1 or not isinstance(starter[0].body[0], ast.Pass)):
            raise CaseFormatError("起始代码应定义一个函数，函数体仅保留 pass。")
        function = starter[0].name
        if not any(isinstance(n, ast.FunctionDef) and n.name == function
                   for n in ast.parse(question["solution"]).body):
            raise CaseFormatError("参考实现与起始函数名不一致。")

    checks = []
    inputs = set()
    for group, key in (("公开样例", "sample"), ("隐藏测试", "tests")):
        body = question[key]
        if not isinstance(body, str) or not body.strip() or len(body) > 12000:
            raise CaseFormatError(f"{group}内容为空或长度超限。")
        nodes = ast.parse(body).body
        setup = []
        count = 0
        for node in nodes:
            exception = ""
            if isinstance(node, ast.Assert):
                test = node.test
                if not (isinstance(test, ast.Compare) and len(test.ops) == 1
                        and isinstance(test.ops[0], (ast.Eq, ast.Is)) and node.msg is None):
                    raise CaseFormatError("断言应使用函数调用与预期值作比较。")
                left = test.left
                expected = ast.literal_eval(test.comparators[0])
                if isinstance(test.ops[0], ast.Is) and expected is not None and type(expected) is not bool:
                    raise CaseFormatError("is 仅用于布尔值或 None。")
                expected = wire(expected)
                json.dumps(expected, allow_nan=False)
            elif (trusted and isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Name) and node.value.func.id == "raises"):
                name, left = node.value.args
                exception = name.id
                expected = None
            elif trusted and isinstance(node, (ast.ImportFrom, ast.Assign, ast.Expr)):
                setup.append(ast.unparse(node))
                continue
            else:
                raise CaseFormatError("生成题只接受直接调用函数的 assert 语句。")

            if not trusted:
                if not (isinstance(left, ast.Call) and isinstance(left.func, ast.Name)
                        and left.func.id == function and left.args and not left.keywords):
                    raise CaseFormatError("每个测试必须直接调用指定函数并传入字面量参数。")
                args = [wire(ast.literal_eval(arg)) for arg in left.args]
                signature = json.dumps(args, allow_nan=False)
                if signature in inputs:
                    raise CaseFormatError("公开和隐藏测试必须包含不同输入。")
                inputs.add(signature)
            count += 1
            checks.append(Check(group, count, "\n".join(setup), ast.unparse(left), expected, exception))
            setup.clear()
        if setup or not 1 <= count <= 16:
            raise CaseFormatError(f"{group}需要 1 至 16 个有效测试。")
    return checks


def parse_cases(question):
    try:
        return _parse_cases(question)
    except CaseFormatError:
        raise
    except (TypeError, ValueError, SyntaxError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise CaseFormatError("用例格式不受支持，请检查样例和测试数据。") from exc


def worker_source(source, checks):
    operations = [(case.setup, case.invocation) for case in checks]
    return WORKER + f"\nrun_batch({source!r}, {operations!r})\n"


def _same(a, b):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if type(a) is bool or type(b) is bool:
        return a is b
    return a == b


def _error(record, lines):
    if not isinstance(record, dict) or set(record) != {"error", "line"}:
        raise ValueError("invalid error")
    error = record["error"]
    if not isinstance(error, str) or not error:
        raise ValueError("invalid name")
    line = record["line"]
    if type(line) is not int or not 1 <= line <= lines + 1:
        line = None
    return error if error in ERROR_NAMES else "RuntimeError", line


def compare(checks, output, lines):
    """Accept values or exceptions only. Never accept a claimed verdict."""
    records = json.loads(output)
    if not isinstance(records, list):
        raise ValueError("invalid batch")
    if len(records) == 1 and isinstance(records[0], dict) and set(records[0]) == {"load"}:
        error, line = _error(records[0]["load"], lines)
        return [{"group": "加载", "passed": False, "error": error, "line": line}]
    if len(records) != len(checks):
        raise ValueError("incomplete batch")
    results = []
    for case, record in zip(checks, records):
        if isinstance(record, dict) and set(record) == {"value"}:
            passed = not case.exception and _same(case.expected, record["value"])
            error, line = "AssertionError", None
        else:
            error, line = _error(record, lines)
            passed = bool(case.exception) and error == case.exception
        result = {"group": case.group, "case": case.index, "passed": passed}
        if not passed:
            result.update(error=error, line=line)
        results.append(result)
    return results
