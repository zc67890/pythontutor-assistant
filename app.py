from __future__ import annotations

import json
import os
import time
import uuid
import sqlite3
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
from ui.charts import daily_summary, trend_chart, bar_chart, mastery_chart
import streamlit as st
from streamlit_ace import st_ace

from tutor.analysis import analyze_source
from tutor.agents import (AgentResult, ROLE_NAMES, context_from, conversation_topics, dispatch, exercise_hint_level,
                          handoff, recent_exercise, restore_handoff, review_code, route_intent)
from tutor.guidance import LEVEL_NAMES, previous_guide, split_source
from tutor.quiz import hints_for, select_quiz, related_questions
from tutor.progress import next_practice
from tutor.skill_graph import ACTIONS, GRAPH, TRACK_SKILLS, exercise_skill, infer_subskill, subskills_for
from tutor.tracing import trace_variables
from tutor.assistant import infer_topic, load_project_env
from tutor.generation import generate_question
from tutor.knowledge import BY_SKILL, LESSONS, TOPICS
from tutor.lesson_reader import open_lesson, render_lessons
from tutor.workshop import open_project, render_workshop, coach_panel
from tutor.curriculum import TITLES, NEEDS, requirements
from tutor.projects import PROJECT_BY_ID, PROJECT_FOR, LESSON_FOR, CASE_FOR
from tutor.questions import BANK, KINDS, GROUPS
from tutor.practice_sets import score_concept
from ui.practice import worksheet
from ui.visualizer import render_visualizer, use_code
from tutor.sandbox import DockerSandbox, SandboxUnavailable, evaluate
from tutor.storage import TutorStore
from tutor.model_policy import model_key, model_scope
from tutor.sandbox import RUNS
from ui.theme import apply_theme, code_tools
from ui.components import (record_activity, execution_status, input_budget, brand, breadcrumb, display_label, display_reply, hero, item, loading,
                           loading_markup, page_header, profile_card, week_overview)
from ui.chat import chat_header, conversation, message, show_explanation_start, time_marker
from tutor.product_guide import FROM_QUERY, TO_QUERY, is_product_question, response as product_response

ROOT = Path(__file__).resolve().parent
load_project_env(str(ROOT / ".env"))
NAV = ["首页", "AI 编程导师", "知识学习", "算法可视化", "项目工坊", "智能练习", "在线编程", "专项训练",
       "我的错题本", "学习路线", "学习报告", "个人中心", "系统设置"]
NAV_GROUPS = {
    "今天学习": ("首页", "AI 编程导师"),
    "知识与项目": ("知识学习", "算法可视化", "项目工坊"),
    "练习与纠错": ("智能练习", "专项训练", "在线编程", "我的错题本"),
    "学习进度": ("学习路线", "学习报告"),
    "个人设置": ("个人中心", "系统设置"),
}
GOALS = ["掌握 Python 基础", "完成课程作业", "准备编程面试", "数据分析入门", "开发个人项目"]
ASSESSMENT = [
    {"prompt": "input('年龄') 返回的值通常是什么类型？", "choices": ["str", "int", "float", "bool"], "answer": "str"},
    {"prompt": "哪个表达式会创建一个新列表？", "choices": ["items.append(1)", "sorted(items)", "items.sort()", "items.reverse()"], "answer": "sorted(items)"},
    {"prompt": "以下循环会输出什么？\nfor n in range(3):\n    print(n)", "choices": ["0、1、2", "1、2、3", "0、1、2、3", "什么也不输出"], "answer": "0、1、2"},
    {"prompt": "读取可能不存在的字典键时，哪种写法更稳妥？", "choices": ["data[key]", "data.get(key, default)", "data.key", "get(data, key)"], "answer": "data.get(key, default)"},
    {"prompt": "函数中把结果交给调用者，应使用哪个关键字？", "choices": ["yield", "return", "break", "send"], "answer": "return"},
]


@st.cache_resource
def _cached_store(uid: str, path: str, schema_version: int) -> TutorStore:
    if uid == "local":
        return TutorStore(path)
    return _cached_store("local", path, schema_version=schema_version).existing_profile(uid)


def store_for(uid: str) -> TutorStore:
    path = os.getenv("TUTOR_DB_PATH") or str(ROOT / "data" / "tutor.sqlite3")
    return _cached_store(uid, path, schema_version=4)


def login_gate() -> bool:
    if st.session_state.get("uid"):
        return True
    store = store_for("local")
    with st.container(key="login-hero"):
        hero("", "Python 编程导师", "")
    with st.container(key="login-panel", border=True):
        return _login_form(store)


def _login_form(store):
    st.caption("每个档案的学习进度单独保存在本机。")
    login, signup = st.tabs(["登录", "创建学习档案"])
    with login:
        with st.form("login"):
            name = st.text_input("用户名")
            password = st.text_input("密码", type="password")
            if st.form_submit_button("登录", type="primary"):
                if store.authenticate(name, password):
                    st.session_state.uid = name
                    st.rerun()
                st.error("用户名或密码不正确。")
    with signup:
        with st.form("signup"):
            name = st.text_input("新用户名", key="new_name", max_chars=30)
            password = st.text_input("设置密码（至少 6 位）", type="password", key="new_password")
            confirm = st.text_input("再次输入密码", type="password")
            if st.form_submit_button("创建档案", type="primary"):
                if password != confirm:
                    st.error("两次密码不一致。")
                elif store.register(name.strip(), password):
                    st.session_state.uid = name.strip()
                    st.rerun()
                else:
                    st.error("用户名已存在，或用户名和密码不符合要求。")
    st.divider()
    st.caption("共享档案无需密码。多人共用设备时，请分别创建学习档案。")
    if st.button("继续使用原有本地档案", width="stretch", icon=":material/arrow_forward:"):
        st.session_state.uid = "local"
        st.rerun()
    return False


def lesson_by_id(key):
    return next((x for x in LESSONS if x["id"] == key), None)


def select_page(page):
    st.session_state.page = page
    if page != "AI 编程导师":
        st.session_state.pop("project_help", None)
    st.query_params["page"] = TO_QUERY[page]
    if page != "项目工坊":
        st.query_params.pop("project", None)
    if page != "知识学习":
        st.query_params.pop("lesson", None)


def new_question(store, subset=None, *, mastery=None, history=None):
    items = list((subset if subset is not None else store.bank()).values())
    if not items:
        return None
    mastery = {x["topic"]: x for x in (store.mastery() if mastery is None else mastery)}
    if history is None:
        history = store.attempt_overview()
    seen = Counter(x["exercise_id"] for x in history)
    default = max(1, min(3, store.profile()["level"] - 1))
    due = {row["exercise_id"] for row in store.list_mistakes(due_only=True)}
    first = next((x for x in store.plan() if not x["done"]), None)
    focus = TOPICS.get(first["lesson"]) if first else None
    last_topic = history[0]["topic"] if history else None

    def rank(q):
        skill = q["skill"]
        record = mastery.get(skill, {})
        difficulty = record.get("current_level", default)
        return (q["id"] not in due, not record.get("unresolved"),
                skill != focus, abs(q["level"] - difficulty), seen[q["id"]],
                skill != last_topic, q["level"])
    return min(items, key=rank)


def render_card(q):
    st.markdown(f"### {display_label(q['title'])}")
    st.caption(f"{q['kind']}　/　{q['category']}　/　难度 {q['level']}　/　知识点：{'、'.join(q['skills'])}")
    st.write(q["prompt"])
    if q.get("sample"):
        st.code(q["sample"], language="python")


def show_result(store, q, source, result, preview):
    label = "公开样例试跑 / 不计成绩" if preview else f"提交评测 / {result['score']} 分"
    with st.container(border=True):
        (st.success if result["passed"] else st.warning)(label + "　" + result["feedback"])
        parts = []
        for group in ("公开样例", "隐藏测试"):
            rows = [x for x in result["cases"] if x["group"] == group]
            if rows:
                parts.append(f"{group}通过 {sum(x['passed'] for x in rows)} / {len(rows)}")
        parts.append(f"含容器启动用时 {result['elapsed']:.2f} 秒")
        st.caption("　/　".join(parts))
        if result.get("detail"):
            st.write(result["detail"])
        if preview:
            return
        if result["dimensions"]:
            for col, (name, points) in zip(st.columns(5), result["dimensions"].items()):
                col.metric(name, points)
            st.caption(result.get("scoring_note", ""))
            for note in result.get("notes", []):
                st.write(note)
        if not result["passed"]:
            st.caption("已保存到错题本，可修改后再次提交。")
        if st.button("请导师讲解本次提交", key="review-last", help="配置模型后会发送本题、提交的代码和评测概况。"):
            findings, _ = analyze_source(source)
            with loading("正在分析测试结果", thinking=True):
                st.session_state.review = review_code(q["prompt"], source, result,
                    findings + [result["feedback"]], q["skills"], 2, memory=store.learning_memory())
        if "review" in st.session_state:
            review = st.session_state.review
            st.caption(f"代码评测 / {display_label(review.provider)}")
            st.markdown(display_reply(review.response))


