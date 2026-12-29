"""A local conversation grounded in a specific project run. No automatic uploads."""
import ast
import re
from .moon import BOARDS, MOVES, travel
from .projects import PROJECT_BY_ID


def snapshot(project, source, data, result):
    return dict(project=project.id, source=source, stdin=data,
                stdout=result.stdout if result else "", stderr=result.stderr if result else "",
                status=result.returncode if result else None, dialog=[])


def coach(ctx, question):
    project = PROJECT_BY_ID[ctx["project"]]
    turn = sum(m[0] == "user" for m in ctx["dialog"])
    if re.search("加个功能|新功能|升级|扩展|挑战", question):
        return f"下一项挑战是{project.feature} 哪个最小例子能证明它有效？"
    if re.search("讲解作品|我来讲|复述|反思", question):
        return f"请讲给一位刚学{project.skills[0]}的同学听。你改了哪一行，它怎样改变了结果？"
    if ctx["status"] is None:
        return f"这份代码还没有对应的运行结果。{project.goal} 你预期运行后会看到什么？"
    if ctx["status"]:
        err = ctx["stderr"]
        line = re.findall(r'File "[^"]*main.py", line (\d+)', err)
        where = f"第 {line[-1]} 行" if line else "最后执行的位置"
        for error, advice in [("EOFError", "逐个数一下 input 的次数，标准输入还差几行？"),
                              ("ZeroDivisionError", "哪个变量做了除数，它什么时候会变成零？"),
                              ("ValueError", "输入文本和转换函数要求的格式哪里不同？"),
                              ("IndexError", "下标和序列长度分别是多少？"),
                              ("NameError", "变量名的拼写和前面的赋值一致吗？"),
                              ("IndentationError", "同一分支的语句缩进对齐了吗？"),
                              ("SyntaxError", "前一行的引号、括号和冒号完整吗？")]:
            if error in err:
                return f"这次在{where}遇到 {error}。{advice}" if not turn else f"先把{where}用到的值逐个打印，再保留最小输入重试。{advice}"
        return f"本次运行中断了。对照报错末行和{where}，哪一步最先偏离预期？"
    if project.id in BOARDS:
        trip = travel(project.id, ctx["stdout"])
        x, y = trip.path[-1]
        if trip.win:
            return f"你用 {len(trip.path)-1} 步收齐星星并送达了。哪段指令可以用循环表示？"
        options = [k for k,(dx,dy) in MOVES.items()
                   if 0 <= x+dx < 6 and 0 <= y+dy < 4 and BOARDS[project.id][y+dy][x+dx] != "#"]
        prefix = f"{trip.message} 现在在 ({x}, {y})，还剩 {len(trip.stars)} 颗星。"
        choice = question.strip().upper()
        if choice in MOVES:
            dx, dy = MOVES[choice]
            status = "可走" if choice in options else "不可走"
            return f"从当前格按 {choice} 会到 ({x+dx}, {y+dy})，这格{status}。要修改哪一段输出才能验证？"
        if turn or "提示" in question:
            return prefix + " 当前可走的方向有 " + "、".join(options) + "。哪个方向能靠近下一目标？"
        return prefix + " 看看最后停下的格子，下一步想试哪个方向？可以直接回 R、D、L 或 U。"
    if not ctx["stdout"].strip():
        return "程序正常退出，但没有输出。你想把哪个计算结果交给 print？"
    if re.search("改|提示|不会|不懂", question) or turn % 3 == 1:
        return f"{project.hint} 先只做一个改动。{project.change} 你预期哪部分输出会变化？"
    if turn % 3 == 2:
        return f"回到项目目标。{project.goal} 你会用什么边界输入检查刚才的猜想？"
    return f"本次得到 {len(ctx['stdout'].splitlines())} 行输出。{project.goal} 哪一行和你的预期不同？"


def changed(project, source, data):
    if data != project.stdin:
        return True
    try:
        return ast.dump(ast.parse(source)) != ast.dump(ast.parse(project.starter))
    except (SyntaxError, ValueError, RecursionError):
        return False
