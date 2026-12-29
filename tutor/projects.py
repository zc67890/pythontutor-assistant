"""A scheduled project and an optional practical case for every lesson."""

from .project_model import Project
from .training_cases import TRACKS
from .knowledge import BY_SKILL


COURSE_PROJECTS = (
    Project(
        "moon", "月球快递 · 初次出发", "🚀", 1, 8, ("语法",),
        "用 print 给月球车发指令，收集星星，把补给运到旗帜旁。",
        "让车沿着发光的小路行驶。输出 R 向右、D 向下、L 向左、U 向上。",
        "# 每个字母代表一步\nprint('RR')\nprint('D')",
        "", "RR\nD", "先试着把 D 改成 DD，观察车停在哪里。", "再写一条 print 指令，让车拿到所有星星并到达终点。", "从当前位置开始数格子。多条 print 按从上到下的顺序执行，换行不会让车回到起点。",
    ),
    Project(
        "crater", "月球快递 · 环形山", "🌒", 1, 15, ("循环", "字符串"),
        "把重复路段交给循环，绕开月坑，沿途收集两颗星。",
        "输出 R 向右、D 向下、L 向左、U 向上。观察两段重复的阶梯。",
        "for step in range(1):\n    print('RR')\n    print('D')",
        "", "RR\nD", "改动 range 里的次数，让车走完两段阶梯。", "在循环结束后追加一段指令，收集两颗星并抵达旗帜。", "把缩进内的两行看成一段路。最后一段不重复的移动应写在循环外面。",
    ),
    Project(
        "rover", "月球快递 · 自动驾驶", "🛰️", 3, 40, ("队列", "集合", "算法"),
        "用队列探索月面，试着让程序自己找出绕过岩石的路线。",
        "坐标从左上角 (0, 0) 开始。输出 R、D、L、U 分别表示右、下、左、上。",
        """from collections import deque

ground = ['.#..#.', '...#..', '#..##.', '......']
directions = [(1, 0, 'R'), (0, 1, 'D')]
queue = deque([(0, 0, '')])
seen = {(0, 0)}
goal = (2, 2)
while queue:
    x, y, path = queue.popleft()
    if (x, y) == goal:
        print(path)
        break
    for dx, dy, step in directions:
        a, b = x + dx, y + dy
        if 0 <= a < 6 and 0 <= b < 4 and ground[b][a] == '.':
            if (a, b) not in seen:
                seen.add((a, b))
                queue.append((a, b, path + step))""",
        "", "DRRD", "把目标从 (2, 2) 改为旗帜坐标 (5, 3)。", "加入向左、向上两种移动，试着把目标改为 (0, 3)，最后再把目标设回终点。", "队列的每一项保存位置与到达这里的路线。左移的增量是 (-1, 0)，已访问集合能避免来回打转。",
    ),
    Project(
        "clock", "倒计时翻牌钟", "⏱️", 1, 10, ("运算符",),
        "把一串秒数变成播放器上的时间。", "用整除取整分钟，用余数保留秒数。",
        "seconds = 187\nminutes = seconds // 60\nleft = seconds % 60\nprint(f'{minutes:02d}:{left:02d}')",
        "", "03:07", "用 59、60、61 和 3601 测试翻分。", "添加小时位，让 3601 显示为 01:00:01。", "一小时有 3600 秒。先扣掉完整的小时，再把余量拆成分和秒。",
    ),
    Project(
        "stars", "星座坐标卡", "✨", 1, 15, ("元组", "循环"),
        "用坐标把星星点亮，画出专属的星座。", "每一对数字都表示一颗星在画布上的列和行。",
        "stars = [(0, 1), (1, 0), (2, 1), (3, 2), (4, 1)]\nfor y in range(3):\n    row = ''\n    for x in range(5):\n        row += '*' if (x, y) in stars else '.'\n    print(row)",
        "", ".*...\n*.*.*\n...*.", "加一颗 (2, 2) 位置的星。", "加宽画布，用两组坐标拼出自己的姓名首字母。", "先画一个 5 列 3 行的格子。从左上角开始，x 向右、y 向下。",
    ),
    Project(
        "cloud", "我的关键词云", "☁️", 1, 15, ("字典", "字符串"),
        "把兴趣清单变成词云，出现越频繁的词显示得越大。", "输入用空格分开的词语，每行输出一个词和它的次数。",
        "words = input().split()\ncounts = {}\nfor word in words:\n    counts[word] = counts.get(word, 0) + 1\nfor word, count in counts.items():\n    print(word, count)",
        "太空 音乐 猫 太空 Python 音乐 旅行 太空 星球 猫 太空", "太空 4\n音乐 2\n猫 2\nPython 1\n旅行 1\n星球 1",
        "在输入中多加几次你最喜欢的词，预测哪个词最大。", "增加一个过滤开关，隐藏只出现过一次的词。", "在最后一个循环里根据 count 决定是否 print。保留每行“词 次数”的输出格式。",
    ),
    Project(
        "duo", "默契雷达", "🎧", 1, 12, ("集合",),
        "比较两份歌单，看看共同爱好有多少。", "用交集找共同爱好，再除以并集大小。",
        "a = {'爵士', '民谣', '摇滚'}\nb = {'爵士', '电子', '民谣'}\nprint('共同喜欢', ' / '.join(sorted(a & b)))\nprint(f'默契度 {len(a & b) / len(a | b):.0%}')",
        "", "共同喜欢 民谣 / 爵士\n默契度 50%", "给第二份歌单加上摇滚。", "处理两份歌单都为空的情况，推荐对方独有的风格。", "先检查并集是否为空。对方独有的风格可以通过集合差获得。",
    ),
    Project(
        "combo", "连击计分器", "⚡", 2, 20, ("作用域", "函数"),
        "为两位选手各做一个独立的连击记录。", "用闭包保留上一次的连击数。",
        "def player():\n    hits = 0\n    def hit():\n        nonlocal hits\n        hits += 1\n        return '★' * hits\n    return hit\n\nred = player()\nblue = player()\nprint(red(), red(), blue())",
        "", "★ ★★ ★", "在末尾再调用一次 blue，猜猜会多几颗星。", "让每位玩家可以选择不同的得分符号。", "把符号放进外层函数的参数。每次调用 player 都会产生一份新的 hits。",
    ),
    Project(
        "tree", "递归雪松", "🌲", 2, 20, ("递归", "字符串"),
        "一层层长出一棵字符树。", "先递归画上层，再回到本层补一排枝叶。",
        "height = 4\ndef pine(n):\n    if n == 0:\n        return\n    pine(n - 1)\n    print(' ' * (height - n) + '*' * (2 * n - 1))\n\npine(height)",
        "", "   *\n  ***\n *****\n*******", "让树长到 7 层。", "为树加一根居中的树干，把树顶换成星星。", "树干左边需要 height 减一格空白。把它放在最外层调用之后。",
    ),
    Project(
        "tickets", "星际售票机", "🎟️", 1, 15, ("异常处理", "输入输出"),
        "让售票机遇到写错的数量时继续工作。", "一行输入多个订单，逐个给出结果。",
        "for raw in input().split():\n    try:\n        count = int(raw)\n    except ValueError:\n        print('请填整数')\n        continue\n    print('票价', count * 8, '元')",
        "2 hi 3", "票价 16 元\n请填整数\n票价 24 元", "输入 0、-3 和 1.5，看看哪些能转为整数。", "限定每单 1 到 5 张，并在最后输出有效订单总价。", "先转换、再检查范围，确认合格才更新总额。",
    ),
    Project(
        "postcard", "未来明信片", "💌", 1, 20, ("文件", "字符串"),
        "给未来的自己写一张卡片，并在临时文件里读回它。", "使用 UTF-8 保存中文。临时文件随本次运行清理，可下载作品笔记留存。",
        "from pathlib import Path\nfrom tempfile import TemporaryDirectory\n\nwith TemporaryDirectory() as folder:\n    path = Path(folder) / 'card.txt'\n    path.write_text('给明天的我\\n今天做出了第一件作品', encoding='utf-8')\n    for line in path.read_text(encoding='utf-8').splitlines():\n        print('✦', line)",
        "", "✦ 给明天的我\n✦ 今天做出了第一件作品", "把祝福语换成自己的话。", "用追加模式写入日期和署名。", "在读取之前用 path.open('a', encoding='utf-8') 打开，记得处理换行。",
    ),
    Project(
        "password", "随机密码制造机", "🔐", 1, 20, ("模块", "字符串", "循环"),
        "用 secrets 模块生成随机示例。课堂输出会显示在屏幕上，请勿用作真实密码。",
        "先跑通密码生成器，再改变长度和字符集合。",
        "import secrets\n\nchars = 'abcdefghijkmnpqrstuvwxyz23456789'\nlength = 12\npassword = ''.join(secrets.choice(chars) for _ in range(length))\nprint(password)\nprint('长度:', len(password))",
        "", "长度: 12", "把 length 改成 20，并观察输出长度。", "增加一个参数，让使用者选择 8、12 或 20 位。", "随机抽取 12 次字符并用 join 连接，最后用 len 检查结果。",
    ),
    Project(
        "ascii", "照片变字符画", "🖼️", 1, 20, ("字符串", "循环", "列表"),
        "用数字代表亮度，把小猫或自己的图片变成一张字符画。",
        "输入中的数字越大，像素越亮。代码用数字作下标，选出对应的字符。",
        """import sys

shades = ' .:-=+*#%@'
for row in sys.stdin:
    line = ''
    for digit in row.strip():
        line += shades[int(digit)]
    print(line)""",
        "090000090\n099000990\n099999990\n090999090\n099909990\n009999900",
        " @     @ \n @@   @@ \n @@@@@@@ \n @ @@@ @ \n @@@ @@@ \n  @@@@@  ",
        "将字符表倒过来，看看亮和暗如何对调。", "给整张图添加边框，或者用自己的图片创作头像。",
        "用 shades[::-1] 反转字符表。记得保留十个位置，才能覆盖 0 到 9 的亮度。",
    ),
    Project(
        "bmi", "BMI 计算器", "📏", 1, 25, ("输入输出", "类型", "条件判断"),
        "用示例身高（米）和体重（千克）练习计算与分支。示例区间仅供成人编程演示。",
        "先输入一组数据跑通，再增加边界检查。",
        "height = float(input())\nweight = float(input())\nbmi = weight / (height * height)\nprint(f'BMI: {bmi:.1f}')\nif bmi < 18.5:\n    print('偏低')\nelif bmi < 24:\n    print('适中')\nelse:\n    print('偏高')",
        "1.70\n65", "BMI: 22.5\n适中", "把身高改成 0，观察错误。然后在除法前检查身高必须大于 0。", "增加对非数字输入的提示，或让用户选择公制和英制。", "input 得到字符串，float 负责转换，elif 按从低到高的边界选择一个分支。",
    ),
    Project(
        "guess", "猜数字小游戏", "🎯", 1, 30, ("输入输出", "循环", "条件判断"),
        "让程序藏一个数字，玩家反复猜测，直到收到“太大、太小或猜中”的反馈。",
        "先用固定答案玩通一局，再加入随机答案和次数限制。",
        "answer = 7\nfor attempt in range(3):\n    guess = int(input())\n    if guess == answer:\n        print('猜中了')\n        break\n    if guess < answer:\n        print('太小')\n    else:\n        print('太大')\nelse:\n    print('答案是', answer)",
        "3\n8\n7", "太小\n太大\n猜中了", "把 answer 改成别的数，并给出三次不同的猜测。", "把 for 改成 while，记录玩家已经猜了几次，并允许输入 q 退出。", "循环的 else 只在没有 break 时执行，比较顺序可以先处理相等的情况。",
    ),
    Project(
        "ledger", "迷你记账本", "🧾", 2, 35, ("项目", "字典", "循环", "函数"),
        "把几笔消费按类别汇总，做出一眼能看懂的终端账单。",
        "先使用固定记录跑通汇总，再加一类消费和退款。",
        "def summarize(rows):\n    totals = {}\n    for category, cents in rows:\n        totals[category] = totals.get(category, 0) + cents\n    return totals\n\nrows = [('交通', 250), ('午餐', 1200), ('交通', -50)]\nfor category, cents in summarize(rows).items():\n    print(category, f'{cents / 100:.2f} 元')",
        "", "交通 2.00 元\n午餐 12.00 元", "增加一笔“图书”支出，并检查退款后金额是否正确。", "让用户连续输入“类别 金额”，输入空行后输出汇总。", "字典按类别保存累计值，get 的默认值处理第一次出现的类别，金额用整数分避免舍入误差。",
    ),
    Project(
        "quiz", "终端知识问答", "🧠", 2, 30, ("输入输出", "字典", "循环", "字符串"),
        "做一个会计分的 Python 小测验，答对时立刻看到反馈。",
        "先跑通两道固定题，再替换题面和答案。",
        "questions = {\n    'Python 用什么关键字定义函数？': 'def',\n    '列表的第一个下标是多少？': '0',\n}\nscore = 0\nfor question, answer in questions.items():\n    print(question)\n    if input().strip().lower() == answer:\n        print('答对了')\n        score += 1\n    else:\n        print('再试试，答案是', answer)\nprint(f'得分: {score}/{len(questions)}')",
        "def\n1", "Python 用什么关键字定义函数？\n答对了\n列表的第一个下标是多少？\n再试试，答案是 0\n得分: 1/2", "把标准输入第二行改为 0，再看得分。", "加入难度标签，并在结束时根据得分显示“继续练习、不错、挑战下一关”。", "items 遍历题目和答案，strip 清理输入，score 只在答案匹配时加一。",
    ),
    Project(
        "todo", "待办清单", "✅", 2, 35, ("列表", "循环", "函数"),
        "做一个能添加、完成和展示任务的终端清单。",
        "先运行预置任务，再加入一个新任务。",
        "tasks = ['读 Python 课程', '完成一个小项目']\n\ndef show():\n    for index, task in enumerate(tasks, 1):\n        print(f'{index}. [ ] {task}')\n\nshow()\ntasks.append('写学习笔记')\nprint('--- 更新后 ---')\nshow()",
        "", "1. [ ] 读 Python 课程\n2. [ ] 完成一个小项目\n--- 更新后 ---\n1. [ ] 读 Python 课程\n2. [ ] 完成一个小项目\n3. [ ] 写学习笔记", "给列表再加一项自己的任务。", "让用户选择要完成的任务编号，把对应的 [ ] 改成 [x]。", "列表保存顺序，enumerate 生成展示编号，函数把展示逻辑集中起来。",
    ),
    Project(
        "pattern", "几何画布", "🔷", 2, 25, ("循环", "字符串", "函数"),
        "用文本字符画出一个会随边长变化的几何图形，不依赖窗口和图形库。",
        "先改变边长，观察图形怎样长大，再加入另一个字符。",
        "def square(size, mark='*'):\n    for row in range(size):\n        if row in (0, size - 1):\n            print(mark * size)\n        else:\n            print(mark + ' ' * (size - 2) + mark)\n\nsquare(5, '#')",
        "", "#####\n#   #\n#   #\n#   #\n#####", "把 size 改成 8，注意中间空格和边框宽度。", "绘制三角形或棋盘，并让用户选择图案字符。", "函数参数控制图形大小和字符，循环分别处理顶部、底部和中间行。",
    ),
    Project(
        "pet", "口袋小水母", "🪼", 2, 25, ("类", "条件判断"),
        "领养一只水母，喂食后看看能量条怎样变化。", "把名字和能量保存在每个实例上。",
        "class Jelly:\n    def __init__(self, name):\n        self.name = name\n        self.power = 1\n\n    def feed(self, amount):\n        self.power = min(8, self.power + amount)\n        print(self.name, '♥' * self.power)\n\npet = Jelly('泡泡')\npet.feed(1)\npet.feed(3)",
        "", "泡泡 ♥♥\n泡泡 ♥♥♥♥♥", "改个名字，试试一次喂 10 份会怎样。", "再养一只，增加游泳方法，每次游泳消耗 1 点能量。", "每个实例都有独立的 self.power。扣减时用 max 保证下界。",
    ),
    Project(
        "mosaic", "像素织布机", "🧶", 2, 18, ("推导式", "运算符"),
        "把一条计算规则织成彩色方格。", "用两种数字表示两种颜色，每行输出一排像素。",
        "size = 8\nfor y in range(size):\n    row = [str((x + y) % 2) for x in range(size)]\n    print(''.join(row))",
        "", "01010101\n10101010\n" * 3 + "01010101\n10101010", "把取余的 2 改成 3。", "试着用乘法取代加法，再挑战对称图案。", "画布识别 0 至 9 的数字，每个数字对应一种颜色。保持各行宽度相同。",
    ),
    Project(
        "rank", "运动会排行榜", "🏆", 2, 15, ("排序", "元组"),
        "给运动员排出名次，看看同分时谁先上榜。", "按积分从高到低排序，同分保留报名次序。",
        "scores = [('Bo', 8), ('Ada', 8), ('Lin', 9)]\nrank = sorted(scores, key=lambda row: row[1], reverse=True)\nfor i, (name, points) in enumerate(rank, 1):\n    print(i, name, points)",
        "", "1 Lin 9\n2 Bo 8\n3 Ada 8", "加入一名得 10 分的选手。", "同分时按姓名升序，且只打印前三名。", "用负分数和姓名组成排序键，改回默认升序。切片可以留下前三名。",
    ),
    Project(
        "radar", "宝箱定位雷达", "📡", 2, 25, ("算法", "循环"),
        "沿着有序坐标寻找宝箱，亲眼看到搜索区间缩小。", "雷达每轮只探测中间一个位置。",
        "left, right = 1, 16\ntarget = 10\nwhile left <= right:\n    mid = (left + right) // 2\n    print(left, right, '探测', mid)\n    if mid == target:\n        print('找到宝箱')\n        break\n    if mid < target:\n        left = mid + 1\n    else:\n        right = mid - 1",
        "", "1 16 探测 8\n9 16 探测 12\n9 11 探测 10\n找到宝箱", "把范围扩大到 1024，预测还需要探测几次。", "增加探测计数，宝箱在范围外时也要给出反馈。", "在 while 前初始化计数。循环正常结束而没有执行 break 时会进入循环的 else。",
    ),
    Project(
        "testbot", "过山车检票员", "🎢", 2, 20, ("测试", "条件判断"),
        "帮游乐场找出身高恰好达标却不能进场的错误。", "用三张测试票核对规则，满 120 厘米可入场。",
        "def allowed(cm):\n    return cm >= 120\n\nfor cm, expected in [(119, False), (120, True), (121, True)]:\n    assert allowed(cm) == expected, f'核对 {cm} 厘米'\n    print(cm, '✓')",
        "", "119 ✓\n120 ✓\n121 ✓", "把 >= 改成 >，找出第一张未通过的票，再修好。", "新增 190 厘米上限，测试刚好达到和超过上限的情况。", "为下限和上限分别准备相邻的整数样例，断言里的消息能定位哪张票失败了。",
    ),
    Project(
        "pulse", "节拍打字机", "🎵", 3, 20, ("生成器", "循环"),
        "用生成器编一段可随时暂停的鼓点谱。", "每次 next 都只消耗一个鼓点。",
        "def beat():\n    while True:\n        yield '咚'\n        yield '哒'\n        yield '哒'\n\nsong = beat()\nfor _ in range(2):\n    print(' '.join(next(song) for _ in range(3)))",
        "", "咚 哒 哒\n咚 哒 哒", "把第二个哒换成休止符。", "每四拍加一记重音，把谱子延长到四小节。", "生成器会持续产出。始终限制取值次数，避免对无限流直接调用 list。",
    ),
    Project(
        "menu", "深夜咖啡馆", "☕", 2, 18, ("类型标注", "字典"),
        "做一张能区分免费饮料和售罄饮料的菜单。", "使用 int | None 表达查价结果。",
        "def price(name: str) -> int | None:\n    menu = {'水': 0, '可可': 12}\n    return menu.get(name)\n\nfor drink in ['水', '可可', '牛奶']:\n    n = price(drink)\n    print(drink, '暂无供应' if n is None else f'{n} 元')",
        "", "水 0 元\n可可 12 元\n牛奶 暂无供应", "增加一款免费饮品和一款收费饮品。", "输入多杯饮料，输出合计和缺货清单。", "零元是有效价格。先排除 None，再累加。",
    ),
    Project(
        "gate", "太空港登机牌", "🎫", 2, 15, ("输入校验", "字符串"),
        "把舱位代码转成登机牌，拦住无效座位。", "每个座位号应由 A 或 B 和 1 至 9 的一位数字组成。",
        "for raw in input().split():\n    seat = raw.upper()\n    if len(seat) == 2 and seat[0] in 'AB' and seat[1] in '123456789':\n        print('登机', seat)\n    else:\n        print('核对', raw)",
        "a1 B3 C9 B0", "登机 A1\n登机 B3\n核对 C9\n核对 B0", "开放 C 舱，保留座位号限制。", "加入查重，a1 和 A1 只能通过一次。", "先把大小写统一，再用集合保存成功登机的座位号。",
    ),
    Project(
        "kit", "装备探测器", "🧰", 2, 15, ("第三方库", "模块"),
        "打印一张当前 Python 环境的装备卡。", "用标准库查询模块信息，看看不同环境有哪些工具。",
        "from importlib.util import find_spec\n\nfor name in ['math', 'json', 'my_missing_tool_xyz']:\n    status = '已找到' if find_spec(name) else '未找到'\n    print(name, status)",
        "", "math 已找到\njson 已找到\nmy_missing_tool_xyz 未找到", "把 pandas 和 statistics 加入清单。", "同时标出哪些属于标准库，统计可用模块的总数。", "用 sys.stdlib_module_names 查看标准库名单。网页只检查容器里的环境。",
    ),
    Project(
        "headline", "网页标题收藏夹", "🗞️", 2, 20, ("网络", "字符串"),
        "把 HTML 文本中的标题摘出来，生成一条可收藏的书签。", "直接解析粘贴的单行 HTML 示例，整个过程离线完成。",
        "from html.parser import HTMLParser\n\nclass Bookmark(HTMLParser):\n    reading = False\n    def handle_starttag(self, tag, attrs):\n        self.reading = tag == 'title'\n    def handle_endtag(self, tag):\n        if tag == 'title':\n            self.reading = False\n    def handle_data(self, text):\n        if self.reading:\n            print('★', text.strip())\n\nBookmark().feed(input())",
        "<title>月球日报</title><p>今天发现了星星</p>", "★ 月球日报", "修改标题和正文，观察哪部分会进入书签。", "增加没有标题时的默认名称，再试试提取 h1。", "解析器遇到起始标签、文本和结束标签会分别调用方法。用布尔属性记录当前位置。",
    ),
)