def open_exercise(key, hints=0):
    # Streamlit runs button callbacks before the next sidebar is instantiated.
    st.session_state.page = "智能练习"
    st.session_state.practice_question = key
    if st.session_state.get("current_task") == key and st.session_state.get("practice_day") == date.today().isoformat():
        hints = max(hints, st.session_state.get("hint_count", 0))
    st.session_state.practice_hints = (key, hints)
    st.session_state.pop("current_task", None)
    st.session_state.pop(f"answer-{key}", None)


def task_title(t, bank):
    k = t["item"]
    if t["kind"] == "review":
        return bank.get(k, {}).get("title", "到期错题")
    if t["kind"] == "build":
        return PROJECT_BY_ID[PROJECT_FOR[k]].title
    return lesson_by_id(k)["title"]


def daily_tasks(store, future=False, featured=None, *, mastery=None, history=None):
    bank = store.bank()
    today = date.today().isoformat()
    schedule = store.schedule(evidence=mastery)
    tasks = [t for t in schedule if t["day"] == today]
    budget = store.profile()["minutes"]
    spent = store.rows("SELECT coalesce(sum(minutes),0) n FROM study_work WHERE uid=? AND day=?", today)[0]["n"]
    remaining = sum(t["minutes"] for t in tasks)
    st.caption(f"目标 {budget} 分钟　 已完成 {spent} 分钟　 待学 {remaining} 分钟")
    st.progress(min(1., spent / max(1, budget)))
    if not tasks:
        st.success("今天的安排已完成。可以自由探索，明天继续。")
        if featured is not None:
            with featured:
                hero("今日任务　/　已完成", "今天的学习完成了", "可以试着做个作品，或者回顾最近的学习记录。")
                st.button("探索项目工坊", type="primary", on_click=select_page, args=("项目工坊",))
    for i, t in enumerate(tasks):
        kind, key = t["kind"], t["item"]
        with st.container(key=f"agenda-{i}"):
            label, go, check = st.columns([3.2, 1.1, 1.35], vertical_alignment="center", wrap=False)
            glyph, color = {"lesson": ("learn", "blue"), "build": ("build", "amber"),
                            "practice": ("practice", ""), "review": ("mistakes", "amber")}[kind]
            item(label, glyph, display_label(task_title(t, bank)), f"{TITLES[kind]}　/　{t['minutes']} 分钟", color)
            if t["total"] > t["minutes"]:
                label.caption(f"分段学习 / 第 {t['offset']+1} 至 {t['offset']+t['minutes']} 分钟，共 {t['total']} 分钟")
            if kind == "lesson":
                action, arg = open_lesson, key
            elif kind == "build":
                action, arg = open_project, PROJECT_FOR[key]
            else:
                if kind == "review":
                    arg = key
                else:
                    due = {task["item"] for task in tasks if task["kind"] == "review"}
                    pool = {k: v for k, v in bank.items() if v["skill"] == TOPICS[key]}
                    q = new_question(store, {k: v for k, v in pool.items() if k not in due} or pool,
                                     mastery=mastery, history=history)
                    arg = q["id"] if q else None
                action = open_exercise
            if arg:
                if i == 0 and featured is not None:
                    with featured:
                        linked = key if kind != "review" else None
                        title = ("用循环点亮一座灯塔" if linked == "loops" and kind == "lesson"
                                 else display_label(task_title(t, bank)))
                        summary = (lesson_by_id(linked)["check"] if kind == "lesson" else
                                   PROJECT_BY_ID[PROJECT_FOR[key]].pitch if kind == "build" else
                                   "先独立作答，再对照解析复习容易出错的地方。")
                        hero(f"今日优先　/　{TITLES[kind]}　/　{t['minutes']} 分钟", title, summary)
                        with st.container(horizontal=True, gap="small"):
                            st.button("继续学习", type="primary", key="hero-start",
                                      on_click=action, args=(arg,), icon=":material/arrow_forward:", icon_position="right")
                            if linked and kind != "build":
                                st.button("先看作品", on_click=open_project, args=(CASE_FOR[linked],),
                                          key="hero-preview", icon=":material/chevron_right:", icon_position="right")
                go.button("继续" if i == 0 else "开始", key=f"daily-go-{i}",
                          type="tertiary",
                          on_click=action, args=(arg,), width="stretch")
            if kind != "review":
                check.button("完成这段", key=f"daily-done-{i}", on_click=store.finish_block, args=(t,),
                             width="stretch", help="记录学习时间段，不修改成绩和作品验收。")
            else:
                check.caption("提交后更新")
    if future:
        future_days = st.expander("查看后续每日安排", on_change="rerun")
        if future_days.open:
            grouped = {}
            for task in schedule:
                if task["day"] > today:
                    grouped.setdefault(task["day"], []).append(task)
            for day, blocks in grouped.items():
                future_days.markdown(f"**{day}　/　{sum(t['minutes'] for t in blocks)} 分钟**")
                future_days.caption("　 /　".join(f"{TITLES[t['kind']]} {display_label(task_title(t, bank))} {t['minutes']} 分" for t in blocks))
    st.caption("交卷更新进度，手动完成不计分。")


def render_dashboard(store):
    profile, history, mastery = store.profile(), store.attempt_overview(), store.mastery()
    with st.container(key="home-heading"):
        welcome, route = st.columns([5, 1], vertical_alignment="center", wrap=False)
        with welcome:
            page_header(f"你好，{profile['id']}", f"{profile['goal']}　/　每天 {profile['minutes']} 分钟")
        route.button("学习路线", on_click=select_page, args=("学习路线",), icon=":material/map:")
    if message := st.session_state.pop("assessment_message", ""):
        st.success(message)
    if not profile["assessed"]:
        st.info("完成基础测评后即可生成学习路线。")
    total = len(history)
    correct = sum(x["passed"] for x in history)
    times = store.times()
    minutes = sum(times.values()) // 60
    streak = 0
    days = set(times) | {x["day"] for x in history if x.get("day")}
    cursor = date.today()
    while cursor.isoformat() in days:
        streak += 1
        from datetime import timedelta
        cursor -= timedelta(days=1)
    featured = st.container(key="home-hero")
    with st.container(key="dashboard-grid"):
        main, side = st.columns([1.65, 1], gap="medium")
    with main.container(border=True, key="today-card"):
        st.subheader("今日任务")
        daily_tasks(store, future=True, featured=featured, mastery=mastery, history=history)
    with side.container(border=True, key="weekly-card"):
        label, report = st.columns([1.5, 1], wrap=False, vertical_alignment="center")
        label.subheader("近七天学习")
        report.button("查看报告", type="tertiary", on_click=select_page, args=("学习报告",))
        week_overview(times, history, streak)
    with side.container(border=True, key="mentor-tip"):
        item(st, "tutor", "读代码技巧", "", "amber")
        st.write("先预测输出，再运行代码。结果不符时，把代码和预期结果发给导师。")
        st.button("请导师安排下一步", key="home-ask-tutor", type="tertiary",
                  icon=":material/arrow_forward:", icon_position="right", on_click=select_page, args=("AI 编程导师",))
    with main.container(border=True, key="panel-free"):
        st.subheader("自由练习")
        st.caption(f"{len(BANK)} 道题　/　{len(KINDS)} 种题型　/　默认每组 5 道读代码选输出题")
        with st.container(horizontal=True):
            st.button("开始推荐练习", type="primary", on_click=select_page, args=("智能练习",))
            st.button("专项训练", key="home-special", on_click=select_page, args=("专项训练",))
        q = new_question(store, mastery=mastery, history=history)
        if q:
            if any(x["streak_wrong"] >= 2 and x["topic"] == q["skill"] for x in mastery):
                st.write(BY_SKILL[q["skill"]]["summary"])
            st.button(f"单题精练 / {display_label(q['title'])} / 难度 {q['level']}", on_click=open_exercise, args=(q["id"],))
    recent = next((k for k in store.project_progress() if k in PROJECT_BY_ID), None)
    if recent:
        side.button("继续上次保存的作品 / " + display_label(PROJECT_BY_ID[recent].title), on_click=open_project,
                    args=(recent,), width="stretch")
    with st.expander("我的学习概况", expanded=False):
        tiles = st.columns(4)
        for col, label, value in zip(tiles, ("提交次数", "正确率", "学习时长", "连续学习"),
                                     (total, f"{correct / total:.0%}" if total else "—",
                                      f"{minutes} 分钟", f"{streak} 天")):
            col.metric(label, value)
    if mastery:
        st.subheader("最近掌握情况")
        mastery_chart(mastery, dashboard=True)


