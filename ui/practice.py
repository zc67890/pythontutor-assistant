"""Shared multi-question worksheet for general practice and topic training."""
import time
import uuid
import sqlite3
from html import escape

import streamlit as st

from ui.theme import code_tools
from ui.components import display_label, execution_status, record_activity
from tutor.knowledge import TOPICS
from tutor.practice_sets import (OUTPUT, MIXED, PROGRAM, SINGLE, answered, candidates,
                                 choose, grade_sheet)
from tutor.questions import GROUPS
from tutor.quiz import hints_for
from tutor.sandbox import SandboxUnavailable, evaluate

LEVELS = ("自动", "基础", "进阶", "挑战")


def _select(parent, label, options, key, default):
    return parent.selectbox(label, options, index=options.index(default) if default in options else 0,
                            key=key)


def _start(selection, ids, previous=None):
    return dict(selection=selection, ids=ids, started=time.monotonic(), answers={}, results={},
                ticket=uuid.uuid4().hex, evaluated={}, previews={}, serial=(previous or {}).get("serial", 0) + 1, scroll=bool(previous))


def _answer_card(q, index, sheet, prefix, store, depths):
    key = q["id"]
    widget = f"{prefix}-{sheet['serial']}-{key}"
    answers = sheet["answers"]
    previous = answers.get(key)
    result = sheet["results"].get(key)
    output = key.startswith("output_")
    coding = "tests" in q
    with st.container(border=True, key="sheet-card-" + widget):
        label = "代码单选" if output else q["kind"]
        prompt = "　以下代码输出什么？" if output else ""
        st.html(f'<div id="question-{index}" class="question-title"><b>第 {index} 题{prompt}</b>'
                f'<span>{escape(q["skill"])} / {LEVELS[q["level"]]} / {escape(label)}</span></div>')
        if coding:
            st.markdown(f"**{display_label(q['title'])}**")
        if not output:
            st.markdown(q["prompt"])
        if q.get("sample"):
            st.code(q["sample"], language="python", wrap_lines=True)
        if result:
            if coding:
                with st.expander("我的代码"):
                    st.code(previous, language="python")
            else:
                st.text("我的答案　" + _format_answer(q, previous))
            if result["passed"]:
                st.success(f"答对了　{result['score']} 分")
            else:
                st.error(f"需要复习　{result['score']} 分 / 已记入错题本")
            if coding:
                st.write(result["feedback"])
                if result.get("detail"):
                    st.text(result["detail"])
            else:
                correct = q["solution"].split(";") if q["kind"] == "多选题" else q["solution"]
                st.text("正确答案　" + _format_answer(q, correct))
            st.markdown("**思路解析**　" + q["explanation"])
            return

        answer_key = "sheet-answer-" + widget
        if answer_key not in st.session_state and previous is not None:
            st.session_state[answer_key] = previous
        if coding:
            with st.container(key="mobile-code-" + widget):
                value = st.text_area(f"第 {index} 题代码", value=q["starter"] if previous is None else None,
                                     key=answer_key, height=175, max_chars=16000)
                code_tools()
            if st.button("试跑样例", key="preview-" + widget):
                try:
                    with execution_status("核对公开样例"):
                        preview = evaluate(q, value, public_only=True)
                    sheet["previews"][key] = (value, preview)
                except (SandboxUnavailable, ValueError) as exc:
                    st.warning(str(exc))
            if key in sheet["previews"]:
                source, preview = sheet["previews"][key]
                if value == source:
                    (st.success if preview["passed"] else st.warning)("试跑不计分 / " + preview["feedback"])
        elif q["kind"] in ("单选题", "判断题"):
            def letter(option):
                # Streamlit parses labels as Markdown, including Python names such as __main__.
                text = option.replace("_", r"\_")
                return chr(65 + q["choices"].index(option)) + ".　" + text
            value = st.radio(f"第 {index} 题选择答案", q["choices"], index=None, horizontal=True,
                             format_func=letter, key=answer_key, width="stretch", label_visibility="collapsed")
        elif q["kind"] == "多选题":
            value = st.multiselect(f"第 {index} 题选择所有正确答案", q["choices"], key=answer_key)
        else:
            value = st.text_input(f"第 {index} 题填写答案", key=answer_key)
        answers[key] = value
        depth = depths.get(key, 0)
        with st.expander(f"分级提示　{depth} / 4"):
            for hint in (hints_for(q)[:depth] if depth else ()):
                st.write(hint)
            if depth < 4:
                st.button(f"查看第 {depth + 1} 条提示", key="hint-" + widget,
                          on_click=store.note_hint, args=(key, depth + 1))
            st.caption("当天同题会记录最高提示等级。")


