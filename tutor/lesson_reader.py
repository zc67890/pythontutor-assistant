"""Course reader with direct links to the scheduled project and related practical case."""

from html import escape
from inspect import signature

import streamlit as st
from ui.theme import code_tools
from ui.components import execution_status, input_budget, display_label

from .knowledge import LESSONS, LESSON_BY_ID, TOPICS
from .lesson_guides import GUIDES
from .projects import PROJECT_BY_ID, PROJECT_FOR, CASE_FOR
from .workshop import open_project
from .curriculum import requirements
from .sandbox import DockerSandbox, SandboxUnavailable
from .skill_graph import GRAPH


PAGES = ("知识详解", "例题拆解", "动手实验", "课后自测")
NUMBERS = {lesson["id"]: i for i, lesson in enumerate(LESSONS, 1)}
LEVEL_NAMES = {1: "入门", 2: "进阶", 3: "综合"}
ALL = "全部主题"


def _keywords(lesson):
    key = lesson["id"]
    guide = GUIDES[key]
    core = " ".join((lesson["title"], TOPICS[key], *GRAPH[TOPICS[key]])).casefold()
    body = " ".join((core, lesson["summary"], guide.goal, *guide.notes, guide.pitfall,
                     guide.first.question, guide.first.source, guide.second.question,
                     guide.second.source, guide.challenge)).casefold()
    return core, body


INDEX = {lesson["id"]: _keywords(lesson) for lesson in LESSONS}


def search_lessons(category=ALL, query=""):
    terms = query.casefold().split()
    matches = []
    for key, (core, body) in INDEX.items():
        if category != ALL and category != LESSON_BY_ID[key]["category"]:
            continue
        if all(term in body for term in terms):
            matches.append(key)
    return sorted(matches, key=lambda k: -sum(term in INDEX[k][0] for term in terms))


def _select(key):
    st.session_state.reading_lesson = key
    st.session_state.reader_pick = key
    st.session_state.reader_section = PAGES[0]
    st.session_state.reader_jump = True


def open_lesson(key):
    st.session_state.page = "知识学习"
    st.session_state.lesson_filter = ALL
    st.session_state.lesson_search = ""
    _select(key)


def _change_section(section, example=None):
    st.session_state.reader_section = section
    st.session_state.reader_jump = True
    if example is not None:
        st.session_state.reader_example = example


def _picker(store, completed):
    state = st.session_state
    categories = [ALL, *dict.fromkeys(item["category"] for item in LESSONS)]
    category = st.selectbox("按主题筛选", categories, key="lesson_filter")
    query = st.text_input("搜索课程", placeholder="输入 range、切片、递归…",
                              max_chars=80, key="lesson_search")
    keys = search_lessons(category, query)
    if not keys:
        st.selectbox("选择课程", [], placeholder="没有匹配的课程", disabled=True)
        st.info("当前主题下没有找到相关课程。可以换个关键词，或查看全部主题。")
        st.button("清除筛选", on_click=open_lesson, args=(state.get("reading_lesson", "basics"),))
        return None, []
    preferred = state.get("reading_lesson")
    if not preferred and st.query_params.get("page") == "learn":
        preferred = st.query_params.get("lesson")
    if preferred not in NUMBERS:
        preferred = next((row["lesson"] for row in store.plan()
                          if not row["done"] and row["lesson"] in NUMBERS), "basics")
    if preferred not in keys or (query.strip() and state.get("last_search") != query):
        preferred = keys[0]
    if state.get("reader_pick") not in keys or state.get("last_search") != query:
        state.reader_pick = preferred
    state.last_search = query

    def label(k):
        suffix = "  ✓" if k in completed else ""
        return f"{NUMBERS[k]:02d}　{display_label(LESSON_BY_ID[k]['title'])}{suffix}"

    chosen = st.selectbox(f"选择课程 / {len(keys)} 节", keys, format_func=label, key="reader_pick")
    if chosen != state.get("reading_lesson"):
        state.reader_section = PAGES[0]
        state.reader_last_example = 1
    state.reading_lesson = chosen
    if st.query_params.get("page") != "learn" or st.query_params.get("lesson") != chosen:
        st.query_params.update(page="learn", lesson=chosen)
    return chosen, keys