def render_assessment(store):
    page_header("开始基础测评", "选择学习目标，完成 5 道小题，生成你的学习路线。")
    st.write("这份测评用来估计当前水平，不影响之后修改学习目标。每道题选择你认为最合适的答案即可。")
    with st.form("baseline-assessment"):
        answers = []
        for index, item in enumerate(ASSESSMENT, 1):
            prompt, _, sample = item["prompt"].partition("\n")
            if sample:
                st.code(sample, language="python")
            answers.append(st.radio(f"{index}. {prompt}", [*item["choices"], "暂时不会"],
                                    key=f"assessment-{index}", index=None))
        goal = st.selectbox("学习目标", GOALS, key="assessment-goal")
        minutes = st.slider("每天可学习时间（分钟）", 10, 180, 30, step=5, key="assessment-minutes")
        submitted = st.form_submit_button("完成测评并生成学习路线", type="primary")
    if submitted:
        if None in answers:
            st.warning("请完成全部题目，不确定的题可以选择“暂时不会”。")
            return
        topics = ["输入输出", "列表", "循环", "字典", "函数"]
        weights = [1, 2, 1, 2, 1]
        correct = [value == item["answer"] for value, item in zip(answers, ASSESSMENT)]
        ratio = sum(w for w, ok in zip(weights, correct) if ok) / sum(weights)
        level = 1 + sum(ratio >= threshold for threshold in (.3, .65, .95))
        assessment = {"correct": sum(correct), "total": len(answers), "level": level,
                      "weak": [t for t, ok in zip(topics, correct) if not ok]}
        store.configure(level, goal, minutes, assessment)
        st.session_state.assessment_message = (
            f"答对 {sum(correct)}/{len(answers)} 题，已按{['', '零基础', '初级', '中级', '高级'][level]}生成学习路线。")
        st.rerun()


@st.fragment
def trace_player(trace):
    rows = trace["rows"]
    if not rows:
        return
    key = "trace-position"
    last = len(rows)-1
    pos = min(st.session_state.get(key, 0), last)
    prev, meter, nxt = st.columns([1, 3, 1], vertical_alignment="center")
    def move(to):
        st.session_state[key] = to
    prev.button("上一步", disabled=pos == 0, on_click=move, args=(pos-1,), width="stretch")
    nxt.button("下一步", disabled=pos >= last, on_click=move, args=(pos+1,), width="stretch")
    meter.progress((pos+1)/len(rows), text=f"第 {pos+1} 步 / {len(rows)}")
    row = rows[pos]
    st.caption(f"第 {row['行号']} 行 / {row['作用域']} / {row['时点']}")
    st.code(row["代码"] or "（离开作用域）", language="python")
    before, after = st.columns(2)
    before.caption("当前局部变量")
    before.code(row["局部变量"] or "暂无变量", language="text", wrap_lines=True)
    after.caption("下一步的局部变量 / 先预测，再展开")
    if pos < last:
        with after.expander(f"查看第 {pos+2} 步"):
            st.text(rows[pos+1]["局部变量"] or "暂无变量")
            if row["作用域"] != rows[pos+1]["作用域"]:
                st.caption("下一步进入不同作用域")
    with st.expander("完整追踪表"):
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    def restart():
        st.session_state[key] = 0
    st.button("回到第一步", on_click=restart)


def render_trace(source, stdin):
    try:
        with execution_status("正在隔离容器中追踪变量…"):
            trace = trace_variables(source, stdin)
    except (SandboxUnavailable, ValueError) as exc:
        st.warning(str(exc))
        return
    if trace["error"]:
        st.warning(f"第 {trace['line']} 行出现 {trace['error']}。")
    if trace["rows"]:
        st.session_state["trace-position"] = 0
        trace_player(trace)
        st.caption("显示执行前的局部变量，长值会截短。仅定义函数时，需要在脚本末尾加一次调用才能进入函数。")
    if trace["truncated"]:
        st.info("已展示前 40 步。可以缩小输入再试。")


def save_attempt(store, scope, question, answer, result, hints, seconds, stdin=""):
    # A failed write keeps its token. A later deliberate submission gets a new one.
    key = "attempt-" + scope
    signature = store.fingerprint([question["id"], answer, stdin])
    token, prev = st.session_state.get(key, (None, None))
    if prev != signature:
        token = uuid.uuid4().hex
        st.session_state[key] = token, signature
    try:
        saved = store.submit(question, answer, result, hints, seconds, ticket=token)
    except sqlite3.Error:
        st.warning("成绩保存状态待确认，请保留当前输入并重试。")
        return None
    st.session_state.pop(key, None)
    return saved


def render_chat_tools(store, history, active, mode, channel):
    msg = next((m for m in reversed(history) if m.get("code")), None)
    if not msg:
        return
    source = msg["code"]
    with st.expander("运行与追踪 / Docker"):
        st.caption("使用最近贴出的代码，手动运行后显示结果。追踪只运行你的脚本，不带入隐藏测试。")
        stdin = st.text_area("本次标准输入", key=f"mentor-stdin-{msg['id']}", height=78, max_chars=32000)
        input_budget(stdin)
        coding = active and "tests" in active
        buttons = st.columns(3 if coding else 2)
        if buttons[0].button("追踪变量", width="stretch"):
            render_trace(source, stdin)
        if coding:
            preview = buttons[1].button("运行公开样例", width="stretch")
            submit = buttons[2].button("正式提交并计分", width="stretch", type="primary")
        else:
            if buttons[1].button("安全运行", width="stretch"):
                try:
                    with execution_status("正在安全运行…"):
                        result = DockerSandbox().run(source, stdin)
                    if result.stdout:
                        st.code(result.stdout, language="text")
                    if result.stderr:
                        st.caption(result.stderr[:1600])
                    if result.returncode:
                        st.warning(f"程序退出码 {result.returncode}。")
                    elif not result.stdout:
                        st.success("程序运行结束，没有标准输出。")
                except (SandboxUnavailable, ValueError) as exc:
                    st.warning(str(exc))
            return
        if preview or submit:
            try:
                with execution_status("正在核对测试结果…"):
                    result = evaluate(active, source, stdin=stdin, public_only=preview)
            except (SandboxUnavailable, ValueError) as exc:
                st.warning(str(exc))
                return
            hints = exercise_hint_level(history, active["id"])
            if submit:
                started = st.session_state.get(f"chat-started-{channel}", {}).get(active["id"], time.monotonic())
                result = save_attempt(store, channel, active, source, result, hints,
                                      max(0, int(time.monotonic() - started)), stdin)
                if result is None:
                    return
                st.session_state.setdefault(f"chat-started-{channel}", {})[active["id"]] = time.monotonic()
            if mode == "quick":
                hints = 4
            with loading("正在分析测试结果", thinking=True):
                explanation = review_code(active["prompt"], source, result, skills=active["skills"],
                                          memory=store.learning_memory(), mode=mode)
            skill = exercise_skill(active, active["skill"])
            guide = dict(explanation.guide, topic=active["skill"], subskill=skill)
            guide["protocol"].update(topic=active["skill"], subskill=skill, question_id=active["id"], hint_level=hints)
            label = "正式提交 · 已计分" if submit else "公开样例 · 不计分"
            score = f"　{result['score']} 分" if submit else ""
            store.chat(channel, "assistant", f"**{label}**{score}\n\n{explanation.response}",
                       exercise_id=active["id"], hint_level=hints, guide=guide)
            st.rerun()


@st.dialog("清理聊天记录")
def confirm_clear_chat(store, channel):
    st.write("仅清空当前对话。其他对话、练习成绩和作品会保留。")
    st.caption("需要清空所有对话和长期记忆时，请前往个人中心。")
    cancel, confirm = st.columns(2)
    if cancel.button("取消", width="stretch"):
        st.rerun()
    if confirm.button("确认清空", type="primary", width="stretch"):
        store.clear_channel(channel)
        st.session_state.pop(f"conflict-{channel}", None)
        st.session_state[f"clear-chat-code-{store.uid}-{channel}"] = True
        st.session_state["mentor-channel"] = "tutor"
        st.rerun()