def _format_answer(q, value):
    if isinstance(value, list):
        return "、".join(_format_answer(q, part) for part in value)
    if value in q.get("choices", []):
        return chr(65 + q["choices"].index(value)) + ". " + value
    return str(value)


def _discard(key):
    st.session_state[key]["replace"] = True


@st.dialog("更换题组")
def _confirm(key):
    st.write("这组还有未提交的答案。换组会清除本组草稿，不会计入成绩。")
    left, right = st.columns(2)
    if left.button("继续作答", width="stretch"):
        st.rerun()
    if right.button("确认换组", type="primary", width="stretch"):
        _discard(key)
        st.rerun()


def worksheet(store, special=False, focused=None):
    """Return False for the existing single-task editor or a deep-linked exercise."""
    state = st.session_state
    prefix = "special" if special else "practice"
    key = prefix + "-sheet"
    old = state.get(key)
    initial = (OUTPUT, None, "自动", 5)
    mode, subject, difficulty, size = old["selection"] if old else initial
    if focused:
        state[prefix + "-mode"] = SINGLE
    with st.container(key="sheet-filters"):
        cols = st.columns([1.25, 1.15, 1, .75], vertical_alignment="bottom")
    mode = _select(cols[0], "练习方式", [OUTPUT, MIXED, PROGRAM, SINGLE], prefix + "-mode", mode)
    if mode == SINGLE:
        return False
    bank = store.bank()
    mastery = store.mastery() if special else []
    if special:
        skills = [topic for topic in TOPICS.values() if candidates(bank, mode, topic)]
        default = next((r["topic"] for r in mastery if r["topic"] in skills), "字典")
        subject = _select(cols[1], "专项知识点", skills, "special-skill", subject or default)
    else:
        subject = _select(cols[1], "课程分类", ["全部分类", *GROUPS], "practice-subject", subject)
    difficulty = _select(cols[2], "优先难度", LEVELS, prefix + "-difficulty", difficulty)
    category = None if special or subject == "全部分类" else subject
    pool = candidates(bank, mode, subject if special else None, category)
    if not pool:
        st.info("该范围暂时没有匹配题目，请换一个知识点或练习方式。")
        return True
    sizes = sorted({min(len(pool), limit) for limit in (5, 10, 15)})
    size = _select(cols[3], "每组题数", sizes, prefix + "-size", min(size, len(pool)))
    selection = (mode, subject, difficulty, size)
    target = LEVELS.index(difficulty) or next((r["current_level"] for r in mastery
                                             if special and r["topic"] == subject),
                                            max(1, min(3, store.profile()["level"] - 1)))
    same = old and old["selection"] == selection
    pending = old and not old["results"] and any(answered(bank[qid], v) for qid, v in old["answers"].items())
    replacing = old and old.pop("replace", False)
    if pending and not same and not replacing:
        st.warning("上一组还有未提交的答案。切回原设置可继续作答，开始新题组会清除草稿。")
        st.caption("原设置　" + " / ".join(map(str, old["selection"])))
        st.button("确认开始新题组", on_click=_discard, args=(key,))
        return True
    if not same or replacing:
        if not special:
            mastery = store.mastery()
        previous = old["ids"] if old else []
        ids = choose(pool, size, target, store.attempt_overview(), previous,
                     {r["exercise_id"] for r in store.list_mistakes(False, due_only=True)},
                     {r["topic"] for r in mastery if r["unresolved"]})
        state[key] = _start(selection, ids, old)
    _paper(store, prefix, bank, pool, target)
    return True


