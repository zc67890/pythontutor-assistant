"""Shared Streamlit theme, local illustration and navigation icons."""
from pathlib import Path
from functools import lru_cache
from base64 import b64encode

import streamlit as st

from .icons import PATHS

UI = Path(__file__).parent


@lru_cache(maxsize=1)
def _assets(versions):
    """Only static local files are cached. Reload CSS and scripts after edits."""
    css = [UI.joinpath(name).read_text(encoding="utf8") for name in ("radix.css", "sheets.css", "theme.css", "mobile.css", "glass.css")]
    image = b64encode((UI / "lighthouse.svg").read_bytes()).decode()
    css.append(f'.mentor-visual {{background-image:url("data:image/svg+xml;base64,{image}")}}')
    for key, path in PATHS.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="1.7" '
               f'stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24"><path d="{path}"/></svg>')
        url = "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()
        css.append(f'.icon-{key},.st-key-rail-{key} button::before {{mask:url("{url}") center/contain no-repeat}}')
    return ("<style>" + "\n".join(css) + "</style>",
            "<script>" + (UI / "mobile.js").read_text(encoding="utf8") + "</script>")


def apply_theme():
    files = ("radix.css", "sheets.css", "theme.css", "mobile.css", "glass.css", "lighthouse.svg", "mobile.js")
    styles, script = _assets(tuple((UI / name).stat().st_mtime_ns for name in files))
    st.html(styles)
    st.html(script, unsafe_allow_javascript=True)


def code_tools():
    symbols = ("缩进", "()", "[]", "{}", ":", "=", "''", '""', ",", ".", "_", "#", "+", "-", "*", "/", "%")
    keys = "".join(f'<button type="button">{key}</button>' for key in symbols)
    st.html('<div class="code-tools" role="group" aria-label="Python 编辑工具">'
            '<button type="button" class="expand-code" aria-pressed="false">全屏</button>'
            f'<div class="code-keys">{keys}</div></div>')