def render_chat(store, channel="tutor"):
    if st.session_state.get("project_help"):
        return coach_panel()
    channel = st.session_state.get("mentor-channel", channel)
    history = store.messages(channel, limit=64)
    previous_id = history[-1]["id"] if history else None
    seen_key = f"seen-{channel}"
    seen = st.session_state.get(seen_key, previous_id)
    st.session_state[seen_key] = previous_id
    conflict_key = f"conflict-{channel}"
    bank, profile = store.bank(), store.profile()
    active = recent_exercise(history, bank)
    last = previous_guide(history)
    topic = last.get("topic") if last.get("topic") in GRAPH else ""
    focus = store.focus_skill(topic, last.get("subskill", ""))
    preset = None
    mode_names = {"guided": "引导学习", "explain": "讲解模式", "quick": "快速解决"}
    remote = bool(model_key())
    detail = "模型辅导 / 问题、代码、近期对话和摘要会发送给模型服务" if remote else "对话和代码留在本机"
    with st.container(horizontal=True, vertical_alignment="center", key="mentor-toolbar"):
        with st.container(width="stretch", key="tutor-identity"):
            chat_header(detail=detail)
        with st.popover("聊天工具"):
            with st.expander("切换对话"):
                if st.button("新建空白对话", width="stretch"):
                    st.session_state["mentor-channel"] = "tutor:" + uuid.uuid4().hex
                    st.rerun()
                threads = store.conversations()
                labels = {"tutor": "默认对话"}
                for row in threads:
                    if row["channel"] != "tutor":
                        title = " ".join((row["title"] or "").split()) or "学习交接"
                        label = f"{title} / {row['total']} 条"
                        suffix = 2
                        while label in labels.values():
                            label = f"{title}（{suffix}） / {row['total']} 条"
                            suffix += 1
                        labels[row["channel"]] = label
                if channel not in labels:
                    labels[channel] = "当前空白对话"
                picked = st.selectbox("选择对话", list(labels), index=list(labels).index(channel),
                                      format_func=labels.get, key="chat-picker-"+channel)
                if picked and picked != channel:
                    st.session_state["mentor-channel"] = picked
                    st.rerun()
            if history:
                summary, resume = handoff(history, bank, profile["goal"])
                with st.expander("学习交接"):
                    st.markdown(summary)
                    st.caption("可带摘要继续学习，代码需重新附加。原有成绩保留。")
                    st.download_button("下载学习摘要", data=summary, file_name="Python学习交接.md",
                                       mime="text/markdown", on_click="ignore")
                    if st.button("带摘要开新对话", key="resume-chat"):
                        key = active["id"] if active else ""
                        channel = "tutor:" + uuid.uuid4().hex
                        st.session_state["mentor-channel"] = channel
                        store.chat(channel, "assistant", summary, guide=resume, exercise_id=key,
                                   hint_level=exercise_hint_level(history, key) if key else 0)
                        st.rerun()
            st.markdown("**教学模式**")
            mode = st.segmented_control("教学模式", options=list(mode_names), format_func=mode_names.get,
                                        default=st.session_state.get("tutor-mode", "guided"),
                                        key=f"tutor-mode-{store.uid}", label_visibility="collapsed") or "guided"
            st.session_state["tutor-mode"] = mode
            if mode == "guided":
                level = st.selectbox("提示强度", options=list(LEVEL_NAMES), format_func=LEVEL_NAMES.get,
                                     index=st.session_state.get("tutor_strength", 0),
                                     key=f"chat-level-{store.uid}",
                                     help="自动模式参考测评结果和本轮回答。手动限制仅在引导学习中生效。")
                st.session_state.tutor_strength = level
            else:
                level = 2
            st.caption({"guided": "先用例子讲清知识点，再试一个小问题。选择“只提问”可直接自测。",
                        "explain": "对照示例代码和预期输出，一步步看懂原理。",
                        "quick": "优先解决当前阻塞，可按需查看参考实现。"}[mode])
            subjects = [focus["topic"], *[x for x in GRAPH if x != focus["topic"]]]
            with st.expander("查看技能进度", expanded=False):
                subject = st.selectbox("学习主题", subjects, key=f"skill-subject-{focus['topic']}")
                states = {r["subskill"]: r for r in store.skill_states(subject)}
                for name in subskills_for(subject):
                    row = states.get(name, {})
                    st.progress(row.get("level", 0) / 5, text=f"{name}　{row.get('level', 0)}/5")
                    st.caption(f"独立通过 {row.get('independent_checks', 0)} 项　/　其中变式 {row.get('transfer_checks', 0)} 项")
                    if row.get("last_evidence"):
                        st.caption("最近一次 / " + row["last_evidence"])
                    if points := json.loads(row.get("misconceptions", "[]")):
                        st.caption("复习要点 / " + "、".join(points))
                st.caption("等级来自练习证据。尚无通过记录不代表不会。")
                if st.button(f"开始学习 / {subject}", width="stretch"):
                    preset = f"我想学{subject}"
                if subject == "列表":
                    st.caption("关联主题")
                    for related in ("推导式", "算法"):
                        if st.button("列表推导式" if related == "推导式" else "遍历的时间复杂度", key=f"related-{related}", width="stretch"):
                            preset = f"我想学{related}"
            if mode == "quick":
                st.caption("查看当前练习参考解法将记录为使用 4 级提示。")
            if remote:
                st.caption("会发送问题、附加代码、近期消息和学习摘要。请勿填写密钥或个人信息。")
        if history and st.button("清理聊天记录", key="clear-tutor-chat-visible",
                                 help="清空当前对话，其他对话、成绩和作品会保留。"):
            confirm_clear_chat(store, channel)
    new_explanation = st.session_state.pop("new-explanation", False) and last.get("explanation")
    thread = conversation(autoscroll=not new_explanation)
    with thread:
        if len(history) >= 64:
            st.caption("当前显示最近 64 条消息。")
        if not history:
            st.html('<div class="mentor-empty">选择下方问题，或贴出代码和报错。</div>')
        previous = None
        for msg in history:
            previous = time_marker(msg.get("created_at"), previous)
            with message(msg["role"]):
                if msg["role"] == "user":
                    if msg["content"]:
                        st.text(msg["content"])
                else:
                    meta, _, body = msg["content"].partition("\n\n")
                    if meta.startswith("**") and meta.endswith("**") and " · " in meta and body:
                        st.caption(display_label(meta[2:-2]))
                        st.markdown(display_reply(body))
                    else:
                        st.markdown(display_reply(msg["content"]))
                if msg.get("code"):
                    st.code(msg["code"], language="python")
                if msg.get("guide", {}).get("references"):
                    links = "　/　".join(f"[{r['title']}]({r['url']})" for r in msg["guide"]["references"])
                    with st.expander("参考资料"):
                        st.caption("Python 官方文档　" + links)
                key = msg.get("exercise_id")
                if msg["role"] == "assistant" and key in bank:
                    st.button("打开练习并作答", key=f"chat-exercise-{msg['id']}",
                              on_click=open_exercise, args=(key, exercise_hint_level(history, key)))
        if last.get("mode") == "debug":
            render_chat_tools(store, history, active, mode, channel)
    if new_explanation:
        show_explanation_start()
    code_key = f"chat-code-{store.uid}-{channel}"
    if st.session_state.pop(f"clear-{code_key}", False):
        st.session_state[code_key] = ""
    with st.container(horizontal=True, key="mentor-actions"):
        with st.popover("已附加代码" if st.session_state.get(code_key) else "附加代码"):
            code = st.text_area("本轮附加代码", height=180, max_chars=12000,
                                placeholder="粘贴代码后，在聊天输入框发送问题。", key=code_key)
        if not history:
            for prompt in ("讲讲列表推导式", "帮我排查报错", "出一道循环练习"):
                if st.button(prompt):
                    preset = prompt
        elif active:
            hint_label = "查看参考解法" if mode == "quick" else "给个提示"
            if st.button(hint_label):
                preset = hint_label
            if st.button("再来一道同类题"):
                preset = "再来一道同类题"
            if st.button("难一点"):
                preset = "来一道难一点的同类题"
        elif last.get("topic") and last.get("mode") in ("concept", "model", "debug"):
            if last["mode"] == "concept" and (mode != "guided" or level != 1):
                if st.button("再详细一点"):
                    preset = "再详细一点"
                if st.button("再举个例子"):
                    preset = "再举个例子"
            if st.button("我卡住了"):
                preset = "我卡住了，给个提示"
            if st.button(f"练一练 / {last['topic']}"):
                preset = f"出一道{last['topic']}练习"
    with st.container(key="mentor-rail"):
        st.html('<button class="mentor-rail-toggle" type="button" aria-expanded="false">课程与导师工具</button>')
        skill = topic or focus["topic"]
        lesson = BY_SKILL.get(skill)
        with st.container(key="panel-thread"):
            st.subheader("本次对话" if topic else "推荐学习")
            st.write(f"**{skill}**　/　{mode_names[mode]}")
            if lesson:
                st.caption(lesson["summary"])
                st.button("打开课程", key="chat-lesson", icon=":material/arrow_forward:", icon_position="right",
                          on_click=open_lesson, args=(lesson["id"],), width="stretch")
        with st.container(key="panel-mentor-links"):
            st.subheader("导师工具")
            for dest, label, symbol in (("在线编程", "写代码与追踪变量", "code"),
                                         ("智能练习", "开始一组练习", "edit_note"),
                                         ("学习报告", "查看学习进度", "monitoring")):
                st.button(label, icon=f":material/{symbol}:", key="chat-go-"+TO_QUERY[dest],
                          on_click=select_page, args=(dest,), width="stretch")
    if conflict_key in st.session_state:
        with thread:
            st.warning("另一个窗口已更新对话。请核对新消息后，再决定是否发送。")
            draft = st.session_state[conflict_key]
            st.text(draft[0])
            if draft[1]:
                st.code(draft[1], language="python")
            if st.button("放弃这条草稿"):
                del st.session_state[conflict_key]
                st.rerun()
            resend = st.button("按最新对话重新发送", key="resend-turn")
        if not resend:
            return
        text, code = draft
    else:
        text = st.chat_input("输入问题或代码…", max_chars=4000, key="chat-input-"+channel)
    if preset:
        text, code = preset, ""
    if not text or not text.strip():
        return
    if seen != previous_id:
        st.session_state[conflict_key] = (text, code)
        st.rerun()
    if not code and (restored := restore_handoff(text, bank)):
        st.session_state.pop(conflict_key, None)
        store.chat(channel, "assistant", "**已从摘要恢复**\n\n" + restored.response,
                   exercise_id=restored.exercise_id, hint_level=store.hint_depth(restored.exercise_id), guide=restored.guide)
        st.rerun()
    original = (text, code)
    text, code = split_source(text.strip(), code)
    with thread:
        with message("user"):
            if text:
                st.text(text)
            if code:
                st.code(code, language="python")
        with message("assistant"):
            st.html(loading_markup("正在思考", thinking=True))
    description = f"当前水平 {profile['level']}，目标 {profile['goal']}"
    earlier = conversation_topics(history[:-8], bank)
    if earlier:
        description += "。先前讨论过" + "、".join(earlier)
    explicit = infer_topic(text)
    if explicit in GRAPH:
        name = infer_subskill(text, code, explicit)
        if name == GRAPH[explicit][0] and not code:
            name = TRACK_SKILLS.get(explicit, name)
        focus = store.focus_skill(explicit, name)
    context = context_from(text, code, level=level, history=history, profile=description,
                           memory=store.learning_memory(), learner=profile["level"], mode=mode,
                           skill_state=focus if store.auto_memory() else {})
    product_reply = (product_response(text, st.session_state.get("page", "AI 编程导师"), store)
                     if not code and is_product_question(text) else None)
    intent = route_intent(text, bool(code.strip()), history)
    if intent == "analyst":
        attempts = store.attempt_overview()
        summary = f"共提交 {len(attempts)} 次，通过 {sum(x['passed'] for x in attempts)} 次。"
        context.report = summary + store.activity_summary() + "。"
        context.report += "\n\n" + " / ".join(f"{label} {ok}/{n}" for label, (ok, n) in store.learning_indicators().items() if n)
    elif intent == "planner":
        tasks = [t for t in store.schedule() if t["day"] == date.today().isoformat()]
        context.plan = f"每天计划学习 {profile['minutes']} 分钟。" + (
            "今天剩余安排为 " + "、".join(f"{TITLES[t['kind']]} {task_title(t, bank)} {t['minutes']} 分钟" for t in tasks)
            if tasks else "今天的任务已完成。")
    elif intent == "question":
        topics = conversation_topics(history, bank)
        topic = infer_topic(text) or (topics[0] if topics else None)
        if not topic and (recommended := new_question(store)):
            topic = recommended["skill"]
        target = focus if focus["topic"] == topic else store.focus_skill(topic)
        context.exercise = select_quiz(bank, history, topic, profile["level"], store.mastery(), text, active, target)
        if context.exercise and "生成" in text and model_key():
            template = context.exercise
            context.exercise, context.quiz_provider = generate_question(
                topic, template["level"], template["category"], bank,
                avoid=[m.get("exercise_id") for m in history[-16:]], save=store.save_question)
    elif active and intent in ("teacher", "reviewer") and not text.startswith(("我想学", "讲讲", "什么是", "请讲讲", "给我讲讲")):
        topic = infer_topic(text)
        if not code and (text in active.get("choices", []) or text == active["solution"] and "tests" not in active):
            intent = "teacher"
            context.exercise = active
        elif intent == "reviewer" or not topic or topic in active["skills"]:
            context.exercise = active
    if product_reply:
        content, role = product_reply
        reply = AgentResult(role, content, "产品使用指南",
                            guide={"mode": "product_guide", "topic": topic})
    else:
        reply = dispatch(context, intent)
    label = "练习引导" if reply.exercise_id and reply.role == "teacher" else ROLE_NAMES[reply.role]
    if mode != "guided" and intent in ("teacher", "reviewer"):
        label = mode_names[mode]
    strength = reply.guide.get("strength")
    if reply.guide.get("explanation") and mode == "guided":
        label = "知识讲解"
    detail = " · " + LEVEL_NAMES[strength] if strength and mode == "guided" and not reply.guide.get("explanation") else ""
    saved = store.chat_turn(channel, text, code, f"**{label} · {reply.provider}{detail}**\n\n{reply.response}",
                            previous_id=previous_id, exercise_id=reply.exercise_id,
                            hint_level=reply.hint_level, guide=reply.guide)
    if not saved:
        st.session_state[conflict_key] = original
        st.rerun()
    st.session_state.pop(conflict_key, None)
    if intent == "question" and reply.exercise_id:
        st.session_state.setdefault(f"chat-started-{channel}", {})[reply.exercise_id] = time.monotonic()
    if reply.guide.get("explanation"):
        st.session_state["new-explanation"] = True
    if not preset:
        st.session_state[f"clear-{code_key}"] = True
    st.rerun()