@st.fragment
def _paper(store, prefix, bank, pool, target):
    """Ordinary edits refresh just the current worksheet, including its progress."""
    state = st.session_state
    key = prefix + "-sheet"
    sheet = state.get(key)
    if not sheet or sheet.get("replace"):
        st.rerun()
    selection = sheet["selection"]
    record_activity(store)
    mode, _, difficulty, size = selection
    cards = [bank[qid] for qid in sheet["ids"]]
    pending = not sheet["results"] and any(answered(q, sheet["answers"].get(q["id"])) for q in cards)
    results = sheet["results"]
    n = len(cards)
    with st.container(key="sheet-summary"):
        summary, change = st.columns([4, 1], vertical_alignment="center")
    summary.caption("试跑只检查公开样例，整组提交后逐题评测。" if mode == PROGRAM else
                    "点题号跳转，交卷后查看解析。")
    with st.container(key="sheet-layout"):
        paper, sidebar = st.columns([2.35, 1], gap="medium")
    panel = sidebar.container(key="answer-panel", border=True)
    panel.subheader("本组成绩" if results else "答题进度")
    status = panel.empty()
    anchors = panel.empty()
    if change.button("换一组", width="stretch", key=prefix + "-change"):
        if pending:
            _confirm(key)
        else:
            _discard(key)
            st.rerun()
    if sheet.get("retry"):
        st.caption("本组只包含上次答错的题，重新提交会记录一次新的作答。")
    elif n == len(pool):
        st.caption(f"本组已包含当前范围全部 {n} 道题。换组会打乱顺序，想做新题可以更换练习范围。")
    elif len(pool) < 2 * size:
        st.caption(f"当前范围共 {len(pool)} 道，换组时可能复现部分题目。")
    if difficulty != "自动" and any(q["level"] != target for q in cards):
        st.caption("为兼顾错题复习、避开上一组和补足题量，本组包含其他难度。每题已标注实际难度。")
    if results:
        wrong = [k for k, r in results.items() if not r["passed"]]
        status.success(f"本组答对 {n - len(wrong)} / {n}　/　正确率 {(n - len(wrong))/n:.0%}　/　已记录成绩")
        if wrong and panel.button(f"只重练错题（{len(wrong)} 道）", key=prefix + "-retry"):
            state[key] = _start(selection, wrong, sheet)
            state[key]["retry"] = True
            st.rerun()
    depths = store.hint_depths()
    with paper:
        for i, q in enumerate(cards, 1):
            _answer_card(q, i, sheet, prefix, store, depths)
    links = []
    for i, card in enumerate(cards, 1):
        qid = card["id"]
        filled = answered(card, sheet["answers"].get(qid))
        kind = ("right" if results[qid]["passed"] else "wrong") if results else ("filled" if filled else "")
        flag = {"filled": "✓", "right": "✓", "wrong": "×"}.get(kind, "")
        description = {"filled": "已作答", "right": "答对", "wrong": "需复习"}.get(kind, "待作答")
        links.append(f'<button class="mentor-jump {kind}" type="button" data-question="{i}" '
                     f'aria-label="第 {i} 题 {description}">{flag}{i}</button>')
    anchors.html('<div class="mentor-numbers">' + "".join(links) + '</div>' + """
        <script>
        document.querySelectorAll('.mentor-jump').forEach(btn => {
          btn.onclick = () => {
            const el = document.getElementById('question-' + btn.dataset.question);
            if (!el) return;
            el.scrollIntoView({block: 'start'});
            el.setAttribute('tabindex', '-1');
            el.focus({preventScroll:true});
          };
        });
        </script>""", unsafe_allow_javascript=True)
    panel.caption("✓ 答对　× 需复习" if results else "✓ 已作答　空白为未答")
    if sheet.pop("scroll", False):
        st.html("""<script>
          requestAnimationFrame(() => document.querySelector('.st-key-sheet-summary')
            ?.scrollIntoView({block: 'start'}));
        </script>""", unsafe_allow_javascript=True)
    if results:
        paper.button("开始下一组", type="primary", key=prefix + "-next", on_click=_discard, args=(key,))
        return True
    count = sum(answered(q, sheet["answers"].get(q["id"])) for q in cards)
    status.progress(count / n, text=f"本组进度　{count} / {n}　/　还剩 {n-count} 题")
    send = panel.button(f"提交整组（{count}/{n}）", type="primary", key=prefix + "-submit", width="stretch")
    with paper.container(key="sheet-controls"):
        st.html(f'<button type="button" class="sheet-counter" aria-label="查看答题卡，已答 {count} 道，共 {n} 道">'
                f'答题卡 <b>{count} / {n}</b> ↑</button>')
        bottom_send = st.button("提交整组", type="primary", key=prefix + "-submit-bottom", width="stretch")
    if bottom_send or send:
        try:
            with execution_status("正在核对") as progress:
                sheet["results"] = grade_sheet(
                    store, cards, sheet["answers"], time.monotonic() - sheet["started"],
                    ticket=sheet.setdefault("ticket", uuid.uuid4().hex),
                    progress=progress if mode == PROGRAM else None,
                    cache=sheet.setdefault("evaluated", {}))
                sheet.pop("evaluated", None)
                sheet["scroll"] = True
            st.rerun()
        except sqlite3.Error:
            panel.warning("成绩保存状态待确认，请保留本页并重试本组。重试不会重复记分。")
        except (ValueError, SandboxUnavailable) as exc:
            panel.warning(f"{exc} 本组尚未计分。")
            st.html("""<script>
              if (matchMedia('(max-width: 980px)').matches)
                document.querySelector('.st-key-answer-panel')?.scrollIntoView({block:'center'});
            </script>""", unsafe_allow_javascript=True)
            paper.caption(f"{exc} 本组尚未计分。")
    return True