TRAINING = tuple(case for cases in TRACKS.values() for case in cases)
PROJECTS = COURSE_PROJECTS + TRAINING
PROJECT_BY_ID = {item.id: item for item in PROJECTS}

PROJECT_FOR = {
    "basics": "moon",
    "values": "bmi",
    "operators": "clock",
    "conditionals": "guess",
    "loops": "crater",
    "strings": "ascii",
    "lists": "todo",
    "tuples": "stars",
    "dicts": "cloud",
    "sets": "duo",
    "functions": "pattern",
    "scope": "combo",
    "recursion": "tree",
    "exceptions": "tickets",
    "files": "postcard",
    "modules": "password",
    "classes": "pet",
    "comprehensions": "mosaic",
    "sorting": "rank",
    "complexity": "radar",
    "queues": "rover",
    "testing": "testbot",
    "iterators": "pulse",
    "type_hints": "menu",
    "security": "gate",
    "io": "quiz",
    "packages": "kit",
    "urls": "headline",
    "project": "ledger",
}
CASE_FOR = {BY_SKILL[p.skills[0]]["id"]: p.id for p in TRAINING}
LESSON_FOR = {v: k for mapping in (PROJECT_FOR, CASE_FOR) for k, v in mapping.items()}
PROJECT_ORDER = [*PROJECT_FOR.values(), *(p.id for p in TRAINING)]

