"""Learner-facing help with current course, practice and project counts."""
from datetime import date
from .knowledge import LESSONS, TOPICS
from .projects import CASE_FOR, PROJECT_BY_ID, PROJECT_FOR
from .questions import BANK


PAGES = {
    "首页": {
        "can": "查看今日任务、学习预算、自由练习、最近学习概况和掌握进度。",
        "do": "先点今天优先级最高任务的“继续学习”，课程、练习和作品会沿路线衔接。",
        "link": "home",
    },
    "AI 编程导师": {
        "can": "用对话讲概念、分级给线索、诊断粘贴的代码和报错、推荐练习、查询路线和报告。附加代码可用于诊断。聊天试答不计正式成绩。",
        "do": "用自然语言描述目标或预期与实际结果。遇到题目时说出自己的猜想。需要运行代码时打开对话里的“运行与追踪”。",
        "link": "tutor",
    },
    "知识学习": {
        "can": "学习 29 节课程。每节包含知识详解、例题拆解、动手实验和课后自测，可运行示例、逐步追踪变量并打开关联项目。",
        "do": "从知识详解开始，先预测例题输出，再尝试实验，最后进入智能练习提交。课程页的自测是即时反馈，不计正式成绩。",
        "link": "learn",
    },
    "算法可视化": {
        "can": "播放冒泡、选择和插入排序，比较顺序查找与二分查找，观察双指针反转和前缀和。图形会同步标出 Python 代码和变量。",
        "do": "在“算法演示”修改整数或点随机，再播放或单步回退。二分查找需先升序排列。想看自己的列表如何变化，选“我的代码”，填写 Python 后点“运行并可视化”。运行自己的代码需要 Docker，内置演示可离线播放。",
        "link": "visual",
    },
    "项目工坊": {
        "can": f"共 {len(PROJECT_BY_ID)} 个项目，含 {len(CASE_FOR)} 个实训案例。能运行代码、验收输出、保存作品、下载 Python 文件与讲解笔记，也能把代码带给本机项目陪练。",
        "do": "展开“实训案例”，从生活工具、创意与游戏、数据分析、办公自动化、综合挑战中选一组。先运行起始代码，对照“改一改”完成任务，重新运行并保存到作品集。项目运行和通关不计练习成绩。",
        "link": "build",
    },
    "智能练习": {
        "can": f"本地共 {len(BANK)} 道题。默认一组 5 道读代码选输出题，还能切换综合练习、编程实战和单题精练。",
        "do": "选择课程分类、优先难度和题量，答完点“提交整组”查看逐题解析。可只重练错题或开始下一组。编程实战支持试跑，正式评测需要 Docker。单题精练可按题型筛选。",
        "link": "practice",
    },
    "在线编程": {
        "can": "运行任意练习脚本、填写标准输入、查看静态检查、按步骤追踪变量。",
        "do": "把脚本贴入编辑器，需要 input() 时按读取顺序填标准输入，再安全运行或追踪。此页不是正式题目提交页，不会自动记练习成绩。",
        "link": "editor",
    },
    "专项训练": {
        "can": "按知识点集中训练，支持读代码选输出、综合练习和编程实战。单题精练还可以请求模型生成题，未配置模型或校验失败时使用本地题库。",
        "do": "选择专项知识点和优先难度，每组可选 5、10 或 15 题。题量不足时只展示可用题。先独立完成，点“提交整组”看解析，再重练错题或换一组。",
        "link": "special",
    },
    "我的错题本": {
        "can": "查看错因、提交时的代码、下次复习时间、到期筛选、原题重练、相关子技能变式和课程资料。",
        "do": "优先处理今日到期或逾期项目。先说清之前错在哪里，再独立重做。提示下通过不会当作独立复习。",
        "link": "mistakes",
    },
    "学习路线": {
        "can": "查看今天和之后的任务安排，以及 29 节课的先修关系、预计时间和完成状态。",
        "do": "优先处理今日复习，然后按页面顺序学习、练习和做项目。长任务会跨天分段。手动完成标记不代替正式题目成绩。",
        "link": "plan",
    },
    "学习报告": {
        "can": "核对作答、提示、迁移和复习指标，查看各子技能证据、学习趋势与作品验收状态，并直接打开下一项练习。",
        "do": "先看“下一步练什么”。“纠正上次错误”针对待纠正题，“独立练习”和“换题验证”补充不同题目的证据。掌握证据分是学习导航指标，不是测验成绩。",
        "link": "report",
    },
    "个人中心": {
        "can": "调整当前水平、目标和每日预算，管理自动学习摘要，查看或编辑长期备注，也可以清除当前档案全部学习数据。",
        "do": "修改目标或时间后保存以重新排路线。清除全部学习数据会删除该档案成绩、对话和作品，保留账号。",
        "link": "profile",
    },
    "系统设置": {
        "can": "查看 Docker、排队情况、题库数量和本次登录的模型用量，也能开启“仅在本机辅导”。",
        "do": "概念练习无需 Docker。若要运行项目或正式评测代码，需要 Docker。模型 API 是可选项，未配置时可以使用本地导师和题库。",
        "link": "settings",
    },
}

