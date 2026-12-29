"""Trace a small Python script inside the same isolated Docker environment as practice."""
import json

from .sandbox import DockerSandbox, SandboxUnavailable

# This program is sent to Docker as text. Only structured, size-limited rows
# and exception metadata leave the container. It never receives any tests.
_WORKER = r'''
import contextlib, io, json, sys

events = []
error = ""
error_line = 0
truncated = False
size = 0
omitted = False

def number(x):
    return type(x) in (int, float) and -999999 <= x <= 999999

def numeric(frame):
    global omitted
    recorded = {}
    for name, value in frame.f_locals.items():
        if type(name) is not str or name.startswith("__"):
            continue
        if type(value) in (tuple, list):
            if not all(number(x) for x in value[:16]):
                omitted = True
                continue
            if len(value) > 16:
                omitted = True
            value = list(value[:16])
        elif not number(value):
            if type(value) in (int, float):
                omitted = True
            continue
        if len(recorded) == 8 or len(name) > 40:
            omitted = True
            continue
        recorded[name] = value
    return recorded

def short(value, depth=0):
    if type(value) in (int, float, bool, str, type(None)):
        if isinstance(value, str):
            return repr(value[:40])[:52]
        if isinstance(value, int) and value.bit_length() > 160:
            return "<大整数>"
        return repr(value)
    if depth == 0 and type(value) in (list, tuple, dict):
        if type(value) is dict:
            from itertools import islice
            pieces = [short(k, 1) + ": " + short(v, 1) for k,v in islice(value.items(), 4)]
            brackets = "{}"
        else:
            pieces = [short(v, 1) for v in value[:4]]
            brackets = "[]" if type(value) is list else "()"
        return (brackets[0] + ", ".join(pieces) + ("…" if len(value)>4 else "") + brackets[1])[:65]
    return "<" + type(value).__name__[:20] + ">"

def trace(frame, event, arg):
    global truncated, size
    if frame.f_code.co_filename != "student.py":
        return None
    if len(events) >= (120 if VISUAL else 40):
        truncated = True
        sys.settrace(None)
        return None
    if event in ("line", "return", "exception"):
        if VISUAL:
            row = [frame.f_lineno, event, frame.f_code.co_name[:40], numeric(frame)]
            size += len(json.dumps(row, ensure_ascii=False).encode("utf-8")) + 2
            if size > 52000:
                truncated = True
                sys.settrace(None)
                return None
            events.append(row)
            return trace
        values = []
        for k,v in frame.f_locals.items():
            if isinstance(k, str) and not k.startswith("__"):
                values.append(k[:18] + "=" + short(v))
            if len(values) >= 6:
                break
        events.append([frame.f_lineno, event, frame.f_code.co_name[:40], "  ".join(values)[:200]])
    return trace

class Sink:
    def write(self, s):
        return len(s)
    def flush(self):
        pass

try:
    with contextlib.redirect_stdout(Sink()), contextlib.redirect_stderr(Sink()):
        code = compile(SOURCE, "student.py", "exec")
        sys.settrace(trace)
        exec(code, {"__name__": "__main__"})
except BaseException as exc:
    error = type(exc).__name__[:50]
    error_line = getattr(exc, "lineno", 0)
    tb = exc.__traceback__
    while tb:
        if tb.tb_frame.f_code.co_filename == "student.py":
            error_line = tb.tb_lineno
        tb = tb.tb_next
finally:
    sys.settrace(None)
print(json.dumps(dict(events=events, error=error, line=error_line, truncated=truncated, omitted=omitted), ensure_ascii=False))
'''


def _checked_variables(values):
    if type(values) is not dict or len(values) > 8:
        raise ValueError()
    for name, value in values.items():
        items = value if type(value) is list else [value]
        if (not name.isidentifier() or len(name) > 40 or len(items) > 16 or
                any(type(x) not in (int, float) or not -999999 <= x <= 999999 for x in items)):
            raise ValueError()
    return values


def trace_variables(source, stdin="", sandbox=None, *, visual=False):
    if not source.strip():
        raise ValueError("请先写入要追踪的代码。")
    if visual and (len(source) > 16000 or len(source.splitlines()) > 500):
        raise ValueError("请把可视化代码缩短至 500 行、16000 字以内。")
    payload = f"VISUAL = {bool(visual)}\nSOURCE = {source!r}\n" + _WORKER
    result = (sandbox or DockerSandbox()).run(payload, stdin)
    if result.returncode:
        raise SandboxUnavailable("追踪未正常结束，请检查循环、内存和运行时间。")
    try:
        data = json.loads(result.stdout)
        if not isinstance(data, dict) or not isinstance(data["events"], list) or len(data["events"]) > (120 if visual else 40):
            raise ValueError()
        if not (isinstance(data["error"], str) and len(data["error"]) <= 50 and
                type(data["line"]) is int and type(data["truncated"]) is bool):
            raise ValueError()
        stages = {"line": "执行前", "return": "离开作用域", "exception": "异常"}
        rows = []
        lines = source.splitlines()
        for index, (number, event, scope, values) in enumerate(data["events"], 1):
            if (type(number) is not int or not 0 <= number <= len(lines)
                    or not isinstance(scope, str) or (not visual and not isinstance(values, str))):
                raise ValueError()
            if visual:
                if event not in stages or number == 0:
                    raise ValueError()
                action = {"line": "执行前", "return": "离开作用域", "exception": "出现异常"}[event]
                rows.append(dict(line=number, text=f"第 {number} 行 / {action}",
                                 scope=scope[:40], variables=_checked_variables(values)))
                continue
            rows.append({"步骤": index, "行号": number, "时点": stages[event],
                         "作用域": scope[:40], "代码": lines[number-1][:120] if number else "",
                         "局部变量": values[:200]})
        if visual:
            return dict(title="代码追踪", frames=rows, error=data["error"], line=data["line"],
                        source=source, truncated=data["truncated"], omitted=bool(data.get("omitted")),
                        note="当前行执行前的局部变量", legend="当前值")
        return dict(rows=rows, error=data["error"], line=data["line"], truncated=data["truncated"])
    except (ValueError, TypeError, KeyError, RecursionError):
        raise SandboxUnavailable("未收到有效的变量追踪记录，请检查程序后重试。") from None