def _header(lesson, guide, done):
    key = lesson["id"]
    status = "　/　已完成" if done else ""
    st.html(f"""
    <style>
        .py-lesson-head {{scroll-margin-top:2rem; color: var(--mentor-ink)}}
        .py-lesson-head .meta {{color:var(--mentor-accent);font-size:13px}}
        .py-lesson-head .title {{font-size:24px;line-height:1.4;font-weight:700;margin:.35rem 0}}
        .py-lesson-head .goal {{color:var(--mentor-muted);line-height:1.65}}
        .st-key-reader-notes p {{line-height:1.85}}
        .st-key-reader-notes .note-name {{
            font-size:16px; font-weight:650; display:flex; align-items:center; gap:.6rem
        }}
        .st-key-reader-notes .note-name span {{
            display:inline-block; padding:.18rem .46rem; border-radius:4px;
            background:var(--lilac);color:var(--violet-ink); font:600 16px/1.5 monospace
        }}
        .st-key-reader-work textarea {{font: 16px/1.6 Consolas,monospace;tab-size:4}}
        @media (max-width:640px){{
            .py-lesson-head {{padding:1rem}}
            .py-lesson-head .title {{font-size:16px}}
        }}
    </style>
    <div class="py-lesson-head">
        <div class="meta">第 {NUMBERS[key]:02d} 课　/　{escape(lesson['category'])}　/　{LEVEL_NAMES[lesson['level']]}　/　约 {lesson['minutes']} 分钟{status}</div>
        <div class="title" role="heading" aria-level="3">{escape(display_label(lesson['title']))}</div>
        <div class="goal">{escape(guide.goal)}</div>
    </div>
    """)
    # Only jump on explicit navigation from lower down the page. No student content enters this script.
    if st.session_state.pop("reader_jump", False) and "unsafe_allow_javascript" in signature(st.html).parameters:
        st.html("""<script>
          requestAnimationFrame(() => document.querySelector('.py-lesson-head')?.scrollIntoView());
        </script>""", unsafe_allow_javascript=True)


def _notes(key, guide):
    with st.container(key="reader-notes"):
        for i, (title, note) in enumerate(zip(GRAPH[TOPICS[key]], guide.notes, strict=True), 1):
            st.html(f'<div class="note-name" role="heading" aria-level="4"><span>{i:02d}</span>{escape(title)}</div>')
            st.markdown(note)
        st.warning("**容易出错的地方**　" + guide.pitfall)
    st.button("看两个例题", on_click=_change_section, args=(PAGES[1],), type="primary")


def _examples(guide):
    st.caption("先预测输出，再展开解析。可以把任一示例带到动手实验中修改。")
    for i, ex in enumerate((guide.first, guide.second), 1):
        with st.container(border=True):
            st.markdown(f"**例 {i}　{ex.question}**")
            if ex.stdin:
                st.caption("标准输入")
                st.code(ex.stdin, language="text")
            st.code(ex.source, line_numbers=True, wrap_lines=True)
            with st.expander(f"查看例 {i} 的输出与推理"):
                st.code(ex.output, language="text")
                st.markdown(ex.reasoning)
            st.button(f"动手改例 {i}", on_click=_change_section, args=(PAGES[2], i))


def _restore(key, num):
    state = st.session_state
    state.get("reader_drafts", {}).pop((key, num), None)
    original = GUIDES[key].first if num == 1 else GUIDES[key].second
    state[f"reader-code-{key}-{num}"] = original.source
    state[f"reader-stdin-{key}-{num}"] = original.stdin
    state.pop("reader_result", None)


