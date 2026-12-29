"""Shared chat presentation for the tutor and local project coach."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import streamlit as st


def chat_header(title="AI 编程导师", detail="一起把问题想清楚"):
    st.html("<style>" + Path(__file__).with_name("chat.css").read_text(encoding="utf-8") + "</style>")
    st.html(
        '<div class="mentor-chat-header">'
        '<div class="mentor-chat-icon" aria-hidden="true">Py</div>'
        '<div><h2>' + escape(title) + '</h2><p>' + escape(detail) + '</p></div></div>'
    )


def conversation(*, autoscroll=True):
    """Keep message history scrollable above the pinned composer."""
    return st.container(height=620, border=False, key="mentor-messages", autoscroll=autoscroll)


def show_explanation_start():
    """For a newly sent, tall lesson bubble, start at the definition on small screens."""
    st.html("""<script>
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const thread = document.querySelector('.st-key-mentor-messages');
        const reply = thread?.querySelectorAll('[data-testid="stChatMessage"]');
        const bubble = reply?.[reply.length - 1];
        if (bubble) {
          thread.scrollTop += bubble.getBoundingClientRect().top - thread.getBoundingClientRect().top - 10;
        }
      }));
    </script>""", unsafe_allow_javascript=True)


def message(role):
    return st.chat_message(role, avatar=":material/person:" if role == "user" else ":material/school:")


def time_marker(created_at, previous):
    """SQLite timestamps are UTC. Group messages sent less than five minutes apart."""
    if not created_at:
        return previous
    try:
        moment = datetime.fromisoformat(created_at)
    except ValueError:
        return previous
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone()
    if not previous or previous.date() != moment.date() or (moment - previous).total_seconds() >= 300:
        fmt = "%H:%M" if moment.date() == datetime.now().date() else "%Y-%m-%d %H:%M"
        st.html(f'<div class="mentor-chat-time">{moment.strftime(fmt)}</div>')
    return moment
