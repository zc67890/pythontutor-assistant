"""Standalone invocation worker. Only Docker runs the appended run_batch call.

The host shares the data encoder, never the worker's student namespace.
No expected values, reference solution, assertions or scoring logic belong here.
"""
from __future__ import annotations

import contextlib
import json
import traceback


def wire(value, depth=0):
    """Use explicit container tags. JSON alone loses tuples and integer keys."""
    if depth > 30:
        raise ValueError("nested value")
    kind = type(value)
    if kind in (str, int, float, bool, type(None)):
        return value
    if kind in (list, tuple):
        return [kind.__name__, [wire(v, depth + 1) for v in value]]
    if kind is dict:
        pairs = [[wire(k, depth + 1), wire(v, depth + 1)] for k, v in value.items()]
        return ["dict", sorted(pairs, key=lambda pair: json.dumps(pair[0]))]
    raise TypeError("unsupported value")


class Sink:
    """Do not echo learner prints containing private inputs to the UI."""

    def write(self, text):
        return len(text)

    def flush(self):
        pass


def failure(exc):
    frames = traceback.extract_tb(exc.__traceback__)
    line = next((f.lineno for f in reversed(frames) if f.filename == "<student>"), None)
    if isinstance(exc, SyntaxError) and exc.filename == "<student>":
        line = exc.lineno
    return {"error": type(exc).__name__, "line": line}


def run_batch(source, operations):
    results = []
    namespace = {"__name__": "__main__"}
    with contextlib.redirect_stdout(Sink()), contextlib.redirect_stderr(Sink()):
        try:
            exec(compile(source, "<student>", "exec", dont_inherit=True), namespace)
        except BaseException as exc:
            results = [{"load": failure(exc)}]
        else:
            for setup, expression in operations:
                try:
                    if setup:
                        exec(compile(setup, "<setup>", "exec"), namespace)
                    output = eval(compile(expression, "<invoke>", "eval"), namespace)
                    payload = {"value": wire(output)}
                    if len(json.dumps(payload, allow_nan=False)) > 6000:
                        raise ValueError("result too large")
                    results.append(payload)
                except BaseException as exc:
                    results.append(failure(exc))
    print(json.dumps(results, allow_nan=False, separators=(",", ":")))