def render_practice(store, focused=None):
    page_header("智能练习", "跨主题练习，优先安排到期错题和未做过的题目。")
    if worksheet(store, focused=focused):
        return
    bank = store.bank()
    if focused in bank:
        st.session_state.update(filter_kind="全部题型", filter_group="全部主题",
                                filter_level="全部难度", chosen_exercise=focused)
    with st.expander("调整练习", expanded=False):
        col1, col2, col3 = st.columns(3)
        col1.selectbox("题型", ["全部题型", *KINDS], key="filter_kind")
        col2.selectbox("主题", ["全部主题", *GROUPS], key="filter_group")
        col3.selectbox("难度", ["全部难度", "1", "2", "3"], key="filter_level")
    kind = st.session_state.get("filter_kind", "全部题型")
    group = st.session_state.get("filter_group", "全部主题")
    level = st.session_state.get("filter_level", "全部难度")
    subset = {key: q for key, q in bank.items() if (kind == "全部题型" or q["kind"] == kind)
              and (group == "全部主题" or q["category"] == group)
              and (level == "全部难度" or str(q["level"]) == level)}
    if not subset:
        st.info("没有符合这些条件的题目，请放宽题型、主题或难度。")
        return
    if st.session_state.get("chosen_exercise") not in subset:
        st.session_state.chosen_exercise = next(iter(subset))
    choice = st.selectbox("选择题目", list(subset), key="chosen_exercise",
                          format_func=lambda key: display_label(subset[key]["title"]))
    render_exercise(store, subset[choice])


