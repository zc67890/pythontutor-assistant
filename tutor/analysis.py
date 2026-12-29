"""Deterministic Python source analysis and mistake classification."""

import ast
import re


def analyze_source(source: str) -> tuple[list[str], list[str]]:
    findings: list[str] = []
    skills: set[str] = set()
    try:
        if len(source) > 180000:
            return ["代码过长，请精简后检查。"], []
        tree = ast.parse(source)
    except (RecursionError, ValueError):
        return ["无法解析代码，请检查嵌套深度和字符编码。"], ["语法"]
    except SyntaxError as exc:
        line = exc.lineno if exc.lineno is not None else "?"
        return [f"第 {line} 行语法错误：{exc.msg}"], ["语法"]

    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While, ast.comprehension)):
            skills.add("循环")
        elif isinstance(node, ast.If):
            skills.add("条件判断")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            skills.add("函数")
        elif isinstance(node, (ast.List, ast.ListComp, ast.Subscript)):
            skills.add("列表")
        elif isinstance(node, ast.Dict):
            skills.add("字典")
        elif isinstance(node, ast.Try):
            skills.add("异常处理")
        elif isinstance(node, (ast.Constant, ast.Name, ast.BinOp)):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, str)):
                skills.add("类型")

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "input":
                findings.append("使用了 input()，请在标准输入区提前填写数据，每次调用读取一行。")
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            method = node.value.func
            if isinstance(method, ast.Attribute) and method.attr in ("append", "extend", "sort", "reverse"):
                findings.append(f"第 {node.lineno} 行把 {method.attr} 的返回值赋给了变量。若对象是列表，该方法原地修改并返回 None。")
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Constant) and node.right.value == 0:
                findings.append(f"第 {node.lineno} 行的除数写成了零，请检查这一运算的执行条件。")
        if isinstance(node, ast.Subscript) and isinstance(node.value, (ast.Tuple, ast.List)):
            if (isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
                    and node.slice.value >= len(node.value.elts)
                    and not any(isinstance(x, ast.Starred) for x in node.value.elts)):
                findings.append(f"第 {node.lineno} 行的下标超出了字面序列的长度。")

    # Only use the immediately preceding statement. A later mutation or
    # another control-flow path can invalidate any length inferred earlier.
    for assignment, use in zip(tree.body, tree.body[1:]):
        if not (isinstance(assignment, ast.Assign) and len(assignment.targets) == 1
                and isinstance(assignment.targets[0], ast.Name)
                and isinstance(assignment.value, (ast.List, ast.Tuple))
                and not any(isinstance(x, ast.Starred) for x in assignment.value.elts)):
            continue
        name, size = assignment.targets[0].id, len(assignment.value.elts)
        if not isinstance(use, (ast.Assign, ast.Expr)):
            continue
        value = use.value
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id == "print" and value.args):
            value = value.args[0]
        if (isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name)
                and value.value.id == name and isinstance(value.slice, ast.Constant)
                and type(value.slice.value) is int and value.slice.value >= size):
            findings.append(f"第 {value.lineno} 行的下标为 {value.slice.value}，上一行定义的 {name} 长度为 {size}，请检查越界。")
    if not findings:
        findings.append("语法检查通过。建议用边界输入验证空值、零值和极端长度。")
    return findings, sorted(skills)


def classify_failure(stderr: str, stdout: str, expected: str = "") -> tuple[str, str, list[str]]:
    text = f"{stderr}\n{stdout}"
    hidden_test = re.search(r"__TUTOR_TESTS_FAILED__:(\w+)", text)
    if hidden_test:
        return "隐藏测试未通过", "至少一个隐藏测试没有通过，请根据提示检查实现和边界条件。", ["测试", "边界条件"]
    if "SyntaxError" in text or "IndentationError" in text:
        return "语法错误", "代码无法解析，检查报错行附近的括号、冒号和缩进。", ["语法"]
    if "NameError" in text or "未定义" in text:
        return "变量或函数未定义", "名称在使用前没有定义，或拼写与定义处不一致。", ["函数", "类型"]
    if "TypeError" in text:
        return "类型错误", "参与操作的值类型不符合预期。", ["类型"]
    if "IndexError" in text:
        return "下标越界", "访问了不存在的序列下标，检查空列表和循环边界。", ["列表", "边界条件"]
    if "KeyError" in text:
        return "字典键缺失", "访问的键不存在，考虑先判断键或使用 dict.get。", ["字典", "边界条件"]
    if "ZeroDivisionError" in text:
        return "除数为零", "除法前需要处理除数为零的情况。", ["条件判断", "边界条件"]
    if "AssertionError" in text:
        return "测试未通过", "至少一个测试结果与题目预期不一致，先检查失败用例的边界。", ["测试", "边界条件"]
    if "Timeout" in text or "timed out" in text or "exit code 124" in text:
        return "执行超时", "程序可能存在无法结束的循环或计算量过大。", ["循环", "算法"]
    if expected:
        return "逻辑错误", "程序运行了，但结果与题目预期不一致。", ["条件判断", "边界条件"]
    return "运行时错误", "根据错误堆栈最后几行定位异常发生位置。", ["语法"]


def hint_for(level: int, findings: list[str], skills: list[str]) -> str:
    finding = findings[0] if findings else "暂未发现明显问题"
    topics = "、".join(skills) if skills else "Python 基础"
    messages = {
        1: f"提示：先检查相关知识点：{topics}。留意报错位置和输入边界。",
        2: f"排查方向：{finding}\n建议检查变量值、循环结束条件，以及空输入和零值。",
        3: f"排查步骤：\n1. 找到失败的行或测试用例。\n2. 手动写出该输入下的中间变量。\n3. 检查边界值和返回值。\n当前线索：{finding}",
        4: f"分析结果：{finding}\n涉及知识点：{topics}\n先按题意修正后重新运行全部测试，重点确认空输入、单元素和负数情况。",
    }
    return messages[max(1, min(4, level))]
