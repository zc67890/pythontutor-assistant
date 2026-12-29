"""Browse, build and explain course projects and practical cases in the isolated runner."""
from html import escape
from io import BytesIO
import re
from textwrap import indent

from PIL import Image, ImageColor, ImageOps
import streamlit as st
from ui.theme import code_tools
from ui.components import execution_status, input_budget, display_label, page_header
from ui.chat import chat_header, conversation, message

from .knowledge import LESSON_BY_ID
from .moon import BOARDS, board_image, travel
from .project_coach import coach, snapshot, changed
from .checkpoints import CASE_OUTPUT, passes, target
from .projects import CASE_FOR, LESSON_FOR, PROJECT_BY_ID, PROJECT_FOR, PROJECT_ORDER
from .training_cases import TRACKS
from .sandbox import DockerSandbox, SandboxUnavailable


def ask_coach(project, code, data, result):
    ctx = snapshot(project, code, data, result)
    ctx["dialog"].append(("assistant", coach(ctx, "我卡住了")))
    st.session_state.project_help = ctx
    st.session_state.page = "AI 编程导师"


def coach_panel():
    ctx = st.session_state.project_help
    project = PROJECT_BY_ID[ctx["project"]]
    with st.container(horizontal=True, vertical_alignment="center", key="mentor-toolbar"):
        with st.container(width="stretch"):
            chat_header("项目陪练", display_label(project.title) + " / 本机辅导")
        st.button("返回作品继续改", on_click=open_project, args=(project.id,))
    with conversation():
        with st.expander("查看本次代码与运行结果"):
            st.caption("进入陪练时的版本，仅保留在当前会话。")
            a,b = st.columns(2)
            a.code(ctx["source"], language="python", line_numbers=True)
            if ctx["status"] is None:
                b.caption("当前版本尚未运行。")
            elif project.id in BOARDS and not ctx["status"]:
                b.image(board_image(project.id, travel(project.id, ctx["stdout"])), width="stretch")
            else:
                b.code((ctx["stderr"][-1600:] if ctx["status"] else ctx["stdout"][:1600]) or "无输出", language="text")
        for role, line in ctx["dialog"]:
            with message(role):
                st.text(line)
    prompt = None
    with st.container(horizontal=True, key="mentor-actions"):
        for title in ("给个提示", "加个功能", "我来讲解作品"):
            if st.button(title):
                prompt = title
        if st.button("结束陪练，回到普通问答"):
            del st.session_state.project_help
            st.rerun()
    prompt = st.chat_input("说说你的猜想，或请求下一条提示", key="project-line", max_chars=1200) or prompt
    if prompt:
        reply = coach(ctx, prompt)
        if ctx.get("teaching"):
            ctx["teaching"] = False
            if len(prompt.strip()) >= 8:
                st.session_state["build-drafts"][project.id]["note"] = prompt.strip()
                reply = "讲解已带回作品草稿，保存作品后下次仍能查看。换一个输入，刚才的解释还成立吗？"
            else:
                reply = "先说说你改动前后的结果。哪个变化最能说明原因？"
                ctx["teaching"] = True
        elif prompt == "我来讲解作品":
            ctx["teaching"] = True
        ctx["dialog"].extend([("user",prompt), ("assistant",reply)])
        ctx["dialog"] = ctx["dialog"][-24:]
        st.rerun()


def open_project(key):
    state = st.session_state
    # Returning from project coaching starts a fresh workshop context. The
    # project remains selected, while the old coaching transcript is cleared.
    state.pop("project_help", None)
    state.show_project_list = False
    state["course-map"] = False
    state.page = "项目工坊"
    state.workshop_pick = key
    state.current_build = key


