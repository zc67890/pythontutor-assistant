"""Algorithm examples and Docker-backed visualization for learner programs."""
from pathlib import Path
from random import sample

import streamlit as st

from tutor.algorithms import DEFAULT, EXAMPLES, SEARCH, demo, parse_values
from tutor.sandbox import SandboxUnavailable
from tutor.tracing import trace_variables
from ui.components import execution_status, input_budget, page_header

ROOT = Path(__file__).parent
player = st.components.v2.component(
    "pymentor.algorithm_player",
    html=(ROOT / "player.html").read_text(encoding="utf8"),
    css=(ROOT / "player.css").read_text(encoding="utf8"),
    js=(ROOT / "player.js").read_text(encoding="utf8"),
)

SAMPLE = """numbers = [7, 3, 9, 5, 2]
total = 0
for i in range(len(numbers)):
    total += numbers[i]
    numbers[i] = total
print(numbers)"""


def use_code(source, stdin=""):
    state = st.session_state
    old = (state.get("visual-source", state.get("visual-draft", "")),
           state.get("visual-stdin", state.get("visual-input", "")))
    if old[0] and old != (source, stdin):
        state["visual-backup"] = old
    state["visual-mode"] = "我的代码"
    state["visual-source"] = state["visual-draft"] = source
    state["visual-stdin"] = state["visual-input"] = stdin
    state.pop("visual-record", None)


def set_values(values):
    st.session_state["visual-data"] = ", ".join(map(str, values))


def randomize():
    values = sample(range(1, 21), 8)
    if st.session_state["visual-kind"] == "二分查找":
        values.sort()
    set_values(values)
    if st.session_state["visual-kind"] in SEARCH:
        st.session_state["visual-target"] = values[5]


def examples():
    state = st.session_state
    state.setdefault("visual-data", state.get("visual-saved-data", ", ".join(map(str, DEFAULT))))
    state.setdefault("visual-kind", state.get("visual-saved-kind", "冒泡排序"))
    with st.container(key="viz-filters"):
        first, second = st.columns([1, 2], vertical_alignment="bottom")
        kind = first.selectbox("算法", list(EXAMPLES), key="visual-kind")
        state["visual-saved-kind"] = kind
        with second:
            with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
                raw = st.text_input("数据（1 至 16 个整数）", key="visual-data", max_chars=128)
                state["visual-saved-data"] = raw
                st.button("随机", icon=":material/shuffle:", on_click=randomize, key="visual-random")
    values = []
    try:
        values = parse_values(raw)
        target = 5
        if kind in SEARCH:
            state.setdefault("visual-target", state.get("visual-saved-target", 5))
            target = st.number_input("目标值", -999, 999, step=1, key="visual-target", width=180)
            state["visual-saved-target"] = target
        payload = demo(kind, values, target)
    except ValueError as exc:
        st.warning(str(exc))
        if kind == "二分查找" and values and values != sorted(values):
            st.button("按升序排列", on_click=set_values, args=(sorted(values),))
        else:
            st.button("恢复示例数据", on_click=set_values, args=(DEFAULT,))
        return
    player(data=payload, key="example-playback")
    st.button("用这段代码做实验", icon=":material/edit:", on_click=use_code,
              args=(payload["source"],), help="将本例复制到“我的代码”，可恢复上一份代码")


def personal():
    state = st.session_state
    state.setdefault("visual-source", state.get("visual-draft", SAMPLE))
    state.setdefault("visual-stdin", state.get("visual-input", ""))
    source = st.text_area("Python 代码", height=174, key="visual-source", max_chars=16000)
    state["visual-draft"] = source
    with st.expander("标准输入", expanded=bool(state["visual-stdin"])):
        stdin = st.text_area("每次 input() 读取一行", key="visual-stdin", max_chars=32000, height=80)
        input_budget(stdin)
    state["visual-input"] = stdin
    with st.container(horizontal=True):
        run = st.button("运行并可视化", type="primary", icon=":material/play_arrow:")
        st.button("载入累加示例", on_click=use_code, args=(SAMPLE,))
        if backup := state.get("visual-backup"):
            st.button("恢复上一份代码", on_click=use_code, args=backup)
    st.caption("在本机 Docker 内追踪，最多 120 步。显示数字和数值列表、元组，每组最多 16 项。")
    if run:
        state.pop("visual-record", None)
        try:
            with execution_status("正在追踪代码…"):
                trace = trace_variables(source, stdin, visual=True)
            state["visual-record"] = (stdin, trace)
        except (ValueError, SandboxUnavailable) as exc:
            st.warning(str(exc))
            return
    if record := state.get("visual-record"):
        previous, trace = record
        if source != trace["source"] or stdin != previous:
            st.info("代码或输入已更改，请重新运行。")
            return
        if trace["error"]:
            st.warning(f"第 {trace['line']} 行出现 {trace['error']}。")
        if trace["truncated"]:
            st.info(f"已记录前 {len(trace['frames'])} 步。缩短循环或输入可查看后续变化。")
        if trace["omitted"]:
            st.caption("部分变量超出显示范围。每步最多 8 个变量，数值限 ±999999，长列表仅显示前 16 项。")
        if trace["frames"]:
            player(data=trace, key="personal-playback")
            if not any(f["variables"] for f in trace["frames"]):
                st.info("没有可绘制的数值。试试给列表或数字命名，并在脚本里调用要观察的函数。")


def render_visualizer():
    page_header("算法可视化")
    mode = st.segmented_control("可视化方式", ["算法演示", "我的代码"], default="算法演示",
                                key="visual-mode", label_visibility="collapsed", required=True)
    if mode == "我的代码":
        personal()
    else:
        examples()