def render_exercise(store, q):
    key = q["id"]
    state = st.session_state
    st.caption(f"题目　{q['kind']}　/　{q['category']}　/　难度 {q['level']}")
    if state.get("current_task") != key or state.get("practice_day") != date.today().isoformat():
        state.practice_day = date.today().isoformat()
        state.current_task = key
        state.started = time.monotonic()
        hinted_key, depth = state.pop("practice_hints", (None, 0))
        state.hint_count = max(store.hint_depth(key), depth if hinted_key == key else 0)
        store.note_hint(key, state.hint_count)
        state.pop("last_result", None)
        state.pop("review", None)
    coding = "tests" in q
    if coding:
        left, right = st.columns([5, 6], gap="large")
    else:
        left, right = st.container(), st.container()
    with left:
        render_card(q)
        if coding:
            st.caption("按上方样例实现函数或类。试跑只检查公开样例，正式提交会记录成绩。")
        count = state.hint_count
        with st.expander(f"需要提示？　当前 {count} / 4", expanded=False):
            st.caption("先试着写下你的思路。每次只展开一条线索。")
            if st.button(f"给我第 {min(4, count + 1)} 条提示", disabled=count >= 4, key=f"hint-btn-{key}"):
                state.hint_count += 1
                store.note_hint(key, state.hint_count)
                st.rerun()
            for hint in hints_for(q)[:state.hint_count]:
                st.info(hint)
        if state.hint_count:
            st.caption("当天同题保留最高提示等级，切换题目或刷新后仍有效。最后一步请自己完成。")
    with right:
        if coding:
            source, stdin = editor_fields(key, q.get("starter", ""))
            a, b, c = st.columns([1.2, 1.4, .7])
            preview = a.button("试跑样例", key=f"sample-{key}", help="只检查公开样例，不记录成绩")
            submit = b.button("提交评测", type="primary", key=f"submit-{key}",
                              help="运行完整评测并记录本次结果")
            if c.button("重置", key=f"reset-{key}"):
                reset_editor(key)
            if preview or submit:
                if not source.strip():
                    st.warning("请先写入代码。")
                    return
                findings, _ = analyze_source(source)
                st.caption(" ".join(findings))
                state.pop("last_result", None)
                state.pop("review", None)
                seconds = int(time.monotonic() - state.started)
                try:
                    with execution_status("正在隔离容器中运行…"):
                        result = evaluate(q, source, stdin=stdin, public_only=preview)
                except (SandboxUnavailable, ValueError) as exc:
                    st.warning(str(exc))
                    return
                if submit:
                    result = save_attempt(store, "single", q, source, result, state.hint_count, seconds, stdin)
                    if result is None:
                        return
                    state.started = time.monotonic()
                state.last_result = (source, stdin, result, preview)
        else:
            if q["kind"] in ("单选题", "判断题"):
                value = st.radio("选择答案", q["choices"], key=f"answer-{key}", index=None)
            elif q["kind"] == "多选题":
                value = st.multiselect("选择所有正确答案", q["choices"], key=f"answer-{key}")
            else:
                value = st.text_input("填写答案", key=f"answer-{key}")
            if st.button("提交答案", type="primary", key=f"submit-{key}"):
                if not value or isinstance(value, str) and not value.strip():
                    st.warning("请先填写答案。")
                    return
                result = score_concept(q, value)
                answer_text = ";".join(value) if isinstance(value, list) else value
                result = save_attempt(store, "single", q, answer_text, result, state.hint_count,
                                      int(time.monotonic() - state.started))
                if result is None:
                    return
                state.started = time.monotonic()
                if result["passed"]:
                    st.success(result["feedback"])
                else:
                    st.error("本次未答对，已记入错题本。" + result["feedback"])
    if coding and state.get("last_result"):
        old_source, old_stdin, result, preview = state.last_result
        if source != old_source or stdin != old_stdin:
            st.caption("代码或输入已修改，下方保留上次结果。请重新运行以更新。")
        show_result(store, q, old_source, result, preview)


def render_special_training(store):
    page_header("专项训练")
    if worksheet(store, special=True):
        return
    st.caption("按知识点选题。模型不可用或题目未通过校验时，使用本地题库。")
    mastery = store.mastery()
    skills = sorted({skill for q in BANK.values() for skill in q["skills"]})
    default = next((r["topic"] for r in mastery if r["topic"] in skills), "语法")
    left, middle, right = st.columns(3)
    skill = left.selectbox("专项知识点", skills, index=skills.index(default), key="special-single-skill")
    target = next((r["current_level"] for r in mastery if r["topic"] == skill), store.profile()["level"])
    level = middle.selectbox("目标难度", [1, 2, 3], index=max(0, min(2, target - 1)),
                             key=f"special-level-{skill}")
    categories = [name for name, _ in Counter(q["category"] for q in BANK.values()
                                              if skill in q["skills"]).most_common()]
    category = right.selectbox("题目主题", categories, key=f"special-category-{skill}")
    selection = (skill, level, category)
    if st.session_state.get("special_selection") != selection:
        st.session_state.special_selection = selection
        st.session_state.pop("special_question", None)
    old = st.session_state.get("special_question")
    bank = store.bank()
    if st.button("换一道专项题" if old else "生成专项题", type="primary", key="generate-special"):
        try:
            with loading("正在选题并核对答案…"):
                question, provider = generate_question(skill, level, category, bank,
                                                       avoid=[old], save=store.save_question)
            if old == question["id"]:
                provider += " · 该主题当前只有这一道匹配题，可再练一次"
                st.session_state.pop("current_task", None)
            st.session_state.special_question = question["id"]
            st.session_state.special_provider = provider
            st.rerun()
        except ValueError as exc:
            st.warning(str(exc))
    if old in bank:
        st.caption(display_label(st.session_state.special_provider))
        render_exercise(store, bank[old])


def editor_fields(key, initial):
    revision = st.session_state.get("revision-" + key, 0)
    suffix = f"{key}-{revision}"
    with st.container(key="mobile-code-ace"):
        source = st_ace(value=initial, language="python", theme="github", key="code-" + suffix,
                        height=300, auto_update=True, font_size=16, tab_size=4, show_gutter=True)
        code_tools()
    stdin = st.text_area("标准输入", height=85, key="stdin-" + suffix,
                         placeholder="每次 input() 读取一行，按需填写", max_chars=32000)
    input_budget(stdin)
    return source or "", stdin


def reset_editor(key):
    version = "revision-" + key
    st.session_state[version] = st.session_state.get(version, 0) + 1
    st.session_state.pop("last_result", None)
    st.session_state.pop("review", None)
    st.rerun()


def render_editor():
    page_header("在线编程", "试跑不计分。代码在禁网的独立 Docker 容器中运行，运行后删除容器。")
    left, right = st.columns([1.55, 1], gap="medium")
    with left.container(key="panel-editor"):
        st.subheader("Python 代码")
        source, stdin = editor_fields("free", "")
        with st.container(horizontal=True, key="editor-actions"):
            run = st.button("安全运行", type="primary", icon=":material/play_arrow:")
            analyze = st.button("静态检查")
            trace = st.button("追踪变量")
            if st.button("算法可视化", key="editor-visual", disabled=not source.strip(),
                         help="将代码和输入复制到“我的代码”，由你决定何时运行"):
                use_code(source, stdin)
                select_page("算法可视化")
                st.rerun()
            if st.button("清空代码与输入"):
                reset_editor("free")
    with right.container(key="panel-output"):
        st.subheader("运行与检查结果")
        if trace:
            render_trace(source, stdin)
        elif run or analyze:
            _editor_result(source, stdin, run)
        else:
            st.caption("点击安全运行查看输出，或用追踪变量逐行观察值的变化。")


def _editor_result(source, stdin, run):
    if not source.strip():
        st.warning("请先输入代码。")
        return
    findings, skills = analyze_source(source)
    st.write(" ".join(findings))
    if skills:
        st.caption("相关知识点　" + "、".join(skills))
    if run:
        try:
            with execution_status("运行中…"):
                result = DockerSandbox().run(source, stdin)
        except (SandboxUnavailable, ValueError) as exc:
            st.warning(str(exc))
            return
        st.caption(f"含容器启动用时 {result.elapsed:.2f} 秒")
        if result.stdout:
            st.code(result.stdout, language="text")
        if result.stderr:
            st.code(result.stderr, language="text")
        if result.returncode:
            st.error(f"程序退出码 {result.returncode}")
        elif not result.stdout:
            st.success("运行完成，没有标准输出。")