ALIASES = {
    "主页": "首页", "开始页": "首页", "导师": "AI 编程导师", "ai导师": "AI 编程导师",
    "聊天": "AI 编程导师", "课程": "知识学习", "学知识": "知识学习", "工坊": "项目工坊",
    "项目": "项目工坊", "练习": "智能练习", "刷题": "智能练习", "编程": "在线编程",
    "代码编辑器": "在线编程", "专项": "专项训练", "题库": "智能练习", "错题": "我的错题本",
    "复习": "我的错题本", "路线": "学习路线", "计划": "学习路线", "报告": "学习报告",
    "成绩": "学习报告", "个人": "个人中心", "账号": "个人中心", "隐私": "个人中心",
    "算法可视化": "算法可视化", "代码可视化": "算法可视化", "数据可视化": "算法可视化", "可视化": "算法可视化",
    "设置": "系统设置", "docker": "系统设置", "模型": "系统设置",
}

QUERY = {"首页": "home", "AI 编程导师": "tutor", "知识学习": "learn", "项目工坊": "build",
         "智能练习": "practice", "在线编程": "editor", "专项训练": "special",
         "我的错题本": "mistakes", "学习路线": "plan", "学习报告": "report",
         "个人中心": "profile", "系统设置": "settings", "算法可视化": "visual"}
FROM_QUERY = {value: key for key, value in QUERY.items()}
TO_QUERY = QUERY.copy()
ALL_CUES = ("算法可视化", "代码可视化", "数据可视化", "板块", "页面", "功能", "模块", "入口", "能做什么", "可以做什么", "怎么用", "如何使用",
            "怎么操作", "使用方法", "介绍一下", "所有功能", "产品地图", "推荐方案", "推荐我", "给我推荐",
            "我现在该", "我接下来该", "我应该干什么", "我该干什么", "下一步做什么", "下一步学什么",
            "你是谁", "介绍自己", "介绍一下你", "你能帮我", "你可以帮我", "你有什么功能", "你可以做什么",
            "你能做什么", "你能干什么", "你可以干什么", "你会什么", "你能做哪些事")
SELF_CUES = ("你是谁", "介绍自己", "介绍一下你", "介绍下你", "你有什么功能", "你有哪些功能",
             "你能做什么", "你可以做什么", "你能做哪些事", "你能干什么", "你可以干什么", "你会什么",
             "你能帮我做什么", "你可以帮我做什么", "你能帮我干什么", "你可以帮我干什么",
             "你能帮我什么", "你可以帮我什么", "你能帮我哪些")
RECOMMEND_CUES = ("推荐", "我现在该", "我接下来该", "我应该干什么", "我该干什么", "下一步做什么",
                  "下一步学什么", "给我安排", "怎么开始")


