"""Presentation components. Keep all navigation and persistence in the host app."""
import re
import time
from contextlib import contextmanager
from datetime import date, timedelta
from html import escape

import streamlit as st
from tutor.sandbox import STDIN_LIMIT, observe_execution


def record_activity(store):
    """Track activity across full and fragment reruns without double-counting."""
    key = f"last-active-{store.uid}"
    now = time.monotonic()
    previous = st.session_state.get(key)
    if previous is None or now < previous:
        st.session_state[key] = now
        return
    elapsed = int(now - previous)
    if elapsed:
        store.tick(min(300, elapsed))
        st.session_state[key] = previous + elapsed


def display_label(value):
    """Format legacy catalog labels without changing saved data or identifiers."""
    return re.sub(r"[ 　]+·[ 　]+", " / ", value)


def display_reply(markdown):
    # Normalize headings in tutor prose, keeping fenced and inline code intact.
    parts = re.split(r"(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]*`)", markdown)
    return "".join(part if i % 2 else display_label(part) for i, part in enumerate(parts))


def loading_markup(label, *, thinking=False):
    text = label.rstrip("…")
    pulse = '<i aria-hidden="true"></i>' if thinking else ""
    return (f'<div class="loading-words" role="status">{pulse}'
            f'<span style="--chars:{len(text)}">{escape(text)}</span></div>')


@contextmanager
def loading(label, *, thinking=False):
    placeholder = st.empty()
    try:
        placeholder.html(loading_markup(label, thinking=thinking))
        yield
    finally:
        placeholder.empty()


def input_budget(value):
    used = len(value.encode("utf-8"))
    if used > STDIN_LIMIT:
        st.warning(f"标准输入超过 {used - STDIN_LIMIT} 字节，请缩短后再运行。")
        return False
    if value:
        st.caption(f"标准输入还可填写 {STDIN_LIMIT - used} 字节")
    return True


@contextmanager
def execution_status(label="正在运行"):
    """A Stop or Cancel rerun interrupts the queue callback and releases its slot."""
    message, cancel = st.empty(), st.empty()
    step = ""
    cancellable = False

    def progress(index, total):
        nonlocal step
        step = f"第 {index} / {total} 题　"
        message.caption(step + label.rstrip("…"))

    def update(position):
        nonlocal cancellable
        text = f"排队第 {position} 位，最长等待 30 秒" if position else label.rstrip("…")
        message.caption(step + text)
        if not cancellable:
            cancel.button("取消本次运行", key="cancel-execution", help="保留输入和已完成的题目草稿")
            cancellable = True

    try:
        with observe_execution(update):
            yield progress
    finally:
        message.empty()
        cancel.empty()


def icon(name):
    return f'<i class="mentor-icon icon-{name}" aria-hidden="true"></i>'


def page_header(title, description=None, eyebrow=None):
    mark = f'<small>{escape(eyebrow)}</small>' if eyebrow else ""
    extra = f'<p>{escape(description)}</p>' if description else ""
    st.html(f'<div class="mentor-heading">{mark}<h1>{escape(display_label(title))}</h1>{extra}</div>')


def brand():
    st.html(f'<div class="mentor-brand"><span>{icon("editor")}</span>Python 导师</div>')


def profile_card(uid):
    st.html(f'<div class="mentor-user"><span>{escape(uid[:1].upper())}</span>'
            f'<div title="{escape(uid)}">{escape(uid)}</div></div>')


def breadcrumb(group, page, model):
    st.html(f'<div class="mentor-top"><div><span>{escape(group)}　/　</span><b>{escape(page)}</b></div>'
            f'<small><i></i>{"模型已配置" if model else "本地辅导"}</small></div>')


def hero(label, title, summary):
    tag = f'<span>{escape(label)}</span>' if label else ""
    note = f'<p>{escape(summary)}</p>' if summary else ""
    st.html(f'<div class="mentor-visual" aria-hidden="true"></div><div class="hero-title">'
            f'{tag}<h2>{escape(display_label(title))}</h2>{note}</div>')


def item(parent, glyph, title, caption, color=""):
    detail = f'<small>{escape(caption)}</small>' if caption else ""
    parent.html(f'<div class="task-row"><span class="task-icon {color}">{icon(glyph)}</span>'
                f'<div><strong>{escape(display_label(title))}</strong>{detail}</div></div>')


def week_overview(times, history, streak):
    today = date.today()
    week = [today - timedelta(days=n) for n in reversed(range(7))]
    seconds = [times.get(day.isoformat(), 0) for day in week]
    dates = {d.isoformat() for d in week}
    attempts = sum(row.get("day") in dates for row in history)
    stats = [(sum(seconds) // 60, "学习分钟"), (attempts, "已答题目"), (streak, "连续天数")]
    figures = "".join(f"<div><b>{value}</b><small>{name}</small></div>" for value, name in stats)
    bars = []
    for day, count in zip(week, seconds):
        height = max(2, round(65 * count / max(1, max(seconds))))
        desc = f"{day.month} 月 {day.day} 日，学习 {count // 60} 分 {count % 60} 秒"
        bars.append(f'<div title="{desc}" aria-label="{desc}"><i style="height:{height}px"></i>'
                    f'<small>{"一二三四五六日"[day.weekday()]}</small></div>')
    st.html(f'<div class="mentor-stats">{figures}</div><div class="mentor-bars">{"".join(bars)}</div>')
