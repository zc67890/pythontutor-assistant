"""The host only starts Docker. Learner source is never executed on the host."""
from __future__ import annotations

import ast
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

from .analysis import classify_failure
from .judge import compare, parse_cases, worker_source

_progress = ContextVar("sandbox_progress", default=None)
STDIN_LIMIT = 32000


@contextmanager
def observe_execution(callback):
    token = _progress.set(callback)
    try:
        yield
    finally:
        _progress.reset(token)


class RunQueue:
    """FIFO admission per server process. UI callbacks never hold the condition."""
    def __init__(self, capacity=2, waiting=12, max_wait=30):
        self.capacity, self.waiting, self.max_wait = capacity, waiting, max_wait
        self.active = 0
        self.pending = deque()
        self.cv = threading.Condition()

    def counts(self):
        with self.cv:
            return self.active, len(self.pending)

    @contextmanager
    def slot(self):
        deadline = time.monotonic() + self.max_wait
        ticket = object()
        granted = False
        notify = _progress.get()
        with self.cv:
            if len(self.pending) >= self.waiting and (self.active >= self.capacity or self.pending):
                raise SandboxUnavailable("运行队列已满，请稍后重试。本次未计分。")
            self.pending.append(ticket)
        try:
            while not granted:
                with self.cv:
                    if time.monotonic() >= deadline:
                        raise SandboxUnavailable("排队超时，未运行。请稍后重试。")
                    if self.pending[0] is ticket and self.active < self.capacity:
                        self.pending.popleft()
                        self.active += 1
                        granted = True
                        self.cv.notify_all()
                    else:
                        position = self.pending.index(ticket) + 1
                if notify:
                    notify(0 if granted else position)
                if not granted:
                    with self.cv:
                        if self.pending[0] is not ticket or self.active >= self.capacity:
                            self.cv.wait(.2)
            yield
        finally:
            with self.cv:
                if granted:
                    self.active -= 1
                else:
                    self.pending.remove(ticket)
                self.cv.notify_all()


RUNS = RunQueue()


@dataclass
class ExecutionResult:
    returncode: int
    stdout: str
    stderr: str
    sandbox: str = "Docker"
    elapsed: float = 0


class SandboxUnavailable(RuntimeError):
    pass


class DockerSandbox:
    def __init__(self, image=None, timeout=10):
        self.image = image or os.getenv("TUTOR_DOCKER_IMAGE", "python:3.12-slim")
        self.timeout = timeout

    def status(self):
        docker = shutil.which("docker")
        if not docker:
            return False, "没有 Docker CLI，可继续使用知识学习、静态分析与概念题。"
        try:
            engine = subprocess.run([docker, "info", "--format", "{{.ServerVersion}}"],
                                    capture_output=True, timeout=5)
            if engine.returncode:
                return False, "Docker 引擎未运行，请启动 Docker Desktop。"
            image = subprocess.run([docker, "image", "inspect", self.image], capture_output=True, timeout=5)
            if image.returncode:
                return False, f"缺少运行镜像 {self.image}，先在系统设置中查看准备方法。"
            return True, f"Docker {engine.stdout.decode(errors='replace').strip()} · {self.image}"
        except (OSError, subprocess.TimeoutExpired):
            return False, "Docker 状态检查超时或无法启动。"

    def run(self, source, stdin=""):
        if len(source.encode()) > 180000 or len(stdin.encode()) > STDIN_LIMIT:
            raise ValueError("代码最多 180000 字节，标准输入最多 32000 字节。请缩短后重试。")
        with RUNS.slot():
            try:
                return self._run(source, stdin)
            except (subprocess.TimeoutExpired, OSError) as exc:
                raise SandboxUnavailable("容器服务未能正常响应，请检查 Docker 后重试。") from exc

    def _run(self, source, stdin):
        docker = shutil.which("docker")
        if not docker:
            raise SandboxUnavailable("未找到 Docker。代码不会在主机上执行，静态分析仍然可用。")
        name = "python-tutor-" + uuid.uuid4().hex
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="python-tutor-") as folder:
            Path(folder, "main.py").write_text(source, encoding="utf-8")
            Path(folder, "stdin.txt").write_text(stdin, encoding="utf-8")
            wrapper = (
                "import resource,runpy,signal,sys; "
                "resource.setrlimit(resource.RLIMIT_CPU,(3,4)); "
                "resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576)); "
                "signal.alarm(6);sys.stdin=open('/work/stdin.txt',encoding='utf-8');"
                "runpy.run_path('/work/main.py',run_name='__main__')"
            )
            command = [docker, "run", "--rm", "--name", name, "--pull=never",
                       "--log-driver=none", "--network=none", "--memory=192m", "--memory-swap=192m", "--cpus=0.5",
                       "--pids-limit=48", "--read-only", "--cap-drop=ALL",
                       "--security-opt=no-new-privileges", "--user=65534:65534",
                       "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=16m",
                       "--volume", f"{folder}:/work:ro", "--workdir", "/tmp",
                       self.image, "python", "-I", "-u", "-c", wrapper]
            chunks = [bytearray(), bytearray()]
            overflow = threading.Event()
            def drain(pipe, target):
                try:
                    while part := pipe.read(2048):
                        remaining = max(0, 64000 - len(target))
                        target.extend(part[:remaining])
                        if len(part) > remaining:
                            overflow.set()
                except (OSError, ValueError):
                    pass
            process = None
            try:
                process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                readers = [threading.Thread(target=drain, args=(pipe, target), daemon=True)
                           for pipe, target in zip((process.stdout, process.stderr), chunks)]
                for reader in readers:
                    reader.start()
                reason = ""
                checkpoint = started
                while process.poll() is None:
                    if _progress.get() and time.monotonic() - checkpoint > .25:
                        _progress.get()(0)
                        checkpoint = time.monotonic()
                    if overflow.is_set() or time.monotonic() - started > self.timeout:
                        reason = "输出超过 64 KB，已终止。" if overflow.is_set() else "执行超过时限，已终止。"
                        subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=5)
                        process.kill()
                        break
                    time.sleep(.04)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    reason = reason or "Docker 子进程未能及时退出，已终止。"
                    process.kill()
                    process.wait(timeout=2)
                for reader in readers:
                    reader.join(timeout=2)
                if overflow.is_set():
                    reason = "输出超过 64 KB，已终止。"
                out, err = [bytes(x).decode("utf-8", "replace") for x in chunks]
                if process.returncode in (125, 126, 127) or any(word in err.lower() for word in (
                        "cannot connect", "failed to connect", "error during connect",
                        "no such image", "is the docker daemon running")):
                    raise SandboxUnavailable("Docker 或本地镜像不可用。请到系统设置检查，未执行也未计入成绩。")
                return ExecutionResult(124 if reason else process.returncode, out,
                                       (err + "\n" + reason).strip()[-16000:], elapsed=time.monotonic()-started)
            except (FileNotFoundError, PermissionError) as exc:
                raise SandboxUnavailable("系统无法启动 Docker，未在主机执行代码。") from exc
            finally:
                if process:
                    if process.poll() is None:
                        process.kill()
                    for pipe in (process.stdout, process.stderr):
                        pipe.close()
                # Cleanup is limited to the uniquely named container created by this call.
                try:
                    subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=5)
                except (OSError, subprocess.TimeoutExpired):
                    pass


