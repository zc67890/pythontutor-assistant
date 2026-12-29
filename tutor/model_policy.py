"""Per-request model preferences and content-free session counters."""
from contextlib import contextmanager
from contextvars import ContextVar
import os

_policy = ContextVar("model_policy", default=(False, None))


@contextmanager
def model_scope(local_only, metrics):
    token = _policy.set((local_only, metrics))
    try:
        yield
    finally:
        _policy.reset(token)


def model_key():
    local, _ = _policy.get()
    return "" if local else os.getenv("OPENAI_API_KEY", "").strip()


def completion(client, **options):
    local, metrics = _policy.get()
    if local:
        raise RuntimeError("当前档案已启用仅在本机辅导。")
    if metrics is None:
        return client.chat.completions.create(**options)
    metrics["calls"] = metrics.get("calls", 0) + 1
    try:
        response = client.chat.completions.create(**options)
    except Exception:
        metrics["errors"] = metrics.get("errors", 0) + 1
        raise
    count = getattr(getattr(response, "usage", None), "total_tokens", None)
    if isinstance(count, int):
        metrics["tokens"] = metrics.get("tokens", 0) + count
    else:
        metrics["unknown"] = metrics.get("unknown", 0) + 1
    return response