def render_mistakes(store):
    page_header("我的错题本")
    due_only = st.checkbox("只显示今天到期的错题", key="mistakes-due-only")
    rows = store.list_mistakes(due_only=due_only)
    due = [x for x in rows if not x["mastered"] and (not x["due"] or x["due"] <= date.today().isoformat())]
    st.metric("今日到期及逾期", len(due))
    bank = store.bank()
    if not rows:
        with st.container(key="panel-empty-mistakes"):
            st.write("今天没有到期的错题。" if due_only else "完成练习后，错题和提交时的代码会自动保存在这里。")
            st.button("开始智能练习", on_click=select_page, args=("智能练习",), type="primary")
        return
    for row in rows:
        with st.expander(f"{display_label(row['title'])}　/　{row['error_type']}　/　{'已掌握' if row['mastered'] else '待复习'}"):
            st.write(row["root_cause"])
            st.caption(f"下次复习：{row['due'] or '今天'}　知识点：{'、'.join(json.loads(row['skills_json']))}")
            if row["source"]:
                st.code(row["source"], language="python")
            if row["detail"]:
                st.caption(row["detail"])
            st.markdown(f"[复习知识点：{row['course_title']}]({row['course_url']})")
            current = bank.get(row["exercise_id"])
            related = related_questions(bank, current) if current else []
            if related:
                st.markdown("**关联练习**")
                for question in related:
                    name = exercise_skill(question, question["skill"])
                    same = current["skill"] == question["skill"] and exercise_skill(current, current["skill"]) == name
                    st.caption(f"{'同一子技能' if same else '相关内容'} / {question['skill']} / {name} / 难度 {question['level']}")
                    st.button(f"练习 / {display_label(question['title'])}", key=f"variant-{row['id']}-{question['id']}",
                              on_click=open_exercise, args=(question["id"],))
            if not row["mastered"] and row["exercise_id"] in bank:
                st.button("打开题目重练", key=f"retry-{row['id']}",
                          on_click=open_exercise, args=(row["exercise_id"],))
            if st.button("标记已掌握" if not row["mastered"] else "恢复待复习", key=f"master-{row['id']}"):
                store.mark_mastered(row["id"], not bool(row["mastered"]))
                st.rerun()


def render_plan(store):
    page_header("学习路线")
    p = store.profile()
    if not p["assessed"]:
        st.info("到个人中心完成目标和时间设置后生成学习路线。")
        return
    st.caption(f"学习目标：{p['goal']}　/　每天约 {p['minutes']} 分钟")
    daily_tasks(store, future=True)
    st.markdown("#### 课程与先修知识")
    done = 0
    for entry in store.plan():
        lesson = lesson_by_id(entry["lesson"])
        if not lesson:
            continue
        done += bool(entry["done"])
        status = "已完成" if entry["done"] else f"建议日期 {entry['due']}"
        with st.container(key="panel-route-" + lesson["id"]):
            st.write(f"**{display_label(lesson['title'])}**　{status}　/　{lesson['minutes']} 分钟")
            prereqs = NEEDS[TOPICS[lesson["id"]]]
            st.caption(("建议先学 " + "、".join(prereqs) + "　/　" if prereqs else "") + lesson["summary"])
            learn, finish = st.columns(2)
            learn.button("复习本节" if entry["done"] else "进入课程", key=f"read-{lesson['id']}",
                         on_click=open_lesson, args=(lesson["id"],))
            if not entry["done"]:
                finish.button("完成本节", key=f"plan-{lesson['id']}", on_click=store.complete, args=(lesson["id"],))
    st.progress(done / max(1, len(store.plan())), text=f"课程完成 {done}/{len(store.plan())}")


def render_report(store):
    page_header("学习报告")
    history = store.attempt_overview()
    mastery = store.mastery(details=True)
    indicators = store.learning_indicators()
    if mastery:
        with st.container(key="panel-recommend"):
            st.markdown("#### 下一步练什么")
            topics = {r["topic"]: r for r in mastery}
            topic = st.selectbox("已练主题", list(topics), key="report-topic")
            record = topics[topic]
            st.caption(f"当前证据分 {record['score']:g} / 100　/　已独立通过 {record['covered']} / 4 项子技能")
            bank = store.bank()
            hinted = {r["exercise"] for r in store.rows(
                "SELECT exercise FROM practice_help WHERE uid=? AND day=date('now','localtime')")}
            for i, detail in enumerate(record["details"]):
                title, action = st.columns([2, 1], vertical_alignment="center")
                label, key = next_practice(topic, detail, bank, history, hinted)
                title.progress(detail["score"], text=f"{detail['name']}　/　{detail['score']} 分")
                if key:
                    action.button(label, key=f"report-practice-{i}", on_click=open_exercise,
                                  args=(key,), help=display_label(bank[key]["title"]), width="stretch")
                else:
                    action.caption(label)
                if key in hinted:
                    title.caption("今天已看过这题的提示。明天再答可记录独立完成。")
    st.markdown("#### 学习指标")
    metrics = list(indicators.items())
    for offset in range(0, len(metrics), 3):
        columns = st.columns(3)
        for col, (name, (ok, total)) in zip(columns, metrics[offset:offset + 3]):
            col.metric(name, f"{ok/total:.0%}" if total else "—")
            col.caption(f"{ok} / {total}" if total else "暂无记录")
    st.caption("复习保持率看首次独立答对。最终通过允许使用提示。当日纠错率看首次答错题目当天最后一次是否通过。")
    with st.expander("查看掌握证据与计分规则"):
        st.write("每个主题由四个子技能平分。每项仅有提示下通过得 25 分，独立通过得 60 分，独立通过另一题再加 25 分，到期或跨日独立复习通过加 15 分。只统计主考主题，同日重复不加分，答错需重新验证。")
        st.caption("分数反映目前收集的证据。尚未练到的内容不代表你不会。")
        for row in mastery:
            st.write(f"**{row['topic']}**　独立覆盖 {row['covered']}/4 项　/　不同题目独立通过 {row['unique_passes']} 道　/　待纠正 {row['unresolved']} 道")
    if store.rows("SELECT 1 FROM skill_state WHERE uid=? LIMIT 1"):
        skills = st.expander("查看子技能学习记录", on_change="rerun")
        if skills.open:
            rows = store.skill_states()
            skills.dataframe([{"主题": r["topic"], "子技能": r["subskill"], "等级": r["level"],
                           "独立通过": r["independent_checks"], "变式通过": r["transfer_checks"],
                           "复习要点": "、".join(json.loads(r["misconceptions"])),
                           "下一步": ACTIONS.get(r["next_action"], "练习")} for r in rows], hide_index=True, width="stretch")
    times = store.times()
    saved = store.project_progress()
    if not history and not mastery and not saved:
        st.caption("暂无练习成绩。完成一组题目后，这里会显示正确率和掌握情况。")
        st.button("开始第一组练习", key="first-report-practice", type="primary",
                  on_click=select_page, args=("智能练习",))
    if not history and not mastery and not times and not saved:
        return
    if saved:
        with st.expander("我的作品与进度"):
            st.caption("只统计作品集中的当前版本，项目成绩与练习成绩分开。")
            for key, row in saved.items():
                if key in PROJECT_BY_ID:
                    status = "输出达标" if row["verified"] else "待改进" if row["checked"] else "待运行"
                    st.button(f"{display_label(PROJECT_BY_ID[key].title)} / {status}", key="report-build-"+key,
                              on_click=open_project, args=(key,))
    if history:
        daily = daily_summary(history)
        for metric in ("提交次数", "正确率"):
            st.markdown(f"**每日{metric}**")
            trend_chart(daily, metric)
        accuracy = sum(r["passed"] for r in history) / len(history)
        st.metric("累计提交", len(history), f"正确率 {accuracy:.0%}")
        fields = ("created_at", "exercise_id", "passed", "score", "seconds", "hints")
        st.dataframe(pd.DataFrame.from_records(history, columns=fields), hide_index=True, width="stretch")
        if counts := store.mistake_counts():
            bar_chart(counts, "错误类型", "错题数", horizontal=True)
    if mastery:
        mastery_chart(mastery)
    if times:
        st.write(f"累计学习时长：{sum(times.values()) // 60} 分钟")