def _lab(key, guide, render_trace):
    state = st.session_state
    state.setdefault("reader_example", state.get("reader_last_example", 1))
    num = st.radio("选择示例", (1, 2), format_func=lambda n: f"例 {n}", horizontal=True,
                   label_visibility="collapsed", key="reader_example")
    state.reader_last_example = num
    ex = guide.first if num == 1 else guide.second
    st.markdown(f"**{ex.question}**")
    st.caption("运行和追踪均使用 Docker，不计成绩。修改仅存在于当前网页会话中。")
    drafts = state.setdefault("reader_drafts", {})
    code, data = drafts.get((key, num), (ex.source, ex.stdin))
    state.setdefault(f"reader-code-{key}-{num}", code)
    state.setdefault(f"reader-stdin-{key}-{num}", data)
    with st.container(key="reader-work"):
        source = st.text_area("可编辑代码", key=f"reader-code-{key}-{num}",
                              height=min(460, max(164, 30 + 24 * len(ex.source.splitlines()))),
                              max_chars=12000)
        code_tools()
    if ex.stdin:
        stdin = st.text_area("标准输入", key=f"reader-stdin-{key}-{num}",
                             height=110, max_chars=8000)
    else:
        with st.expander("添加标准输入"):
            stdin = st.text_area("标准输入", key=f"reader-stdin-{key}-{num}",
                                 height=88, max_chars=8000)
    input_budget(stdin)
    drafts[key, num] = (source, stdin)
    run, trace, reset = st.columns(3)
    execute = run.button("运行示例", type="primary", width="stretch")
    inspect = trace.button("追踪变量", width="stretch")
    reset.button("还原本例", on_click=_restore, args=(key, num), width="stretch")
    current = (key, num, source, stdin)
    if execute or inspect:
        state.pop("reader_result", None)
        if not source.strip():
            st.warning("请填写代码，或点击“还原本例”。")
        elif inspect:
            render_trace(source, stdin)
        else:
            try:
                with execution_status("正在隔离容器中运行…"):
                    state.reader_result = (current, DockerSandbox().run(source, stdin))
            except (SandboxUnavailable, ValueError) as exc:
                st.warning(str(exc))
    saved = state.get("reader_result")
    if saved and saved[0] == current:
        result = saved[1]
        st.markdown("**本次实际输出**")
        if result.stdout:
            st.code(result.stdout, language="text", wrap_lines=True)
        if result.stderr:
            st.code(result.stderr[-2400:], language="text", wrap_lines=True)
        if result.returncode:
            st.warning(f"执行中断，退出码 {result.returncode}。可使用追踪变量查看出错位置。")
        elif not result.stdout:
            st.info("执行完毕，没有标准输出。试着用 print 显示一个值。")
        elif result.stdout.rstrip("\n") == ex.output:
            st.success("输出与原例一致。")
    with st.expander("对照原例的输出与推理"):
        st.code(ex.output, language="text")
        st.markdown(ex.reasoning)
    _challenge(guide)
    st.button("做课后自测", on_click=_change_section, args=(PAGES[3],))


def _challenge(guide):
    st.markdown("**换个条件试试**")
    st.markdown(guide.challenge)
    with st.expander("查看思路与核对方法"):
        st.markdown(guide.hint)


def _check(key, guide, practice, open_exercise):
    check = guide.check
    st.caption("本节自测即时反馈，不计入正式成绩。进入智能练习后，正式提交才会计分。")
    with st.container(border=True):
        st.markdown(f"**{check.question}**")
        picked = st.radio("选择答案", check.choices, index=None, key=f"reader-answer-{key}",
                          label_visibility="collapsed")
        if picked is not None:
            answer = check.choices[check.answer]
            if picked == answer:
                st.success("答对了。")
            else:
                st.warning(f"再想一想。正确选项是 **{answer}**。")
            st.markdown("**解析**　" + check.explanation)
    _challenge(guide)
    if practice:
        st.markdown("**继续练习**")
        st.caption(f"{display_label(practice['title'])}　/　{practice['kind']}　/　难度 {practice['level']}")
        st.button("进入同主题练习", on_click=open_exercise, args=(practice["id"],), type="primary")