def test_program(question, source):
    """Build the execution payload without any expected results."""
    return worker_source(source, parse_cases(question))


def _score(source, cases):
    correct = round(50 * sum(x["passed"] for x in cases) / len(cases)) if cases else 0
    notes = []
    zero = dict.fromkeys(("功能正确性", "代码规范性", "逻辑合理性", "运行效率", "可读性"), 0)
    if not cases or cases[0]["group"] == "加载":
        return zero, notes
    try:
        tree = ast.parse(source)
    except (SyntaxError, RecursionError, ValueError):
        return zero, notes

    long_lines = [i for i, line in enumerate(source.splitlines(), 1) if len(line) > 100]
    short_names = [n.lineno for n in ast.walk(tree)
                   if isinstance(n, ast.FunctionDef) and len(n.name) == 1]
    loops = (ast.For, ast.While)
    nested = [n.lineno for n in ast.walk(tree) if isinstance(n, loops) and
              any(isinstance(c, loops) for stmt in n.body for c in ast.walk(stmt))]
    for hits, label, cost in (
        (long_lines, "行宽超过 100 个字符，可分行书写", min(15, len(long_lines))),
        (nested, "存在嵌套循环，请结合输入规模判断是否需要优化", min(10, 2 * len(nested))),
        (short_names, "函数名只有一个字符，建议用动词说明用途", 3 if short_names else 0),
    ):
        if hits:
            lines = "、".join(map(str, sorted(hits)[:8]))
            notes.append(f"第 {lines} 行{label}（扣 {cost} 分）。")
    return {"功能正确性": correct, "代码规范性": max(0, 15 - len(long_lines)),
            "逻辑合理性": round(15 * correct / 50), "运行效率": max(0, 10 - 2 * len(nested)),
            "可读性": 7 if short_names else 10}, notes


def evaluate(question, source, sandbox=None, *, stdin="", public_only=False):
    checks = parse_cases(question)
    if public_only:
        checks = [c for c in checks if c.group == "公开样例"]
    sandbox = sandbox or DockerSandbox()
    payload = worker_source(source, checks)
    result = sandbox.run(payload, stdin) if stdin else sandbox.run(payload)
    elapsed = round(result.elapsed, 3)
    if result.returncode in (124, 137, 142, 152):
        raise SandboxUnavailable("程序达到运行或输出上限，请检查循环、输出和内存用量后重试。未计分。")
    if result.returncode:
        cause = "程序提前退出"
        return dict(passed=False, score=0, error=cause, feedback=cause + "，请检查循环、内存用量和退出条件。",
                    cases=[], elapsed=elapsed, detail="", dimensions={}, output="")
    try:
        cases = compare(checks, result.stdout, len(source.splitlines()))
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise SandboxUnavailable("未收到完整、有效的运行结果。本次未计分，请检查输出或重试。") from None
    failures = [x for x in cases if not x["passed"]]
    dimensions, notes = _score(source, cases)
    error = failures[0]["error"] if failures else ""
    feedback = "所有测试通过。可以换一道同知识点练习巩固。"
    if failures:
        feedback = classify_failure(error, "")[1]
        if error == "EOFError":
            feedback = "input() 没有读到数据。可填写标准输入，题目要求的函数应通过参数接收数据。"
        elif error == "AttributeError":
            feedback = "检查对象是否定义了题目要求的属性或方法，以及名称的拼写。"
        elif error == "AssertionError":
            feedback = "请核对返回值、返回类型和边界条件。打印结果不能替代 return。"
    details = [f"{x['group']} {x.get('case', '')} · {x['error']}" +
               (f" · 第 {x['line']} 行" if x.get("line") else "") for x in failures]
    return dict(passed=not failures, score=sum(dimensions.values()), dimensions=dimensions,
                error=error, feedback=feedback, cases=cases, output="", elapsed=elapsed,
                detail="，".join(details), notes=notes,
                scoring_note="功能 50 分和逻辑 15 分按测试通过比例计算。规范 15 分、效率 10 分、可读性 10 分根据静态规则估计。嵌套循环仅作启发式提示，不能证明复杂度。")