def _header(slot, project, records):
    session = st.session_state.get("build-flags", {})
    wins = sum(bool(records.get(k, {}).get("solved") or session.get(k, {}).get("solved")) for k in BOARDS)
    slot.html(f"""<style>
        .build-head {{display:flex;align-items:center;flex-wrap:wrap;gap:12px;justify-content:space-between}}
        .build-head b {{font-size:24px;line-height:1.4}}
        .build-head small {{display:block;margin-bottom:.32rem}}
        .build-head .stats {{color:var(--mentor-accent);font-size:16px}}
        .st-key-build-editor textarea {{font: 16px/1.6 Consolas,monospace;tab-size:4}}
        .build-card {{background:var(--mauve-12);color:var(--violet-3);padding:1.3rem;border-radius:8px;
            font:600 16px/1.7 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-height:340px;overflow:auto}}
        .build-card.ascii {{font: 13px/1.1 Consolas,monospace;white-space:pre;padding:.8rem}}
        .build-cloud {{display:flex;gap:.8rem;align-items:center;flex-wrap:wrap;justify-content:center;
            background:var(--mauve-12);padding:1.5rem;border-radius:8px;overflow-wrap:anywhere}}
        .build-steps {{font-size:16px;display:flex;gap:10px;flex-wrap:wrap;margin:.25rem 0}}
        .build-steps span {{padding:5px 12px;border:1px solid var(--mentor-border);border-radius:4px}}
        .build-steps .lit {{color:var(--violet-ink);background:var(--lilac);border-color:var(--violet-7)}}
    </style>
    <div class="build-head"><div><small>第 {PROJECT_ORDER.index(project.id)+1:02d} 站　/　{"实训案例" if project.id in CASE_OUTPUT else "课程项目"}</small>
    <b>{project.emoji}　{escape(display_label(project.title))}</b></div>
    <div class="stats">月球快递 {wins}/{len(BOARDS)}　/　已存 {len(records)} 件</div></div>""")


def _milestones(row):
    return [bool(row.get("ran")), bool(row.get("changed")), bool(row.get("verified")),
            len(row.get("note", "").strip()) >= 8 and len(row.get("feature", "").strip()) >= 2]


def _progress(slot, row):
    labels = ["跑通代码", "动手改造", "输出验收", "讲解自记"]
    parts = [f'<span class="{"lit" if done else ""}">{"✓" if done else n}　{title}</span>'
             for n, (title, done) in enumerate(zip(labels, _milestones(row)), 1)]
    slot.html('<div class="build-steps">' + "".join(parts) + "</div>")