GUIDE_TOPICS = (
    (("清理聊天", "清空聊天", "清除聊天", "删除聊天", "清空对话", "删除对话", "清除对话", "聊天记录", "长期记忆"),
     "在导师页顶部点“清理聊天记录”，确认后只删除当前对话。要一次清除所有对话和长期记忆，请到[个人中心](?page=profile)的“管理对话与记忆”。两种操作都保留练习成绩和作品。"),
    (("新建对话", "切换对话", "新对话", "学习交接", "新建聊天"),
     "打开导师页的“聊天工具”，在“切换对话”里选择历史对话或“新建空白对话”。需要保留学习进度时，在“学习交接”里选择“带摘要开新对话”，原对话仍可找回。"),
    (("仅在本机", "本机辅导", "本地模式", "模型用量", "关闭模型", "本地辅导", "隐私设置"),
     "在[系统设置](?page=settings)开启“仅在本机辅导”，当前档案后续辅导和出题会使用本地功能。这里还能查看本次登录的模型请求、失败次数和已报告的用量。"),
    (("取消本次运行", "运行排队", "排队超时", "排队第", "判题排队"),
     "程序按顺序排队，最多等 30 秒。点“取消本次运行”可中止等待。整组评测未完成就中断时，保留当前页的草稿，检查后可重试。"),
    (("路线待刷新", "重复记分", "重复计分", "重复交卷", "重复提交成绩"),
     "看到“成绩已保存”后，点“仅刷新学习路线”即可。如果保存状态待确认，请保留当前页面和原答案，再次提交同一份答卷。主动重练会另记一次成绩。"),
)


def is_product_question(text):
    text = (text or "").casefold()
    return (any(cue.casefold() in text for cue in ALL_CUES)
            or any(cue in text for cues, _ in GUIDE_TOPICS for cue in cues))


def _recommend(store, current):
    profile = store.profile()
    tasks = [task for task in store.schedule() if task["day"] == date.today().isoformat()]
    if tasks:
        task = tasks[0]
        if task["kind"] == "review":
            mistake = next((row for row in store.list_mistakes() if row["exercise_id"] == task["item"]), None)
            name = mistake["title"] if mistake else "到期错题"
            why, link, label = "复习优先级最高", "mistakes", "我的错题本"
        elif task["kind"] == "build":
            project = PROJECT_BY_ID[PROJECT_FOR[task["item"]]]
            name, why, link, label = project.title, "今日路线已安排课程和同主题练习", "build", "项目工坊"
        elif task["kind"] == "practice":
            name, why, link, label = TOPICS[task["item"]] + "练习", "巩固今日课程并留下正式作答证据", "practice", "智能练习"
        else:
            lesson = next((x for x in LESSONS if x["id"] == task["item"]), None)
            name = lesson["title"] if lesson else "下一节课"
            why, link, label = "符合先修关系并属于当前学习路线", "learn", "知识学习"
        return (f"**我建议现在先做：{name}。**\n\n原因是{why}。这项约 {task['minutes']} 分钟，"
                f"今天预算 {profile['minutes']} 分钟。\n\n[打开{label}](?page={link})")
    mistakes = store.list_mistakes(False, due_only=True)
    if mistakes:
        return (f"今天的路线任务已完成。我建议检查 **{mistakes[0]['title']}**，先不看参考解答，"
                f"解释上次的错误原因再重做。\n\n[打开我的错题本](?page=mistakes)")
    if current == "项目工坊":
        return ("今天的计划已完成。可以先运行上次保存的作品，再完成它的输出验收；"
                "如果暂时没有作品，去项目工坊选择与当前课程对应的小项目。\n\n[打开项目工坊](?page=build)")
    return ("今天的计划已完成。建议从学习报告中选一个尚未练过的子技能，做一道独立题；"
            "如果你告诉我具体目标，我可以把它拆成课程、练习和作品步骤。\n\n[查看学习报告](?page=report)")