def render_profile(store):
    p = store.profile()
    page_header("个人中心")
    with st.form("profile"):
        level = st.select_slider("当前水平", options=[1, 2, 3, 4], value=max(1, min(4, p["level"] or 1)),
                                 format_func=lambda x: ["", "零基础", "初级", "中级", "高级"][x])
        goal = st.selectbox("学习目标", GOALS, index=GOALS.index(p["goal"]) if p["goal"] in GOALS else 0)
        minutes = st.slider("每天可学习时间（分钟）", 10, 180, max(10, min(180, p["minutes"] or 30)), step=5)
        if st.form_submit_button("保存并更新学习路线", type="primary"):
            store.configure(level, goal, minutes)
            st.success("已更新学习计划。")
    st.divider()
    with st.container(key="panel-memory"):
        if result := store.assessment():
            st.caption(f"首次测评答对 {result['correct']}/{result['total']} 题，初始等级 {result['level']}。")
        st.write("**导师记忆**")
        automatic = st.checkbox("使用学习记录自动更新摘要", value=store.auto_memory(), key="use_auto_memory")
        if automatic:
            st.caption(store.activity_summary())
        st.caption("关闭自动更新后，导师只使用你保存的备注和基本档案。在这里清除全部对话与长期记忆会同时关闭自动更新，成绩仍会保留。")
        note = st.text_area("可自行编辑", value=store.memory(), key="memory_editor")
        if st.button("保存记忆"):
            store.save_memory(note, automatic)
            st.success("已保存。")
        with st.popover("管理对话与记忆"):
            st.caption("同时删除当前档案的导师对话和长期记忆，保留练习成绩与作品。此操作无法撤销。")
            if st.button("清除对话与长期记忆"):
                store.clear_memory()
                for key in list(st.session_state):
                    if key.startswith(("seen-", "conflict-", "chat-code-", "chat-started", "mentor-channel")):
                        st.session_state.pop(key, None)
                st.session_state.pop("memory_editor", None)
                st.session_state.pop("use_auto_memory", None)
                st.rerun()
    st.divider()
    with st.container(key="panel-clear"):
        st.write("**清除全部学习数据**")
        st.caption("这会删除本账号的题目提交、代码、作品集、错题、路线、统计、对话和长期记忆，账号本身会保留。")
        confirm = st.checkbox("我确认清除当前账号的全部学习数据", key="confirm-clear-learning")
        if st.button("清除全部学习数据", disabled=not confirm, key="clear-learning-data"):
            store.clear_learning_data()
            uid = store.uid
            st.session_state.clear()
            st.session_state.uid = uid
            st.rerun()


def render_settings():
    page_header("系统设置")
    store = store_for(st.session_state.uid)
    local = store.local_only()
    with st.container(key="panel-privacy"):
        st.subheader("模型与隐私")
        st.toggle("仅在本机辅导", value=local, key="local-model-only",
                  on_change=lambda: store.set_local_only(st.session_state["local-model-only"]))
        if local:
            st.caption("当前档案的对话、评测讲解和出题仅使用本地功能。")
        else:
            st.caption("配置模型后，辅导请求可能发送问题、代码、近期消息、评测和学习摘要。")
        metrics = st.session_state.get("model-metrics", {})
        st.caption(f"本次登录　请求 {metrics.get('calls', 0)} 次　失败 {metrics.get('errors', 0)} 次　"
                   f"已报告用量 {metrics.get('tokens', 0)} tokens")
        if metrics.get("unknown"):
            st.caption(f"另有 {metrics['unknown']} 次请求未返回用量。")
    with st.container(key="panel-environment"):
        ok, message = DockerSandbox().status()
        (st.success if ok else st.warning)(display_label(message))
        st.write(f"API Key：{'已配置' if os.getenv('OPENAI_API_KEY', '').strip() else '未配置，使用本地辅导'}")
        st.write(f"模型：{os.getenv('OPENAI_MODEL', 'gpt-4o-mini')}")
        st.write(f"Python 题目：{sum('tests' in x for x in BANK.values())} 道编程题，概念题：{sum('tests' not in x for x in BANK.values())} 道")
        active, waiting = RUNS.counts()
        st.write(f"课程 {len(LESSONS)} 节　/　正在运行 {active} 个程序　/　排队 {waiting} 个")
        st.caption("全机最多等待 12 个任务，每个任务最多排队 30 秒。")
        st.button("刷新运行状态")
    st.info("学生代码只在禁网、只读、非管理员 Docker 容器中运行。应用独立比对返回值与预期答案。每次最多使用 192 MB 内存、0.5 个 CPU 核心和 48 个进程，同时最多运行两个容器。")
    st.caption("适用于本机学习。程序可以读取传入的测试数据，不适合需要严格保密的在线考试。Docker 不可用时保留静态检查和概念练习。")
    if not ok:
        st.code("docker pull python:3.12-slim", language="powershell")
    st.markdown("API 设置见项目中的 `.env.example`。")


def main():
    st.set_page_config(page_title="Python 智能编程辅导助手", page_icon="🐍", layout="wide")
    apply_theme()
    if not login_gate():
        return
    store = store_for(st.session_state.uid)
    with store.read_scope():
        status = store.session_status()
        with model_scope(bool(status["local_only"]), st.session_state.setdefault("model-metrics", {})):
            signed_in(store, status)


def signed_in(store, status):
    assessed = status["assessed"]
    today = date.today().isoformat()
    if assessed and st.session_state.get("schedule_day") != today:
        if store.refresh_plan():
            st.session_state.schedule_day = today
        else:
            st.warning("学习路线暂未更新，已有成绩保留。")

    record_activity(store)
    with st.sidebar:
        brand()
        if assessed:
            # A deep link initializes the session. Later callbacks (e.g. open_lesson)
            # choose the destination before this rerun, while the URL is still old.
            direct = FROM_QUERY.get(st.query_params.get("page"), "首页")
            page = st.session_state.setdefault("page", direct)
            if page not in NAV:
                page = "首页"
            if page != direct:
                select_page(page)
            for group, entries in NAV_GROUPS.items():
                st.html(f'<div class="mentor-group">{group}</div>')
                for entry in entries:
                    with st.container(key="rail-" + TO_QUERY[entry]):
                        st.button(entry, key=f"nav-page-{entry}",
                                  type="primary" if entry == page else "secondary",
                                  on_click=select_page, args=(entry,), width="stretch")
            if page != "AI 编程导师":
                st.session_state.pop("project_help", None)
        profile_card(st.session_state.uid)
        if st.button("退出当前档案", key="leave-account", width="stretch"):
            st.session_state.clear()
            st.rerun()
    if assessed:
        with st.container(key="mobile-bottom-nav"):
            for dest, label, icon_name in (("首页", "首页", "home"), ("知识学习", "学习", "menu_book"),
                                           ("AI 编程导师", "导师", "chat"), ("智能练习", "练习", "quiz"),
                                           ("个人中心", "我的", "person")):
                st.button(label, key="mobile-nav-" + TO_QUERY[dest], icon=f":material/{icon_name}:",
                          type="primary" if page == dest else "secondary",
                          on_click=select_page, args=(dest,), width="stretch")
        breadcrumb(next(group for group, pages in NAV_GROUPS.items() if page in pages),
                   page, bool(model_key()))
    if not assessed:
        render_assessment(store)
        return
    renderers = {
        "首页": lambda: render_dashboard(store),
        "AI 编程导师": lambda: render_chat(store),
        "知识学习": lambda: render_lessons(store, new_question, open_exercise, render_trace),
        "项目工坊": lambda: render_workshop(store, open_lesson),
        "智能练习": lambda: render_practice(store, st.session_state.pop("practice_question", None)),
        "在线编程": render_editor,
        "算法可视化": render_visualizer,
        "专项训练": lambda: render_special_training(store),
        "我的错题本": lambda: render_mistakes(store),
        "学习路线": lambda: render_plan(store),
        "学习报告": lambda: render_report(store),
        "个人中心": lambda: render_profile(store),
        "系统设置": render_settings,
    }
    # Keep the warning above the current view, including after a single-question submit.
    refresh = st.empty() if status["pending"] else None
    renderers[page]()
    if store.pending_plan():
        target = refresh if refresh is not None else st.empty()
        with target.container():
            st.warning("成绩已保存，学习路线待刷新。无需再次交卷。")
            if st.button("仅刷新学习路线", key="retry-plan"):
                if store.refresh_plan():
                    st.rerun()
                st.error("暂时无法刷新，请稍后重试。")
    view = (page, st.query_params.get("project") if page == "项目工坊" else None)
    if st.session_state.get("visible-page") != view:
        st.session_state["visible-page"] = view
        st.html("""<script>
          requestAnimationFrame(() => {
            document.querySelector('.stMain')?.scrollTo(0,0);
            if (window.matchMedia('(max-width: 980px)').matches) {
              document.querySelector('[data-testid="stSidebar"][data-collapsed="false"] [data-testid="stSidebarCollapseButton"] button')?.click();
            }
          });
        </script>""", unsafe_allow_javascript=True)


if __name__ == "__main__":
    main()