def brightness_grid(data):
    """Map a local image to a small ten-shade input grid without keeping its metadata."""
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("请选择不超过 5 MB 的图片。")
    with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as src:
        if src.width * src.height > 12_000_000:
            raise ValueError("请先把图片缩小到 1200 万像素以内。")
        gray = ImageOps.exif_transpose(src).convert("L")
        scale = min(48 / gray.width, 56 / gray.height)
        w, h = max(1, round(gray.width * scale)), max(1, round(gray.height * scale / 2))
        thumb = ImageOps.autocontrast(gray.resize((w, h), Image.Resampling.LANCZOS))
        return "\n".join("".join(str(thumb.getpixel((x, y)) * 10 // 256) for x in range(w)) for y in range(h))


def _photo():
    photo = st.file_uploader("试试自己的图片 / JPG / PNG，最多 5 MB", type=["jpg", "jpeg", "png"], max_upload_size=5)
    if photo and st.button("将图片转为亮度输入"):
        try:
            st.session_state["build-input-ascii"] = brightness_grid(photo.getvalue())
            st.caption("已替换亮度数据。点击运行作品查看字符画。保存作品时会保存这份亮度数据。")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            st.warning("图片无法读取。请选择 5 MB 以内、不超过 1200 万像素的 JPG 或 PNG。")


def pixels(text):
    lines = text.splitlines()
    if not lines or not 1 <= len(lines) <= 64 or not 1 <= len(lines[0]) <= 64:
        return None
    if not all(len(line) == len(lines[0]) and re.fullmatch(r"[0-9.*# ]+", line) for line in lines):
        return None
    colors = ("#1f2d5c", "#7ecfbd", "#f5a898", "#f3d673", "#9b9ef0",
              "#e7acd0", "#60b3d7", "#e093b2", "#94ce9a", "#fefbe9")
    palette = {str(i): color for i, color in enumerate(colors)}
    palette.update({"*": colors[3], ".": colors[0], " ": colors[0], "#": colors[1]})
    palette = {tile: ImageColor.getrgb(color) for tile, color in palette.items()}
    w, h = len(lines[0]), len(lines)
    size = max(w, h, 4) + 2
    img = Image.new("RGB", (size, size), colors[0])
    for y, row in enumerate(lines):
        for x, tile in enumerate(row):
            img.putpixel((x+(size-w)//2, y+(size-h)//2), palette[tile])
    buf = BytesIO()
    img.resize((600, 600), Image.Resampling.NEAREST).save(buf, format="PNG")
    return buf.getvalue()


def _cloud(text):
    pairs = []
    for line in text.splitlines()[:36]:
        match = re.fullmatch(r"(\S{1,24})\s+([1-9][0-9]{0,5})", line.strip())
        if match:
            pairs.append((match[1], int(match[2])))
    if not pairs:
        return False
    peak = max(n for _, n in pairs)
    colors = ("var(--mint-7)", "var(--amber-6)", "var(--iris-7)", "var(--tomato-6)")
    words = [f'<b style="color:{colors[i%4]};font-size:{24 if n*3 >= peak*2 else 16 if n*3 >= peak else 13}px">{escape(word)}</b>'
             for i, (word, n) in enumerate(pairs)]
    st.html('<div class="build-cloud">' + "".join(words) + "</div>")
    return True


def _bills(text):
    items = []
    for line in text.splitlines()[:20]:
        match = re.fullmatch(r"(.{1,25})\s+(-?\d{1,9}\.\d\d) 元", line)
        if match:
            items.append((match[1], float(match[2])))
    if not items:
        return False
    peak = max(1, max(abs(amount) for _, amount in items))
    for name, amount in items:
        st.text(f"{name}　{amount:.2f} 元")
        st.progress(abs(amount) / peak)
    return True


def _bars(text):
    rows = text.splitlines()
    if not 1 <= len(rows) <= 24:
        return False
    pairs = [re.fullmatch(r"(\S{1,20})\s+([0-9]{1,7})", row) for row in rows]
    if not all(pairs):
        return False
    peak = max(1, *(int(m[2]) for m in pairs))
    for match in pairs:
        st.text(f"{match[1]}　{match[2]}")
        st.progress(int(match[2]) / peak)
    return True


def _preview(project, result):
    key = project.id
    ok = result is not None and result.returncode == 0
    text = result.stdout.removesuffix("\n") if ok else ""
    if key in BOARDS:
        trip = travel(key, text)
        board = board_image(key, trip)
        st.image(board, width="stretch")
        if ok:
            (st.success if trip.win else st.info)(trip.message)
            st.caption(f"共走 {len(trip.path)-1} 步　/　当前位置 {trip.path[-1]}　/　剩余星星 {len(trip.stars)} 颗")
            if trip.win:
                i = list(BOARDS).index(key)
                if i < len(BOARDS)-1:
                    nxt = list(BOARDS)[i+1]
                    st.button("挑战下一关", on_click=open_project, args=(nxt,), width="stretch")
                st.download_button("下载路线图", board, f"{key}.png", "image/png", on_click="ignore")
                st.caption("本次通关已点亮。保存到作品集后，下次打开仍会保留。")
        else:
            st.caption("浅色地砖可以走。先运行代码，看车停在哪一格。")
    elif result is None:
        st.caption("起始作品预览　/　点击运行后显示实际结果")
        text = project.expected if key != "password" else "••••••••••••\n长度: 12"
    visual = key in BOARDS
    if key in ("mosaic", "stars", "pattern", "lantern", "mirror", "flag", "fractal", "seats") and (png := pixels(text)):
        st.image(png, width=280)
        if ok:
            st.download_button("下载像素画", png, f"{key}.png", "image/png", on_click="ignore")
        visual = True
    elif key == "cloud":
        visual = _cloud(text)
    elif key in ("ledger", "csv_report", "market"):
        visual = _bills(text)
    elif key in ("ballot", "steps"):
        visual = _bars(text)
    if text and not visual:
        style = "build-card ascii" if key == "ascii" else "build-card"
        st.html(f'<div class="{style}">' + escape(text[:3000]) + '</div>')
        if ok and key == "ascii":
            st.download_button("下载字符画", text, "portrait.txt", "text/plain", on_click="ignore")
    if result is None:
        return
    if not ok:
        st.warning("这次没有跑完。先读报错的最后一行，再对照代码里的行号。")
        if result.stdout:
            st.code(result.stdout[:1500], language="text")
        st.code(result.stderr[-1600:] or f"退出码 {result.returncode}", language="text", wrap_lines=True)
        if "EOFError" in result.stderr:
            st.caption("每次 input 需要一行数据。检查标准输入里还缺几行。")
    elif not text:
        st.info("程序结束了。试试加一行 print，把结果显示出来。")
    elif visual or len(text) > 3000:
        with st.expander("查看原始输出"):
            st.code(text, language="text", wrap_lines=True)
    if ok and result.stderr:
        st.code(result.stderr[-1200:], language="text")


def _restore(project):
    state = st.session_state
    state["build-code-"+project.id] = project.starter
    state["build-input-"+project.id] = project.stdin
    state.pop("build-result", None)


def _execute(project, code, data):
    state = st.session_state
    state.pop("build-result", None)
    if not code.strip():
        st.warning("先写一行代码，或点击“还原起始代码”。")
        return
    try:
        with execution_status("月球车正在接收指令…" if project.id in BOARDS else "正在运行作品…"):
            result = DockerSandbox().run(code, data)
    except (ValueError, SandboxUnavailable) as exc:
        st.warning(str(exc))
        return
    state["build-result"] = (project.id, code, data, result)
    if result.returncode or not result.stdout.strip():
        return
    flags = state.setdefault("build-flags", {}).setdefault(project.id, {})
    if project.id in BOARDS and travel(project.id, result.stdout).win:
        flags["solved"] = True


def _teach(project, draft, store):
    key = project.id
    st.markdown("#### 把作品讲给朋友")
    st.caption("用自己的话说清改动和结果。添加功能与讲解由你自己记录，工坊不计正式成绩。")
    state = st.session_state
    state.setdefault("build-feature-"+key, draft.get("feature", ""))
    state.setdefault("build-note-"+key, draft.get("note", ""))
    feature = st.text_input("我加了什么功能", key="build-feature-"+key, max_chars=180,
                            placeholder="写一句你做出的变化")
    note = st.text_area("我的讲解", key="build-note-"+key, max_chars=1800, height=106,
                        placeholder=f"我用了{project.skills[0]}来……改动前……改动后……因为……")
    draft.update(feature=feature.strip(), note=note.strip())
    st.caption("保存会更新本机档案里的同名作品，包含代码、输入和笔记。运行输出不入库，验收只保存通过或未通过状态。请勿填入隐私信息或真实密码。")
    save, script, journal = st.columns(3)
    if save.button("保存到作品集", type="primary", width="stretch"):
        store.save_creation(key, draft["source"], draft["stdin"], draft["note"], draft["feature"],
                            **{flag: draft.get(flag, False) for flag in ("ran","changed","solved","verified","checked")})
        state["build-saved"] = key
        st.rerun()
    script.download_button("下载 Python 文件", draft["source"], f"{key}.py", "text/plain", width="stretch", on_click="ignore")
    # Indented Markdown keeps user-generated notes and source literal in exported documents.
    sections = [("新增功能", feature), ("我的讲解", note), ("示例输入", draft["stdin"]), ("Python 代码", draft["source"])]
    doc = "# " + project.title + "\n\n" + "\n\n".join(
        "## " + title + "\n\n" + indent(value, "    ") for title, value in sections if value.strip())
    journal.download_button("下载作品笔记", doc, f"{key}.md", "text/markdown", width="stretch", on_click="ignore")


def journey(records):
    regions = [
        ("起航", ("basics","values","operators","io","conditionals","loops")),
        ("数据岛", ("strings","lists","tuples","dicts","sets")),
        ("函数营地", ("functions","scope","recursion","exceptions","files","modules")),
        ("算法站", ("classes","comprehensions","sorting","complexity","queues","iterators")),
        ("开发基地", ("testing","type_hints","security","packages","urls","project")),
    ]
    completed = {k for k, row in records.items() if row.get("verified") and k in PROJECT_BY_ID}
    course_done = len(completed.intersection(PROJECT_FOR.values()))
    with st.expander(f"课程探索地图　/　已验收 {course_done} / {len(PROJECT_FOR)}", key="course-map", on_change="rerun"):
        st.progress(course_done/len(PROJECT_FOR))
        st.caption("地图记录作品集当前版本的输出验收结果。每一站都能直接进入。")
        for idx,(title, group) in enumerate(regions,1):
            ids = [PROJECT_FOR[k] for k in group]
            count = sum(k in completed for k in ids)
            st.markdown(f"**{idx:02d}　{title}　{count}/{len(ids)}**" + ("　🏅 全部达标" if count == len(ids) else ""))
            cols = st.columns(3)
            for i,k in enumerate(ids):
                p = PROJECT_BY_ID[k]
                badge = "✓" if k in completed else "◐" if k in records else p.emoji
                cols[i%3].button(f"{badge} {display_label(p.title)}", key="map-"+k, on_click=open_project,
                                 args=(k,), width="stretch")


def _catalog(records):
    page_header("项目工坊", f"{len(PROJECT_FOR)} 个课程项目 / {len(CASE_OUTPUT)} 个实训案例")
    topics = ["全部", *TRACKS, "课程项目"]
    filters, levels = st.columns([5, 1.1], vertical_alignment="center")
    track = filters.pills("按场景挑选案例", topics, default=st.session_state.get("last-gallery-track", "创意与游戏"),
                          key="case-track", label_visibility="collapsed") or "全部"
    st.session_state["last-gallery-track"] = track
    difficulties = ["全部难度", "入门", "进阶", "挑战"]
    level = levels.selectbox("难度", difficulties, key="gallery-level", label_visibility="collapsed")
    keys = (PROJECT_ORDER if track == "全部" else list(PROJECT_FOR.values()) if track == "课程项目"
            else [case.id for case in TRACKS[track]])
    cases = [PROJECT_BY_ID[k] for k in keys if level == difficulties[0] or PROJECT_BY_ID[k].level == difficulties.index(level)]
    if not cases:
        st.info("这个场景没有符合难度的项目，试试全部难度或其他场景。")
    with st.container(key="case-grid"):
        for case in cases:
            row = records.get(case.id)
            status = "✓ 已验收" if row and row["verified"] else "已保存" if row else ""
            with st.container(border=True, key="panel-case-"+case.id):
                st.html(f'<div class="case-top"><strong>{case.emoji}</strong><span>{difficulties[case.level]} / {case.minutes} 分钟</span></div>'
                        f'<div class="case-name">{escape(display_label(case.title))}</div>'
                        f'<small>{escape(" / ".join(case.skills))}　{status}</small>'
                        f'<p class="case-pitch">{escape(case.pitch)}</p>')
                st.button("打开实训" if case.id in CASE_OUTPUT else "打开项目", icon=":material/chevron_right:",
                          icon_position="right", key="case-"+case.id, on_click=open_project, args=(case.id,), width="stretch")
    journey(records)


def _show_catalog():
    st.session_state.show_project_list = True
    st.query_params.pop("project", None)


def _pick_project():
    if selected := st.session_state.workshop_pick:
        open_project(selected)
    else:
        _show_catalog()


def _lantern_demo():
    """Illustrate the parameters independently of the learner's draft and run."""
    with st.expander("调整参数 / 即时预览", key="lantern-demo", on_change="rerun"):
        height = st.slider("塔身层数", 1, 6, 2, key="lantern-height")
        wide = st.checkbox("灯光向两边各延伸一格", key="lantern-wide")
        lamp = "03330" if wide else "00300"
        lines = [lamp, *(["00900"] * height), "09990"]
        a, b = st.columns(2)
        a.image(pixels("\n".join(lines)), width="stretch")
        b.code(f"print('{lamp}')\nfor i in range({height}):\n    print('00900')\nprint('09990')", language="python")
        st.caption("参数演示不会改动你的代码，也不计入验收。请在编辑器里试着修改，再运行作品。")


def render_workshop(store, open_lesson):
    state = st.session_state
    records = store.creations()
    direct = st.query_params.get("project")
    browsing = state.get("show_project_list", not direct and not state.get("current_build"))
    first = state.get("current_build", direct)
    if browsing:
        state.workshop_pick = None
    elif state.get("workshop_pick") not in PROJECT_BY_ID:
        state.workshop_pick = first if first in PROJECT_BY_ID else "moon"
    with st.container(key="build-nav"):
        select, browse, shelf = st.columns([3, 1, 1], vertical_alignment="bottom")
    keys = PROJECT_ORDER
    key = select.selectbox(f"选择作品　/　{len(keys)} 个项目", keys, key="workshop_pick", on_change=_pick_project,
                           index=None, placeholder="搜索作品名称或知识点",
                           format_func=lambda k: f"{PROJECT_BY_ID[k].emoji}　{display_label(PROJECT_BY_ID[k].title)}　/　{PROJECT_BY_ID[k].skills[0]}")
    if browsing:
        browse.button("像素灯塔", on_click=open_project, args=("lantern",), width="stretch", type="primary")
    else:
        browse.button("浏览全部项目", on_click=_show_catalog, width="stretch")
    with shelf.popover("我的作品集", width="stretch"):
        st.markdown("**本机档案中的作品**")
        if not records:
            st.caption("运行后写两句讲解，再点击下方的“保存到作品集”。")
        for k, row in records.items():
            if k in PROJECT_BY_ID:
                st.button(f"{display_label(PROJECT_BY_ID[k].title)}　/　{sum(_milestones(row))}/4", key="shelf-"+k,
                          on_click=open_project, args=(k,), width="stretch")
                if row["note"]:
                    st.text(row["note"][:90])
    if browsing or key is None:
        return _catalog(records)
    state.current_build = key
    if st.query_params.get("page") != "build" or direct != key:
        st.query_params.update(page="build", project=key)
    project = PROJECT_BY_ID[key]
    heading = st.empty()
    if state.pop("build-saved", None) == key:
        st.success("已保存到本机作品集。")
    st.caption(f"{'入门 进阶 挑战'.split()[project.level-1]}　/　约 {project.minutes} 分钟　/　{'、'.join(project.skills)}　　{project.pitch}")
    progress = st.empty()
    st.html(f'<div class="change-goal"><b>改一改　</b>{escape(project.change)}</div>')
    draft = state.setdefault("build-drafts", {}).setdefault(key, dict(records.get(key, {})))
    left, right = st.columns([1.12, 1], gap="medium")
    with left.container(border=True, key="panel-coding"):
        st.subheader("写代码")
        st.write(project.goal)
        state.setdefault("build-code-"+key, draft.get("source", project.starter))
        state.setdefault("build-input-"+key, draft.get("stdin", project.stdin))
        with st.container(key="build-editor"):
            code = st.text_area("作品代码", key="build-code-"+key, max_chars=16000, label_visibility="collapsed",
                                height=max(156, min(360, 36 + 24*len(project.starter.splitlines()))))
            code_tools()
        if key == "ascii":
            _photo()
        with st.expander("亮度数据" if key == "ascii" else "标准输入 / 每次 input 读一行", expanded=bool(project.stdin) and key != "ascii"):
            data = st.text_area("作品输入", key="build-input-"+key, max_chars=8000, height=88,
                                label_visibility="collapsed", placeholder="每行一个输入，按代码读取的次序填写")
        draft.update(source=code, stdin=data)
        input_budget(data)
        run, reset = st.columns(2)
        if run.button("运行作品", type="primary", width="stretch"):
            _execute(project, code, data)
        reset.button("还原起始代码", on_click=_restore, args=(project,), width="stretch")
    _header(heading, project, records)
    with right.container(key="panel-build-preview", border=True):
        st.markdown("**月球车路线**" if key in BOARDS else "**作品效果**")
        last = state.get("build-result")
        result = last[3] if last and last[:3] == (key, code, data) else None
        _preview(project, result)
        if key == "lantern":
            _lantern_demo()
        st.button("带着这次结果问导师", key="ask-project", on_click=ask_coach,
                  args=(project, code, data, result), width="stretch")
    saved = records.get(key, {})
    same = (code, data) == (saved.get("source"), saved.get("stdin"))
    ran = (not result.returncode and bool(result.stdout.strip())) if result else bool(same and saved.get("ran"))
    edited = ran and changed(project, code, data)
    verified = bool(edited and (passes(key, result.stdout) if result else same and saved.get("verified")))
    draft.update(checked=bool(result or same and saved.get("checked")), verified=verified,
                 ran=ran, changed=edited, solved=key in BOARDS and verified)
    if verified:
        st.success("当前版本已通过输出验收。")
    elif draft["checked"]:
        st.info("当前版本暂未达到输出目标。对照下方目标，只改一处再试。")
    else:
        st.caption("当前版本待运行。修改代码或输入后请重新验收。")
    if saved.get("solved") and not verified:
        st.caption("本关曾经通关，历史纪录与当前版本分开保留。")
    with st.container(border=True, key="panel-target"):
        st.markdown("**验收目标**　" + target(key))
        if key in CASE_OUTPUT:
            st.code(CASE_OUTPUT[key], language="text", wrap_lines=True)
        st.markdown("**加个功能**　" + project.feature)
        with st.expander("卡住了？看一条提示"):
            st.write(project.hint)
            st.caption("先保留能跑通的部分，每次只改一处。暂时跳过难点，下一次再回来。")
        lesson = LESSON_FOR[key]
        review, more = st.columns(2)
        review.button("回看课程 / " + display_label(LESSON_BY_ID[lesson]["title"]), key="return-lesson", on_click=open_lesson, args=(lesson,), width="stretch")
        paired = PROJECT_FOR[lesson] if key in CASE_OUTPUT else CASE_FOR[lesson]
        label = "课程项目" if key in CASE_OUTPUT else "配套实训"
        more.button(f"{label} / {display_label(PROJECT_BY_ID[paired].title)}", key="paired-project", on_click=open_project,
                    args=(paired,), width="stretch")
    _teach(project, draft, store)
    _progress(progress, draft)
    st.caption("输出验收只检查本次结果是否符合目标，不能证明所有输入都正确。讲解自记需要至少 2 字功能说明和 8 字讲解，不计成绩。")