def _introduction():
    return ("你好，我是这个 Python 学习应用里的 **AI 编程导师**。我可以陪你从理解知识点走到动手练习，"
            "也能带你找到应用里合适的学习工具。\n\n"
            "**我能帮你做这些事**\n"
            "- **讲清概念**：用例子解释 Python 语法、运行结果和常见误区，也可以按你的基础调整讲解节奏。\n"
            "- **引导你解题**：先了解你的想法，再逐步给提示、检查推理；你可以说“给我一点提示”或“再多给一点线索”。\n"
            "- **排查代码问题**：描述预期结果和实际结果，或附上代码与完整报错，我会帮你定位线索、解释原因并建议检查步骤。\n"
            "- **安排练习**：推荐课程、练习、错题复习或小项目，也能按主题出题并带你逐步练习。\n"
            "- **介绍应用功能**：说明任一板块的用途和操作方式，并提供直接打开页面的入口。\n\n"
            "**应用里可以继续做什么**\n"
            "[知识学习](?page=learn)有课程讲解、例题和实验，[算法可视化](?page=visual)可逐步观察列表变化。[智能练习](?page=practice)支持提示、试跑和正式评测；"
            "[项目工坊](?page=build)可以运行并保存小作品；[错题本](?page=mistakes)用于复习；"
            "[学习路线](?page=plan)和[学习报告](?page=report)帮助你安排与回顾进度。\n\n"
            "**使用边界**\n"
            "对话中的讲解和试答不会自动记为正式练习成绩。在练习、专项训练或对话里正式提交后才记分。"
            "运行代码请使用应用中的运行入口，正式评测和项目运行需要 Docker。模型 API 是可选配置，"
            "未配置时仍可使用本地课程、题库和基础辅导。\n\n"
            "你可以直接试试：“解释一下 for 循环”“帮我看这段报错”“给我一道列表练习”或“根据今天的任务推荐下一步”。")


def response(text, current, store):
    """Answer module capability, operation and data-backed next-step questions."""
    raw = (text or "").casefold()
    for cues, answer in GUIDE_TOPICS:
        if any(cue in raw for cue in cues):
            return answer, "teacher"
    if any(cue in raw for cue in SELF_CUES) or raw.rstrip("吗呢？?。 ") in ("你能帮我", "你可以帮我"):
        return _introduction(), "teacher"
    if any(cue in raw for cue in RECOMMEND_CUES):
        return _recommend(store, current), "planner"
    page = next((name for alias, name in sorted(ALIASES.items(), key=lambda item: -len(item[0]))
                 if alias.casefold() in raw), None)
    if not page:
        page = next((name for name in PAGES if name.casefold() in raw), None)
    if page is None and any(cue in raw for cue in ("这个", "当前", "这里", "本页")):
        page = current
    wants_all = any(cue in raw for cue in ("所有", "全部", "每个", "整体", "都有哪些", "产品地图"))
    if wants_all:
        overview = [
            ("今天学习", "[首页](?page=home)看今日任务；[AI 编程导师](?page=tutor)问概念、贴代码和寻求规划。"),
            ("知识与项目", "[知识学习](?page=learn)看课、拆例题、做实验，[算法可视化](?page=visual)逐步播放代码与数据变化。[项目工坊](?page=build)运行作品、验收和保存。"),
            ("练习与纠错", "[智能练习](?page=practice)正式提交；[专项训练](?page=special)按主题出题；"
                         "[在线编程](?page=editor)运行脚本；[错题本](?page=mistakes)复习到期题。"),
            ("学习进度", "[学习路线](?page=plan)看先修任务；[学习报告](?page=report)看证据和下一项推荐练习。"),
            ("个人设置", "[个人中心](?page=profile)修改目标和学习摘要；[系统设置](?page=settings)查看 Docker 和模型用量，选择仅在本机辅导。"),
        ]
        lines = "\n".join(f"- **{name}**　{detail}" for name, detail in overview)
        return (f"**应用分为五组、包含 {len(PAGES)} 个页面。**\n\n" + lines +
                "\n\n你可以问我“这个板块怎么用”，或“根据今天的任务给我推荐下一步”。"), "teacher"
    if page is None:
        return None
    item = PAGES[page]
    return (f"**{page}**\n\n**能做什么**　{item['can']}\n\n**建议怎么用**　{item['do']}\n\n"
            f"[打开{page}页面](?page={item['link']})\n\n"
            "如果你希望我结合当前路线安排具体先后顺序，可以说“推荐我下一步”。"), "teacher"