def render_lessons(store, new_question, open_exercise, render_trace):
    completed = {row["lesson"] for row in store.plan() if row["done"] and row["lesson"] in NUMBERS}
    with st.container(key="learn-layout"):
        content, directory = st.columns([2.1, 1], gap="medium")
    with directory.container(key="reader-sidebar", border=True):
        st.subheader("课程目录")
        st.progress(len(completed) / len(LESSONS), text=f"已学完 {len(completed)} / {len(LESSONS)} 节")
        key, keys = _picker(store, completed)
        if keys:
            with st.container(height=330, border=False, key="lesson-list"):
                for k in keys:
                    mark = "　✓" if k in completed else ""
                    st.button(f"{NUMBERS[k]:02d}　{display_label(LESSON_BY_ID[k]['title'])}{mark}", key="toc-"+k,
                              type="primary" if k == key else "tertiary", on_click=_select, args=(k,), width="stretch")
    if not key:
        return
    with content:
        lesson = LESSON_BY_ID[key]
        guide = GUIDES[key]
        _header(lesson, guide, key in completed)
        project = PROJECT_BY_ID[PROJECT_FOR[key]]
        case = PROJECT_BY_ID[CASE_FOR[key]]
        primary, extra = st.columns(2)
        primary.button(f"{project.emoji}　动手做 / {display_label(project.title)}　约 {project.minutes} 分钟",
                       key="build-from-"+key, on_click=open_project, args=(project.id,), width="stretch")
        extra.button(f"{case.emoji}　实训 / {display_label(case.title)}　约 {case.minutes} 分钟",
                     key="case-from-"+key, on_click=open_project, args=(case.id,), width="stretch")
        later = requirements(key) - {TOPICS[k] for k in completed} - {TOPICS[key]}
        if later:
            st.caption("这个项目还会用到 " + "、".join(sorted(later)) + "。可以先试玩，路线会在学完相关课程后安排正式动手。")
        with st.container(key="panel-lesson", border=True):
            st.session_state.setdefault("reader_section", PAGES[0])
            section = st.segmented_control("学习环节", PAGES, key="reader_section",
                                           label_visibility="collapsed", width="stretch") or PAGES[0]
            st.progress((PAGES.index(section) + 1) / len(PAGES),
                        text=f"本节学习步骤　{PAGES.index(section) + 1} / {len(PAGES)}")
            if section == PAGES[0]:
                _notes(key, guide)
            elif section == PAGES[1]:
                _examples(guide)
            elif section == PAGES[2]:
                _lab(key, guide, render_trace)
            else:
                pool = {k: q for k, q in store.bank().items() if q["skill"] == TOPICS[key]}
                _check(key, guide, new_question(store, pool), open_exercise)
            if section != PAGES[-1]:
                next_section = PAGES[PAGES.index(section) + 1]
                st.button(f"继续　{next_section}", key=f"reader-next-{key}-{section}",
                          on_click=_change_section, args=(next_section,), width="stretch")
            st.divider()
            idx = keys.index(key)
            previous, complete, following = st.columns(3)
            previous.button("上一课", on_click=_select, args=(keys[max(0, idx - 1)],),
                            disabled=idx == 0, width="stretch")
            complete.button("已学完本节" if key in completed else "标记本节已完成",
                            disabled=key in completed, on_click=store.complete, args=(key,), width="stretch")
            following.button("下一课", on_click=_select, args=(keys[min(len(keys) - 1, idx + 1)],),
                             disabled=idx == len(keys) - 1, width="stretch")
            st.caption(f"[查阅 Python 官方文档]({lesson['url']})　/　完成标记与学习路线同步。")
