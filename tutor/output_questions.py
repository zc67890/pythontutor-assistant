"""Curated single-answer tracing exercises. IDs are stable across edits to the text."""
import random
import re
from .knowledge import BY_SKILL
from .skill_graph import GRAPH

# Topic | difficulty and zero-based subskill | title | source | key;distractors | explanation
# Keep row numbers stable for stored submissions. Append new questions at the end.
ROWS = r"""语法|10|分支外的打印|x = 2\nif x > 3:\n    x += 5\nprint(x + 1)|3;2;8;无输出|2 没有超过 3，缩进里的加法被跳过。最后一行在分支外，仍会计算 2 + 1。
语法|11|标签里的符号|tag = 'Py#3'  # version\nprint(len(tag))|4;2;3;5|引号内的井号是普通字符。引号外的注释不属于 tag，所以共四个字符。
语法|22|交换两个分数|a, b = 7, 2\na, b = b, a - b\nprint(a, b)|2 5;2 0;7 5;5 2|先用旧值算出右侧的 2 和 5，再分别赋给 a、b。
语法|23|跨行的总价|cost = (12 + 8\n        * 2)\nprint(cost)|28;40;20;报错|括号允许换行，乘法仍优先，先算 8 × 2，再加 12。
语法|30|缩进和循环|x = 0\nfor i in [1, 2, 3]:\n    if i != 2:\n        x += i\n    x += 1\nprint(x)|7;6;5;9|加 1 的语句在循环内、条件外，三轮都执行。另有 1 和 3 两次加到 x 上。
类型|10|混合算术|x = 5 + 2.0\nprint(type(x).__name__, x)|float 7.0;int 7;float 7;str 52.0|整数与浮点数相加会得到浮点数，类型名是 float。
类型|11|前导零|code = '07'\nprint(code * 2)|0707;14;77;07|字符串乘 2 会重复整段文本，两个零都保留。
类型|22|两个空值|print(bool('0'), bool([]))|True False;False False;True True;False True|字符串含一个字符，非空为真。空列表为假。
类型|23|负数转整数|n = -3.8\nprint(int(n), round(n))|-3 -4;-4 -4;-3 -3;-4 -3|int 向零截断，round 取最近整数。负数也遵循这两条规则。
类型|32|混合真值求和|values = [0, [0], '', ' ', None]\nprint(sum(map(bool, values)))|2;0;1;3|只有非空列表和含一个空格的字符串为真，求和时每个 True 贡献 1。
运算符|10|装箱余量|print(23 // 6, 23 % 6)|3 5;4 1;5 3;3 4|23 等于 6 × 3 + 5。整除得到商，取余得到剩余件数。
运算符|11|连续比较|x = 5\nprint(2 < x <= 5, x != 5)|True False;True True;False True;False False|5 大于 2 且不超过 5，但它与 5 相等。
运算符|22|短路取值|a = '' or 'Py'\nb = 0 and 9\nprint(a, b)|Py 0;True False;Py 9;True 0|or 取到第一个真值 Py，and 遇到 0 直接返回 0。它们可以返回原操作数。
运算符|23|负号和平方|print(-2 ** 2, (-2) ** 2)|-4 4;4 4;-4 -4;4 -4|左侧先求幂再取负，右侧底数是括号内的负二。
运算符|30|负数分组|q, r = divmod(-13, 5)\nprint(q, r)|-3 2;-2 -3;-3 -2;-2 3|商向下取整为 −3。代回 −13 = 5 × (−3) + 2，余数为 2。
条件判断|10|入场规则|age, ticket = 15, True\nprint(age >= 16 and ticket)|False;True;15;16|年龄没有达到下限，and 的第一项已经为假。
条件判断|11|第一条命中的规则|n = 95\nif n >= 60:\n    print('通过')\nelif n >= 90:\n    print('优秀')|通过;优秀;通过 优秀;无输出|同一组分支命中后就结束。要把优秀单独分出来，应先判断更高的阈值。
条件判断|22|整点优惠|hour = 18\nfee = 8 if 9 <= hour < 18 else 12\nprint(fee)|12;8;18;0|优惠区间包含 9 点，不含 18 点，走 else。
条件判断|23|空和缺失|x = []\nprint(x is None, not x)|False True;True True;True False;False False|空列表的真值是假，但这个对象与 None 不同。
条件判断|31|两次独立判断|n = 8\nif n % 2 == 0:\n    n //= 2\nif n > 5:\n    n -= 1\nelse:\n    n += 3\nprint(n)|7;4;3;11|第一段把 n 改为 4。第二个 if 重新判断，4 不大于 5，于是再加 3。
循环|10|隔位求和|print(sum(range(1, 8, 2)))|16;12;20;15|从 1 起每次加 2，依次取 1、3、5、7，合计 16。
循环|11|电量倒计时|n = 10\nwhile n > 3:\n    n -= 3\nprint(n)|1;4;3;0|每轮先检查条件。10 变 7、4、1，到 1 时退出。
循环|22|跳过与停止|total = 0\nfor i in range(1, 7):\n    if i == 3:\n        continue\n    if i == 5:\n        break\n    total += i\nprint(total)|7;10;12;18|3 被跳过，5 触发退出，只有 1、2、4 进入累计。
循环|23|逐轮翻倍|x = 1\nfor n in [2, 1, 3]:\n    x = x * 2 + n\nprint(x)|21;14;17;20|每轮先翻倍再加本轮数字，x 依次为 4、9、21。
循环|32|循环的 else|x = 0\nfor n in [1, 3, 5]:\n    if n % 2 == 0:\n        break\n    x += n\nelse:\n    x *= 2\nprint(x)|18;9;0;10|没有偶数触发 break，循环正常走完后执行 else，把 9 翻倍。
字符串|10|倒着隔位取字母|s = 'Python'\nprint(s[::-2])|nhy;nohtyP;Pto;ntP|从末尾下标 5 出发，每次向左两位，依次取 n、h、y。
字符串|11|清理两端|s = '  Py Thon  '\nprint(len(s.strip()))|7;6;9;11|strip 只去掉首尾空白，中间的空格仍占一位。
字符串|22|空字段的位置|parts = 'a,,b,'.split(',')\nprint(len(parts), '-'.join(parts))|4 a--b-;2 a-b;3 a--b;4 a-b-|显式用逗号切分会保留中间和结尾的空串，四段用三个短横线连接。
字符串|23|订单编号|n = 7\nprint(f'ID-{n:03d}')|ID-007;ID-7;ID-700;ID-0007|03d 指定十进制整数至少显示三位，缺的两位在左侧补零。
字符串|30|替换与切片|s = 'banana'\nt = s.replace('a', 'o', 2)\nprint(t[1:5], s.count('a'))|onon 3;onon 1;anan 3;onon 0|只替换前两个 a 得到 bonona，切片取 onon。原字符串未变，仍有三个 a。
列表|10|末尾的座位|a = [3, 8, 5, 2]\nprint(a[-2] + a[0])|8;5;11;10|倒数第二项是 5，首项是 3，求和得到 8。
列表|11|隔一个取一个|a = [9, 8, 7, 6, 5]\nprint(a[1:5:2])|[8, 6];[9, 7, 5];[8, 7, 6, 5];[8, 6, 5]|从下标 1 起每次加 2，只取下标 1 和 3。
列表|22|两次入库|a = [1]\na.append([2, 3])\na.extend([4, 5])\nprint(len(a), a[1])|4 [2, 3];5 2;3 [2, 3];4 2|append 整体加入一个列表，extend 再逐项加入两个整数，外层共有四项。
列表|23|删除中的下标|a = [2, 4, 6, 7]\nfor n in a:\n    if n % 2 == 0:\n        a.remove(n)\nprint(a)|[4, 7];[7];[2, 6, 7];[6, 7]|删除 2 后，4 前移而被跳过。下一次读到 6 并删除，留下 4 和 7。
列表|31|浅复制的行|a = [[1], [2]]\nb = a[:]\nb[0].append(8)\nb[1] = [9]\nprint(a)|[[1, 8], [2]];[[1], [2]];[[1, 8], [9]];[[1], [9]]|切片只复制外层。第一行仍共享，第二行的重新绑定只作用于 b。
元组|10|坐标解包|x, y = (3, 7)\nprint(y - x)|4;-4;10;37|按位置拆开后 x 是 3，y 是 7。
元组|11|单个数据|t = (5,)\nprint(t * 2)|(5, 5);10;[5, 5];(10,)|逗号构成单元素元组，乘 2 重复序列。
元组|22|拼接后的长度|a = (1, 2)\nb = a + (3,)\nprint(len(a), len(b))|2 3;3 3;2 2;报错|拼接创建新元组，a 仍有两项，b 多一项。
元组|23|可变成员|t = ('A', [1])\nt[1].append(2)\nprint(t[1])|[1, 2];[1];[2];报错|元组的第二个位置仍指向原列表，列表本身允许修改。
元组|30|中间的成绩|a, *b, c = (8, 3, 5, 2)\nprint(a - c, sum(b))|6 8;8 6;6 3;10 8|首尾分别交给 a 和 c，星号收集中间的 3、5，求和为 8。
字典|10|库存更新|d = {'tea': 2}\nd['tea'] += 3\nprint(len(d), d['tea'])|1 5;2 5;1 3;2 3|同名键更新值，键数保持 1，库存从 2 变成 5。
字典|11|缺失的价格|d = {'x': 0}\nprint(d.get('x', 7), d.get('y', 7))|0 7;7 7;0 0;报错|键 x 存在所以取出 0。只有键 y 缺失时才用默认值 7。
字典|22|按键取总价|d = {'A': 3, 'B': 5, 'AA': 4}\ns = 0\nfor k, v in d.items():\n    if 'A' in k:\n        s += v\nprint(s)|7;3;12;4|键 A 和 AA 都包含 A，所以加上对应的 3 和 4。
字典|23|统计两个字母|s = 'A man, a plan, a canal, panama'\nd = {}\nfor ch in s:\n    if ch in d:\n        d[ch] += 1\n    else:\n        d[ch] = 1\nprint(d['a'] + d['m'])|11;10;12;13|字典区分大小写。小写 a 出现 9 次，m 出现 2 次，开头的大写 A 不计入，合计 11。
字典|33|按首字母分组|d = {}\nfor w in ['ant', 'bee', 'ape']:\n    d.setdefault(w[0], []).append(w)\nprint(len(d), d['a'][-1])|2 ape;3 ape;2 ant;1 bee|首字母只有 a、b 两种，a 组依次收下 ant、ape，末项是 ape。
集合|10|签到人数|s = set('abaca')\nprint(len(s))|3;4;5;2|相同字符只保留一份，剩下 a、b、c。
集合|11|成员资格|s = {1, 3, 5}\nprint(3 in s, 2 not in s)|True True;False True;True False;False False|3 在集合中，2 不在，两个条件都成立。
集合|22|两次出勤|a = {1, 2, 3}\nb = {2, 3, 4}\nprint(len(a & b), len(a - b))|2 1;2 2;4 1;1 2|交集是 2、3，差集只剩 1。
集合|23|稳定地展示|s = set([4, 1, 4, 2])\nprint(sorted(s)[-2])|2;4;1;报错|先去重再排序得到列表 [1, 2, 4]，倒数第二项为 2。
集合|32|只出现一天|a = {2, 4, 6}\nb = {4, 5, 6}\nprint(sum(a ^ b))|7;10;17;21|对称差集只保留在一个集合出现的 2 和 5。
函数|10|两次调用|def inc(x):\n    return x + 2\nprint(inc(inc(3)))|7;5;9;6|先算内层得到 5，再加 2 得到 7。
函数|11|默认运费|def pay(price, fee=3):\n    return price + fee\nprint(pay(8), pay(8, 0))|11 8;11 11;8 8;8 11|第一次使用默认运费，第二次传入的零会覆盖默认值。
函数|22|提前结束|def check(n):\n    if n < 0:\n        return 0\n    return n + 1\nprint(check(-2) + check(4))|5;4;3;6|负数分支立即返回 0，另一次调用返回 5。
函数|23|参数重绑|def change(x):\n    x = x + [9]\n    return x\na = [1]\nb = change(a)\nprint(len(a), len(b))|1 2;2 2;1 1;2 1|加号创建新列表，局部 x 改指向新对象，a 保持原样。
函数|31|多余的参数|def f(a, *rest, k=2):\n    return a + sum(rest) * k\nprint(f(1, 2, 3, k=3))|16;18;11;9|a 接收 1，rest 收集 2 和 3，先算 5 × 3 再加 1。
作用域|10|内外同名|x = 4\ndef f():\n    x = 9\n    return x\nprint(f(), x)|9 4;9 9;4 9;4 4|函数内赋值创建局部 x，外层仍为 4。
作用域|11|读取外层变量|a = 3\ndef f():\n    return a * 2\na = 5\nprint(f())|10;6;5;报错|函数执行时才查找全局 a，此时已更新为 5。
作用域|21|共享计数器|n = 1\ndef bump():\n    global n\n    n += 2\nbump()\nbump()\nprint(n)|5;3;1;报错|global 指向模块里的 n，两次调用各增加 2。
作用域|23|默认购物篮|def add(x, box=[]):\n    box.append(x)\n    return len(box)\nprint(add(1), add(2), add(3, []))|1 2 1;1 1 1;1 2 3;2 2 1|默认列表只创建一次，前两次共享。第三次显式传入了新的空列表。
作用域|32|闭包的状态|def make():\n    n = 0\n    def step():\n        nonlocal n\n        n += 1\n        return n\n    return step\na, b = make(), make()\nprint(a(), b(), a())|1 1 2;1 2 3;1 1 1;2 1 2|每次 make 都创建独立的 n，只有 a 被调用了两次。
递归|10|到零即停|def f(n):\n    if n == 0:\n        return 5\n    return f(n - 1)\nprint(f(2))|5;2;7;0|调用参数依次为 2、1、0，最深层的 5 被逐层返回。
递归|11|跳两级台阶|def hops(n):\n    if n <= 0:\n        return 0\n    return 1 + hops(n - 2)\nprint(hops(5))|3;2;5;4|从 5 到 3、1、−1，三次递归各加 1。
递归|22|回程顺序|def f(n):\n    if not n:\n        return ''\n    return f(n - 1) + str(n)\nprint(f(3))|123;321;0123;6|先完成更小的调用，再依次拼上 1、2、3。
递归|23|累乘展开|def f(n):\n    return 1 if n < 2 else n * f(n - 1)\nx = 1\nfor i in range(2, 5):\n    x *= i\nprint(f(4) - x)|0;24;18;1|递归和循环都得到 4 × 3 × 2，因此差是 0。
递归|32|两条递归路径|def f(n):\n    if n < 2:\n        return 1\n    return f(n - 1) + f(n - 2)\nprint(f(5))|8;5;13;7|从 f(0) 起结果依次是 1、1、2、3、5、8。
异常处理|10|转换失败|try:\n    print(int('2.5'))\nexcept ValueError:\n    print('格式错误')|格式错误;2;2.5;无输出|带小数点的文本不能直接交给 int，异常分支打印提示。
异常处理|11|没有异常时|try:\n    n = 12 // 3\nexcept ZeroDivisionError:\n    n = 0\nelse:\n    n += 1\nprint(n)|5;4;0;1|整除得到 4，没有抛出异常，执行 else 再加 1。
异常处理|22|收尾操作|n = 1\ntry:\n    n = 8 // 0\nexcept ZeroDivisionError:\n    n += 2\nfinally:\n    n *= 3\nprint(n)|9;3;6;报错|除法失败所以赋值未发生。异常分支把 1 改成 3，finally 再乘 3。
异常处理|23|跳过坏数据|s = 0\nfor x in ['4', 'x', ' 2 ', '']:\n    try:\n        s += int(x)\n    except ValueError:\n        continue\nprint(s)|6;4;0;报错|4 和带空格的 2 可以转换，字母和空串会被跳过。
异常处理|31|捕获顺序|try:\n    {}['x']\nexcept LookupError:\n    print('查找')\nexcept KeyError:\n    print('键')|查找;键;查找 键;报错|KeyError 属于 LookupError 的子类，第一条匹配后不再检查下一条。
文件|10|文件是否关闭|from io import StringIO\nwith StringIO('abc') as f:\n    s = f.read(2)\nprint(s, f.closed)|ab True;abc True;ab False;报错|read(2) 取两个字符，离开 with 后流关闭，已经读出的文本仍可用。
文件|11|读取位置|from io import StringIO\nf = StringIO('Python')\nf.read(2)\nprint(f.read(3))|tho;Pyt;thon;yth|第一次读取消耗 Py，随后从 t 开始取三个字符。
文件|22|跳过空行|from io import StringIO\nf = StringIO('red\\n\\nblue\\n')\nprint(sum(1 for s in f if s.strip()))|2;3;4;1|三行中间有一条空行，strip 后为空，末尾换行不会另算一行。
文件|23|字节与字符|s = '猫A'\nprint(len(s), len(s.encode('utf-8')))|2 4;2 2;4 4;2 3|猫的 UTF-8 编码占三个字节，A 占一个字节，总共两个字符四个字节。
文件|31|覆盖中间字符|from io import StringIO\nf = StringIO('abcd')\nf.seek(1)\nf.write('XY')\nprint(f.getvalue())|aXYd;abcdXY;aXYbcd;XYcd|定位到下标 1 后写入，会覆盖 b 和 c，末尾 d 保留。
模块|10|导入别名|import math as m\nprint(m.ceil(2.1))|3;2;2.1;报错|m 指向 math，ceil 返回不小于 2.1 的最小整数。
模块|11|模块的名字|import math as calc\nprint(calc.__name__)|math;calc;__main__;报错|别名改变当前使用的名字，模块的名称仍是 math。
模块|20|取整平方根|from math import isqrt as root\nprint(root(35) + root(36))|11;12;10;71|35 的整数平方根是 5，36 的是 6。
模块|22|导入路径|from pathlib import PurePosixPath\np = PurePosixPath('shop/cart.py')\nprint(p.parent.name, p.stem)|shop cart;shop cart.py;cart py;shop.py cart|父目录名是 shop，stem 去掉文件扩展名后是 cart。
模块|30|同一模块的引用|import math\nimport math as other\nfrom math import sqrt\nprint(math is other, sqrt is other.sqrt)|True True;True False;False True;False False|重复导入复用同一个模块对象，两种写法取得的 sqrt 也相同。
类|10|实例的分数|class Player:\n    score = 1\np = Player()\np.score += 4\nprint(p.score, Player.score)|5 1;5 5;1 5;1 1|先从类读出 1，再把 5 写入实例属性，类属性不变。
类|11|初始化昵称|class Pet:\n    def __init__(self, name):\n        self.name = name.upper()\nprint(Pet('milo').name)|MILO;milo;Milo;报错|创建实例时调用初始化方法，把昵称转成大写保存。
类|22|方法的返回值|class Bag:\n    def add(self, x):\n        self.n += x\n        return self.n\nb = Bag()\nb.n = 2\nprint(b.add(3), b.add(1))|5 6;5 3;3 1;6 6|两次方法调用共享 b 的状态，先从 2 加到 5，再到 6。
类|23|共享标签|class Box:\n    tags = []\na, b = Box(), Box()\na.tags.append('x')\nprint(len(b.tags))|1;0;2;报错|两个实例都从类上读取同一列表，原地追加对两边可见。
类|33|遮盖与删除|class C:\n    x = 2\nc = C()\nc.x = 7\nC.x = 4\na = c.x\ndel c.x\nprint(a, c.x)|7 4;4 4;7 2;报错|实例属性先遮住类属性。删除实例上的 x 后，查找回到当前类属性 4。
推导式|10|只留偶数|a = [1, 4, 5, 8]\nprint([n for n in a if n % 2 == 0])|[4, 8];[1, 5];[0, 0];[2, 4]|末尾条件只保留余数为零的元素，开头直接取原值。
推导式|11|成绩加分|a = [55, 60, 73]\nprint([x + 5 for x in a if x >= 60])|[65, 78];[60, 65, 78];[60, 73];[65, 73]|先按原始成绩筛选，55 被跳过，再给 60 和 73 加分。
推导式|22|展开座位表|rows = [[1, 2], [], [3]]\nprint([x for row in rows for x in row])|[1, 2, 3];[[1, 2], [3]];[1, 3, 2];[3]|先逐行再逐项，空行没有元素，外层的次序保持不变。
推导式|21|填零和过滤|a = [-1, 2, -3]\nprint([x if x > 0 else 0 for x in a])|[0, 2, 0];[2];[-1, 2, -3];[0, 2]|前面的条件表达式决定每项放什么，三个位置都保留。
推导式|32|配对条件|p = [(x, y) for x in range(3)\n     for y in range(3) if x < y]\nprint(len(p))|3;6;9;2|合法配对只有 (0,1)、(0,2)、(1,2)，相等的坐标被排除。
排序|10|原列表顺序|a = [4, 1, 3]\nb = sorted(a)\nprint(a[0], b[0])|4 1;1 1;4 4;1 4|sorted 返回新列表，原列表首项仍为 4。
排序|11|按长度选词|words = ['ruby', 'go', 'python']\nprint(sorted(words, key=len)[1])|ruby;go;python;报错|按长度从 2、4 到 6 排列，第二项是 ruby。
排序|22|同分先后|a = [('Bo', 9), ('An', 9), ('Cy', 7)]\na.sort(key=lambda x: x[1], reverse=True)\nprint(a[0][0])|Bo;An;Cy;报错|降序也保留相同分值的原顺序，Bo 在 An 前面。
排序|23|两个排序方向|a = [('B', 9), ('A', 9), ('C', 7)]\na.sort(key=lambda x: (-x[1], x[0]))\nprint(a[-1][0], a[0][0])|C A;A C;C B;B A|负分数让高分在前，同分按名字升序，顺序是 A、B、C。
排序|30|原地操作|a = [3, 2, 1]\nb = a\nt = a.sort()\nprint(b[0], t)|1 None;3 None;1 1;3 1|两个名字指向同一个列表，sort 原地排序并返回 None。
算法|10|第一次找到|a = [8, 3, 5, 3]\nprint(a.index(3))|1;2;3;4|index 从 0 开始查找，遇到第一个 3 就停止。
算法|11|有序插入点|from bisect import bisect_left\na = [1, 3, 3, 7]\nprint(bisect_left(a, 3))|1;2;3;0|左插入点位于第一个 3 之前，下标为 1。
算法|22|不同的两两组合|n = 5\ncount = 0\nfor i in range(n):\n    for j in range(i + 1, n):\n        count += 1\nprint(count)|10;15;20;25|内层分别走 4、3、2、1、0 次，每对只算一次。
算法|23|第一次重复|seen = set()\nfor n in [2, 5, 2, 5, 7]:\n    if n in seen:\n        break\n    seen.add(n)\nprint(n, len(seen))|2 2;2 3;5 2;7 3|第三个元素 2 已在集合中，退出时只保存了 2 和 5。
算法|31|二分边界之差|from bisect import bisect_left, bisect_right\na = [1, 2, 2, 2, 4]\nprint(bisect_right(a, 2) - bisect_left(a, 2))|3;2;4;1|右插入点是 4，左插入点是 1，两者之差就是 2 的出现次数。
队列|10|依次取号|from collections import deque\nq = deque([4, 7])\nq.append(9)\nprint(q.popleft())|4;7;9;报错|9 排到末尾，从左侧先取最早到的 4。
队列|11|两端取值|from collections import deque\nq = deque('ABC')\nprint(q.pop(), q.popleft())|C A;A C;C B;A B|先从右端取 C，再从左端取 A。
队列|21|固定容量|from collections import deque\nq = deque([1, 2], maxlen=2)\nq.append(3)\nprint(list(q))|[2, 3];[1, 2, 3];[1, 2];报错|队列容量是 2，从右端加入 3 会挤掉最左端的 1。
队列|22|访问下一层|from collections import deque\nq = deque([(1, 0)])\nn, depth = q.popleft()\nfor child in [2, 3]:\n    q.append((child, depth + 1))\nprint(q.popleft())|(2, 1);(3, 1);(2, 0);(1, 0)|两个孩子都在第 1 层，2 先入队先取出。
队列|33|重复节点|from collections import deque\nq, seen = deque([1]), {1}\nfor v in [2, 2, 1, 3]:\n    if v not in seen:\n        seen.add(v)\n        q.append(v)\nprint(list(q))|[1, 2, 3];[1, 2, 2, 3];[2, 3];[1, 2, 2, 1, 3]|入队时就标记，第二次出现的 2 和已访问的 1 都跳过。
测试|10|断言通过|n = 6\nassert n % 2 == 0\nprint(n // 2)|3;True;6;AssertionError|断言成功不会打印，只有最后一行输出 3。
测试|11|临界分数|scores = [59, 60, 61]\nprint(sum(s >= 60 for s in scores))|2;1;3;0|60 和 61 都满足条件，两个真值之和为 2。
测试|22|异常用例|try:\n    [3][1]\nexcept IndexError:\n    print('caught')\nelse:\n    print('ok')|caught;ok;3;无输出|长度为 1 的列表没有下标 1，异常被捕获，else 跳过。
测试|23|最小失败输入|for n in [0, 1, 2]:\n    if (n > 1) != (n >= 1):\n        print(n)\n        break|1;0;2;无输出|两种比较只在 n 恰好等于 1 时不同。
测试|31|空用例集|cases = []\nprint(all(cases), any(cases))|True False;True True;False False;False True|空集合中没有反例，all 为真。也没有真值，any 为假。
生成器|10|首次取值|def nums():\n    yield 8\n    yield 3\nprint(next(nums()))|8;3;11;无输出|第一次 next 执行到第一个 yield 就暂停。
生成器|11|共享迭代器|it = iter([4, 8, 9])\nprint(next(it), next(it))|4 8;4 4;8 9;4 9|第一次取走 4，第二次从当前位置继续取 8。
生成器|23|耗尽后的默认值|g = (x for x in [2, 5])\na = sum(g)\nprint(a, next(g, -1))|7 -1;7 2;7 5;报错|sum 消耗所有元素，next 在耗尽时返回给定的默认值。
生成器|22|延迟计算|a = [2, 4]\ng = (x * 3 for x in a)\na[0] = 5\nprint(list(g))|[15, 12];[6, 12];[5, 4];[12]|创建生成器时没有逐项相乘，遍历时读取到更新后的第一个值 5。
生成器|32|短路后的余项|g = iter([0, 0, 3, 4])\nok = any(g)\nprint(ok, list(g))|True [4];True [];False [3, 4];True [3, 4]|any 读到第一个真值 3 就停止，4 留在迭代器里。
类型标注|10|实际类型|x: int = '12'\nprint(type(x).__name__)|str;int;float;报错|标注不会执行转换，实际赋值仍是字符串。
类型标注|11|容器成员|a: list[int] = [1, 2]\na.append('3')\nprint(len(a))|3;2;6;报错|运行时列表允许追加不同类型，标注供静态检查工具使用。
类型标注|22|返回值约定|def f() -> int:\n    return '4'\nprint(f() * 2)|44;8;4;报错|实际返回字符串，乘 2 会拼接两份文本。
类型标注|23|主动核验|def valid(x: int):\n    return type(x) is int\nprint(valid(True), valid(1))|False True;True True;False False;报错|True 的实际类型是 bool，精确类型比较只接受 int。
类型标注|32|空值和零|def show(n: int \u007c None) -> str:\n    return '-' if n is None else str(n)\nprint(show(0), show(None))|0 -;- -;0 None;报错|只有 None 会显示横线，整数零会转成文本 0。
输入校验|10|小数文本|print('12'.isdigit(), '1.2'.isdigit())|True False;True True;False True;False False|小数点不属于数字字符，第二次判断为假。
输入校验|11|范围两端|print([x for x in [0, 1, 9, 10] if 1 <= x < 10])|[1, 9];[0, 1, 9];[1, 9, 10];[9]|下界含等号，上界不含等号，0 和 10 被排除。
输入校验|22|规范化选项|s = ' b '\nprint(s.strip().upper() in {'A', 'B'})|True;False;B;报错|先去除两侧空格再转大写，得到允许的 B，打印的是判断结果。
输入校验|23|先检查长度|s = '123'\nok = len(s) <= 2 and int(s) > 0\nprint(ok)|False;True;123;报错|长度是 3，第一项为假，后面的转换不会执行。
输入校验|30|空字段过滤|a = ['3', '', ' 5', '-2']\nprint(sum(int(x) for x in a if x.strip().isdigit()))|8;3;6;报错|3 和去空格后的 5 通过检查，负号和空串都不符合 isdigit。
输入输出|10|两段数字文本|a, b = '12', '3'\nprint(a + b, int(a) + int(b))|123 15;15 15;123 123;15 123|字符串用加号连接，转换成整数后才做数值加法。
输入输出|11|字段拆分|line = '  4   8  '\na, b = line.split()\nprint(b + a)|84;12;48;报错|省略分隔符时连续空白合并，拆出的字段仍是文本，按 b、a 拼接。
输入输出|22|分隔符与结尾|print(2, 5, sep='-', end='=')\nprint(7)|2-5=7;2 5=7;2-57;2=5-7|sep 放在两个参数之间，end 替换默认换行，第二次输出紧跟等号。
输入输出|23|读取两次|from io import StringIO\nf = StringIO('12 3\\n45\\n')\na = f.readline().split()\nprint(len(a), int(f.readline()))|2 45;3 45;2 3;报错|第一行拆成两个字段，第二行的数字文本转为 45。
输入输出|32|展开输出|a = [2, 4, 6]\nprint(*a[::-1], sep=':')|6:4:2;2:4:6;[6, 4, 2];642|先反向切片，再用星号将三个元素展开成交给 print 的三个参数。
第三方库|10|解释器版本|import sys\nprint(sys.version_info.major == 3)|True;False;3;报错|本题使用 Python 3，主版本号为 3，比较结果为真。
第三方库|11|模块来源|import sys\nprint('math' in sys.stdlib_module_names)|True;False;math;报错|math 是 Python 标准库模块。这里检查的是名称是否在标准库集合中。
第三方库|22|依赖名称|line = 'pandas==2.2.0'\nprint(line.split('==')[0])|pandas;2.2.0;pandas==2.2.0;报错|这一行按双等号拆开，第一段是包名，第二段是固定版本号。
第三方库|23|版本交集|a = {'1.0', '2.0'}\nb = {'2.0', '3.0'}\nprint(sorted(a & b))|['2.0'];['1.0', '3.0'];[];['1.0', '2.0', '3.0']|两个项目的可用版本集合中只有 2.0 同时出现。
第三方库|33|数字版本比较|v = ['2.9', '2.10', '2.8']\ndef key(s):\n    return tuple(map(int, s.split('.')))\nprint(max(v, key=key))|2.10;2.9;2.8;报错|转换为整数元组后按数值比较，次版本 10 大于 9。这种写法仅适用于纯数字分段版本。
网络|10|地址的路径|from urllib.parse import urlsplit\np = urlsplit('https://example.org/a/b?q=1#top')\nprint(p.path)|/a/b;a/b;/a/b?q=1;top|path 包含开头斜线，查询参数和片段分别存放。
网络|11|查询中的空格|from urllib.parse import parse_qs\np = parse_qs('q=red+tea')\nprint(p['q'][0])|red tea;red+tea;red;['red tea']|查询参数解码会把加号转换为空格，下标 0 取出第一个值。
网络|21|多选参数|from urllib.parse import parse_qs\np = parse_qs('k=x&k=y&z=')\nprint(len(p), len(p['k']))|1 2;2 2;3 1;1 1|默认忽略空值 z，重复的 k 保存为含两项的列表。
网络|22|读取模拟响应|import json\nobj = json.loads('{"items":[2,5],"ok":true}')\nprint(obj['ok'], sum(obj['items']))|True 7;true 7;True 2;报错|JSON 的 true 转为 Python 的 True，数组转列表，求和为 7。
网络|33|响应缺少数据|import json\nobj = json.loads('{"items":null}')\nprint(obj.get('items', [1]) is None)|True;False;[1];报错|字段存在且值为 null，对应 None，get 的默认值只有键缺失时才生效。
项目|10|净支出|cents = [500, -120, 200]\nprint(sum(cents))|580;820;380;700|退款用负数表示，500 减 120 再加 200 得到 580 分。
项目|11|结账函数|def total(rows):\n    return sum(v for k, v in rows)\nprint(total([('餐', 8), ('车', 3)]))|11;2;83;报错|每条记录拆成类别和金额，只累计两笔金额 8 和 3。
项目|22|保存后再读取|import json\nx = {1: 'tea'}\ny = json.loads(json.dumps(x))\nprint(1 in y, '1' in y)|False True;True False;True True;False False|JSON 对象的键是字符串。读回后用字符串 1 才能找到该键。
项目|23|空账单|def average(a):\n    return sum(a) / len(a) if a else 0\nprint(average([]), average([2, 6]))|0 4.0;0 4;报错;None 4.0|空列表直接返回整数零，非空时普通除法得到浮点数 4.0。
项目|30|统一分类名|d = {}\nfor tag, cost in [('车', 8), ('车 ', -2)]:\n    k = tag.strip()\n    d[k] = d.get(k, 0) + cost\nprint(len(d), d['车'])|1 6;2 8;1 10;2 6|两条记录清理空白后属于同一类，8 元减去 2 元退款，余 6 元。
字典|10|交换键值|d = {'a': 5, 'b': 9}\nr = {v: k for k, v in d.items()}\nprint(r[9])|b;a;9;报错|新字典把原来的值作为键，9 对应 b。
字典|11|取出并删除|d = {'x': 3, 'y': 4}\nprint(d.pop('x'), len(d))|3 1;3 2;1 3;4 1|先执行 pop，返回值 3 并删除 x，此时只剩 y。
字典|22|覆盖后的顺序|d = {'x': 2, 'y': 4}\nd.update(x=9, z=3)\nprint(''.join(d))|xyz;yxz;zyx;xxyz|更新已有键不改变顺序，新键 z 追加在末尾。遍历字典默认取键。
字典|23|单词频率|d = {}\nfor w in 'Go go GO py'.lower().split():\n    d[w] = d.get(w, 0) + 1\nprint(d['go'] - d['py'])|2;1;3;0|统一小写后 go 共 3 次，py 共 1 次，差值为 2。
字典|30|共享的默认列表|d = dict.fromkeys('ab', [])\nd['a'].append(7)\nprint(d['b'])|[7];[];7;报错|fromkeys 让两个键引用同一个列表，通过 a 追加后 b 也能看到。
循环|10|倒数步长|print(list(range(8, 1, -3)))|[8, 5, 2];[8, 5];[8, 5, 2, 1];[]|每次减 3，到 2 后下一项为 −1，已越过终点。
循环|11|数字有几位|n, k = 305, 0\nwhile n:\n    n //= 10\n    k += 1\nprint(k)|3;2;4;5|n 从 305 变 30、3、0，每次整除去掉一位，零也占一位。
循环|22|内层退出|n = 0\nfor i in range(3):\n    for j in range(4):\n        if j == 2:\n            break\n        n += 1\nprint(n)|6;2;8;12|break 只退出内层，每轮外层累计两次，三轮共六次。
循环|23|带序号计价|s = 0\nfor i, n in enumerate([3, 5, 1], 1):\n    s += i * n\nprint(s)|16;7;9;13|序号从 1 开始，三次分别贡献 3、10、3。
循环|30|并行遍历|s = 0\nfor a, b in zip([2, 3, 8], [4, 5]):\n    s += a * b\nprint(s)|23;31;15;报错|zip 默认在短序列耗尽时停止，只累加 2 × 4 和 3 × 5。
字符串|10|查找位置|s = 'bananas'\nprint(s.find('na'), s.rfind('na'))|2 4;3 5;2 5;1 4|两个 na 的起始下标分别是 2 和 4。rfind 从右侧找最后一个。
字符串|11|首尾字符集|print('abXba'.strip('ab'))|X;Xba;abX;abXba|strip 的参数表示可移除的字符集合，两侧的 a 和 b 都被移除。
字符串|22|限制切分次数|s = 'one:two:three'\nprint(s.split(':', 1)[1])|two:three;two;three;one|只在第一个冒号处拆分，第二段仍包含另一个冒号。
字符串|23|小数位数|n = 3.5\nprint(f'{n:.2f}')|3.50;3.5;03.5;4|.2f 表示保留两位小数，末尾补一个零。
字符串|30|子串计数|s = 'aaaaa'\nprint(s.count('aa'), s.find('aa', 1))|2 1;4 1;2 2;3 1|count 不计算重叠匹配，而 find 指定从下标 1 开始时立即命中。
列表|10|弹出指定位置|a = [8, 3, 6]\nx = a.pop(1)\nprint(x, a[-1])|3 6;8 6;6 3;3 3|pop(1) 移除下标 1 的值 3，剩余列表末项是 6。
列表|11|局部替换|a = [1, 2, 3, 4]\na[1:3] = [9]\nprint(a)|[1, 9, 4];[1, 9, 3, 4];[1, 9];报错|连续切片原本包含 2 和 3，两项替换为一项后长度减一。
列表|22|扩展文本|a = ['go']\na.extend('py')\nprint(a)|['go', 'p', 'y'];['go', 'py'];['g', 'o', 'p', 'y'];报错|extend 逐项读取字符串中的字符，原有的 go 仍是一个元素。
列表|23|复制后遍历|a = [1, 2, 3]\nfor x in a[:]:\n    a.append(x * 2)\nprint(sum(a))|18;12;6;无限循环|遍历的是初始列表的副本，只追加 2、4、6 三项，加上原来的 6 得到 18。
列表|31|重复行的引用|a = [[0] * 2] * 3\na[1][0] = 5\nprint(sum(row[0] for row in a))|15;5;10;0|外层重复的是同一个内层列表的引用，修改后三行的首项都是 5。
推导式|10|过滤空名字|a = [' Ada ', ' ', 'Bo']\nprint([x.strip() for x in a if x.strip()])|['Ada', 'Bo'];['Ada', '', 'Bo'];[' Ada ', 'Bo'];['Bo']|先用去空白后的结果判断，空串被跳过，再收集清理好的名字。
推导式|11|按长度变换|words = ['go', 'python', 'py']\nprint([len(w) for w in words])|[2, 6, 2];[2, 6];[6, 2, 2];10|每个词产生一个长度，保留原顺序和重复项。
推导式|20|字典键冲突|d = {x % 2: x for x in [2, 3, 4]}\nprint(d[0], d[1])|4 3;2 3;2 4;4 4|2 和 4 都写入键 0，后写的 4 覆盖 2，键 1 仍对应 3。
推导式|22|拼出坐标|a = [x + y for x in 'AB' for y in '12']\nprint(a[2])|B1;A2;B2;A1|先固定 A 得到 A1、A2，再取 B 得到 B1、B2。下标 2 表示第三项。
推导式|31|保留唯一余数|a = {x % 3 for x in range(8)}\nprint(len(a), sum(a))|3 3;8 7;3 6;2 3|花括号生成集合，重复的余数被合并，只剩 0、1、2。
语法|10|同一层的代码|n = 2\nif n:\n    n += 3\n    n *= 2\nprint(n)|10;7;5;4|条件为真，两条同层缩进语句先加三再翻倍。
语法|11|注释掉的赋值|n = 8\n# n = n + 10\nn -= 2\nprint(n)|6;16;8;18|以井号开头的一行不执行，8 直接减 2。
语法|12|连续赋值|a = b = 6\nb += 1\nprint(a, b)|6 7;7 7;6 6;7 6|整数不可变，b 加一后重新绑定，a 仍是 6。
语法|23|相邻文本|s = ('Py' 'thon')\nprint(s, len(s))|Python 6;Py thon 7;Py 2;报错|相邻的字符串字面量会拼接，中间没有额外空格。
语法|32|交换三人位置|a, b, c = '红蓝绿'\na, b, c = c, a, b\nprint(a + c)|绿蓝;红绿;蓝红;绿红|右侧先保存绿、红、蓝，再按位置赋值，a 和 c 分别是绿和蓝。
类型|10|整除的结果类型|print(type(7 // 2).__name__)|int;float;str;bool|两个整数做整除得到整数 3，类型名是 int。
类型|11|字符串比较|print('9' > '10', 9 > 10)|True False;False False;True True;False True|文本从第一位比较，字符 9 大于 1。整数按数值比较。
类型|12|零和空串|print(bool(0.0), bool('False'))|False True;False False;True True;True False|数值零为假，文本 False 非空所以为真。
类型|23|指定进制|print(int('101', 2), int('10', 16))|5 16;101 10;5 10;4 16|二进制 101 表示 4 加 1，十六进制 10 表示 16。
类型|30|真假参与计算|print(True + True * 3, False + 9)|4 9;True 9;6 9;4 10|布尔值做算术时 True 相当于 1，False 相当于 0，乘法优先。
运算符|10|余数判断|print(21 % 4 == 1)|True;False;1;5|21 除 4 余 1，比较结果为真。
运算符|11|成员判断|s = 'banana'\nprint('ana' in s, 'aa' in s)|True False;False True;True True;False False|ana 是连续子串，两个 a 没有紧挨出现。
运算符|22|选择默认名称|print(0 or '' or 'guest')|guest;0;True;空行|前两项都是假值，or 继续求值并返回最后的文本。
运算符|23|连乘与幂|print(2 * 3 ** 2 + 1)|19;37;20;64|先算 3 的平方，再乘 2，最后加 1。
运算符|33|幂运算的顺序|print(2 ** 3 ** 2)|512;64;36;256|连续求幂从右结合，先算 3 的平方，再算 2 的 9 次方。
条件判断|10|周末通行证|weekend = True\nvip = False\nprint(weekend or vip)|True;False;0;无输出|or 第一项已经为真，整体成立。
条件判断|11|分数分档|n = 89\nif n >= 90:\n    grade = '优'\nelif n >= 75:\n    grade = '良'\nelse:\n    grade = '合格'\nprint(grade)|良;优;合格;无输出|89 未达到 90，第二个条件成立，选择良。
条件判断|12|上下界|x = 0\nprint(-1 < x < 1, 0 < x <= 2)|True False;False True;True True;False False|零在第一个区间内部，第二个区间的左端点被排除。
条件判断|23|非空容器|items = [False]\nprint('有' if items else '无')|有;无;False;True|条件判断的是列表本身，列表有一个元素，所以为真。
条件判断|31|内层的 else|x, y = 4, 0\nif x:\n    if y:\n        x += 2\n    else:\n        x -= 1\nprint(x)|3;4;6;0|外层条件为真，内层为假，else 和内层 if 对齐，所以执行减一。
元组|10|倒序解包|a, b = (2, 7)[::-1]\nprint(a * 10 + b)|72;27;9;报错|倒序得到 7 和 2，分别作为十位与个位。
元组|11|分组括号|a = (4)\nb = (4,)\nprint(a + b[0])|8;44;(4, 4);报错|a 是整数，b 是单元素元组，取首项后两个整数相加。
元组|12|作为字典键|d = {(2, 3): 7}\nprint(d.get((3, 2), 0))|0;7;5;报错|元组的顺序参与相等比较，交换两个元素就成了不同的键。
元组|23|内层同步|a = [1]\nt = (a, a)\na.append(3)\nprint(len(t), len(t[1]))|2 2;2 1;3 2;报错|两个位置指向同一列表，列表长度变成 2，元组仍有两项。
元组|30|嵌套拆包|(_, (a, b)), c = (('x', (2, 4)), 5)\nprint(b * c - a)|18;6;13;报错|按嵌套位置分配得到 a 为 2、b 为 4、c 为 5，所以是 20 减 2。
集合|10|去掉重复编号|print(sorted(set([5, 2, 5, 1])))|[1, 2, 5];[5, 2, 1];[1, 2, 5, 5];[5, 2]|集合去重，再升序输出为列表。
集合|11|子集判断|print({2, 4} <= {1, 2, 3, 4})|True;False;2;报错|左侧每个元素都能在右侧找到，子集条件为真。
集合|12|合并访客|a = {1, 3}\nb = {3, 4}\nprint(sum(a.union(b)))|8;11;3;7|并集是 1、3、4，重复的 3 只加一次。
集合|23|丢弃不存在的值|s = {9, 7}\ns.discard(5)\nprint(min(s))|7;5;9;报错|discard 找不到元素也不会报错，最小值仍是 7。
集合|30|等价的数值|s = {1, True, 1.0, 0, False}\nprint(len(s))|2;3;4;5|1、True、1.0 相等且哈希一致，0 和 False 同理，集合只有两项。
函数|10|函数作为值|def inc(n):\n    return n + 1\nf = inc\nprint(f(9))|10;9;1;报错|f 和 inc 引用同一个函数对象，传入 9 后得到 10。
函数|11|关键字次序|def diff(a, b):\n    return a - b\nprint(diff(b=2, a=7))|5;-5;9;报错|按参数名绑定，a 是 7，b 是 2。
函数|12|没有返回语句|def add(x):\n    x += 1\nprint(add(5))|None;5;6;无输出|局部计算结束后没有 return，普通函数默认返回 None。
函数|23|原地追加|def mark(a):\n    a.append(9)\nx = [1]\nmark(x)\nprint(x)|[1, 9];[1];[9];None|参数 a 与 x 指向同一个列表，原地操作在函数外也能看到。
函数|31|解包关键字|def total(a, b=2, **kw):\n    return a + b + len(kw)\nprint(total(4, c=8, d=1))|8;15;6;报错|a 是 4，b 使用默认值 2，其余两个关键字进入 kw，长度为 2。
作用域|10|循环结束后|for x in [2, 8, 3]:\n    pass\nprint(x)|3;2;8;报错|普通 for 不创建独立局部作用域，循环变量保留最后一次取值。
作用域|11|读取后再改名|n = 5\ndef f(x):\n    return n + x\nprint(f(1))|6;5;1;报错|函数内没有给 n 赋值，会使用外层的 5。
作用域|20|推导式中的同名变量|x = 10\na = [x * 2 for x in [1, 2]]\nprint(x, sum(a))|10 6;2 6;10 4;报错|推导式循环变量不会覆盖外层 x，列表两项为 2 和 4。
作用域|22|保存外层参数|def scale(k):\n    return lambda x: k * x\nf = scale(3)\nprint(f(5))|15;8;3;报错|返回的函数保留了本次调用的 k，随后用 3 乘 5。
作用域|33|定义时的默认值|n = 3\ndef f(x=n):\n    return x + n\nn = 8\nprint(f())|11;6;16;报错|默认 x 在定义时取得 3，函数体执行时全局 n 已变成 8。
递归|10|到一停止|def f(n):\n    if n <= 1:\n        return 2\n    return n + f(n - 1)\nprint(f(2))|4;3;2;5|外层是 2 加 f(1)，基本情况返回 2。
递归|11|数位缩小|def digits(n):\n    if n < 10:\n        return 1\n    return 1 + digits(n // 10)\nprint(digits(1000))|4;3;1;0|参数依次为 1000、100、10、1，四层各贡献 1。
递归|22|倒转单词|def rev(s):\n    if not s:\n        return ''\n    return rev(s[1:]) + s[0]\nprint(rev('cat'))|tac;cat;atc;tc|将首字符放在剩余文本反转结果的后面，t、a、c 依次拼回。
递归|23|累加到零|def f(n):\n    return 0 if n == 0 else n + f(n - 1)\nprint(f(5) == sum(range(5)))|False;True;15;10|递归包含 5 得到 15，range(5) 不含 5 得到 10。
递归|31|逐层折半|def levels(n):\n    return 0 if n <= 1 else 1 + levels(n // 2)\nprint(levels(17))|4;5;8;3|17 经四次整除依次变成 8、4、2、1，终点不再加一。
异常处理|10|缺失键|d = {}\ntry:\n    print(d['a'])\nexcept KeyError:\n    print('缺少')|缺少;None;0;无输出|直接访问空字典中的键会触发 KeyError。
异常处理|11|整数除法|try:\n    n = 7 // 2\nexcept ZeroDivisionError:\n    n = 0\nprint(n)|3;3.5;0;4|除数非零，整除得到 3，不进入异常分支。
异常处理|22|清理标记|a = []\ntry:\n    a.append(1)\nfinally:\n    a.append(2)\nprint(a)|[1, 2];[1];[2];报错|即使没有异常，finally 仍会执行。
异常处理|23|自定义异常|try:\n    if -2 < 0:\n        raise ValueError('负数')\nexcept ValueError as e:\n    print(str(e))|负数;ValueError;False;报错|异常被本层捕获，str 只取出给定消息。
异常处理|32|返回前收尾|def f():\n    a = [1]\n    try:\n        return a\n    finally:\n        a.append(2)\nprint(f())|[1, 2];[1];None;报错|返回值指向列表，finally 在真正返回前修改了同一对象。
文件|10|上下文之内|from io import StringIO\nwith StringIO('X') as f:\n    print(f.closed)|False;True;X;报错|打印时还在 with 块内，流保持打开。
文件|11|剩余内容|from io import StringIO\nf = StringIO('abc')\nf.read(1)\nprint(f.read())|bc;abc;a;空行|第一次已读走 a，第二次从当前位置读到末尾。
文件|22|统计物理行|from io import StringIO\nf = StringIO('a\\n\\nb')\nprint(len(f.readlines()))|3;2;4;1|空行也是一行，末行没有换行符仍计入。
文件|23|解码字节|data = b'Py3'\nprint(data.decode().lower())|py3;Py3;b'py3';报错|decode 把字节转成文本，lower 再把 P 转成小写。
文件|31|读写位置|from io import StringIO\nf = StringIO()\nf.write('abcd')\nf.seek(2)\nprint(f.read(), f.tell())|cd 4;ab 2;cd 2;abcd 4|从位置 2 取得 cd，读取完位置移动到了 4。
模块|10|平方根别名|from math import sqrt as sq\nprint(int(sq(81)))|9;9.0;81;报错|先求平方根得到 9.0，再用 int 转为整数。
模块|11|导入的函数来自哪里|from math import floor\nprint(floor.__module__)|math;floor;__main__;None|导入函数不会改变它所属的模块。
模块|20|求最大公约数|import math\nprint(math.gcd(18, 24))|6;3;12;72|18 和 24 的最大公共因子是 6。
模块|22|拆目录|from pathlib import PurePosixPath as P\np = P('src/pkg/main.py')\nprint(p.parts[1])|pkg;src;main.py;main|目录拆为三个部分，下标 1 对应 pkg。
模块|30|别名重新绑定|import math as m\nfrom math import ceil\nm = 3\nprint(ceil(2.2) + m)|6;5.2;3;报错|重新赋值 m 不会改变已经导入的 ceil，向上取整后加 3。
类|10|两个实例|class P:\n    pass\na, b = P(), P()\na.n, b.n = 2, 8\nprint(b.n - a.n)|6;0;10;报错|两个实例分别保存自己的 n，差是 8 减 2。
类|11|默认属性|class Box:\n    def __init__(self, n=3):\n        self.n = n\nprint(Box().n, Box(8).n)|3 8;8 8;3 3;报错|第一个实例使用默认参数，第二个用传入的 8。
类|22|同一实例的别名|class C:\n    def step(self):\n        self.x += 1\na = C()\na.x = 2\nb = a\nb.step()\nprint(a.x)|3;2;1;报错|a 和 b 指向同一实例，方法更新的 x 两边都能看到。
类|23|类默认值|class Book:\n    fee = 2\na, b = Book(), Book()\na.fee = 8\nprint(b.fee)|2;8;0;报错|a 有独立实例属性，b 仍读取类属性 2。
类|32|继承方法|class A:\n    def value(self):\n        return 2\nclass B(A):\n    def value(self):\n        return super().value() + 5\nprint(B().value())|7;5;2;报错|子类先调用父类的方法得到 2，再加 5。
排序|10|数字降序|print(sorted([8, 2, 5], reverse=True)[1])|5;8;2;报错|降序排列是 8、5、2，第二项为 5。
排序|11|绝对值排序|a = [-7, 2, -1]\nprint(sorted(a, key=abs))|[-1, 2, -7];[-7, -1, 2];[1, 2, 7];[2, -1, -7]|比较键是绝对值，最终放入列表的仍是原数。
排序|22|相同长度|a = ['bb', 'a', 'cc']\nprint(''.join(sorted(a, key=len)))|abbcc;accbb;bbacc;bbcca|a 最短，长度相同的 bb 和 cc 保持先后次序。
排序|23|先长后短|words = ['go', 'a', 'py']\na = sorted(words, key=lambda x: (-len(x), x))\nprint(a[0], a[-1])|go a;py a;a py;a go|先按长度降序，同长再按字母升序，得到 go、py、a。
排序|31|数字文本|a = ['9', '10', '2']\nprint(sorted(a)[0], sorted(a, key=int)[0])|10 2;2 2;9 10;10 10|字符串按字符比较时 1 开头最小，转为整数后数值 2 最小。
算法|10|最大值位置|a = [3, 8, 8, 1]\nprint(a.index(max(a)))|1;2;8;3|最大值是 8，index 返回第一次命中的下标 1。
算法|11|插到末尾|from bisect import bisect_left\nprint(bisect_left([2, 4, 6], 8))|3;2;4;报错|8 大于所有元素，插入点是列表长度 3。
算法|22|固定次数内层|n = 0\nfor x in range(4):\n    for y in range(3):\n        n += 1\nprint(n)|12;7;16;9|每轮外层执行三次内层，4 轮共 12 次。
算法|23|前缀求和|p = [0]\nfor x in [3, 5, 8]:\n    p.append(p[-1] + x)\nprint(p[3] - p[1])|13;16;8;5|累计值依次是 0、3、8、16，差值去掉了第一项 3。
算法|30|连续记录|a = [1, 1, 2, 2, 1]\nn = 1\nfor x, y in zip(a, a[1:]):\n    n += x != y\nprint(n)|3;2;4;5|相邻元素改变两次，加上最初的一段共三段。
队列|10|队头离开|from collections import deque\nq = deque('abc')\nq.popleft()\nprint(''.join(q))|bc;ab;ac;abc|popleft 删除左端的 a，剩下 b、c。
队列|11|紧急插队|from collections import deque\nq = deque([3, 4])\nq.appendleft(9)\nprint(q[0])|9;3;4;报错|appendleft 插入最左端，新队首是 9。
队列|21|转动队列|from collections import deque\nq = deque([1, 2, 3])\nq.rotate(1)\nprint(list(q))|[3, 1, 2];[2, 3, 1];[1, 2, 3];报错|正数向右旋转，原队尾 3 移到队首。
队列|22|一层有几个节点|from collections import deque\nq = deque([1, 2])\nfor _ in range(len(q)):\n    q.append(q.popleft() + 3)\nprint(list(q))|[4, 5];[1, 2, 4, 5];[5, 4];无限循环|进入循环前固定执行两次，1 和 2 分别被替换成 4 和 5。
队列|31|批量左插|from collections import deque\nq = deque([1])\nq.extendleft([2, 3, 4])\nprint(list(q))|[4, 3, 2, 1];[2, 3, 4, 1];[1, 2, 3, 4];[1, 4, 3, 2]|依次从左边插入 2、3、4，最后插入的 4 在最前面。
测试|10|通过时的输出|assert len('py') == 2\nprint('OK')|OK;True;2;报错|断言成立后继续打印，断言本身没有输出。
测试|11|最小合法长度|cases = ['', 'a', 'ab']\nprint([len(s) >= 1 for s in cases])|[False, True, True];[True, True, True];[False, False, True];[0, 1, 2]|空串不合法，一个和两个字符都达到最小长度。
测试|22|预期的异常类型|try:\n    int('x')\nexcept Exception as e:\n    print(type(e).__name__)|ValueError;TypeError;KeyError;Exception|字符串类型可以传给 int，但文本内容无法转成整数。
测试|23|逐个比对|actual = [2, 0, 6]\nexpected = [2, 4, 6]\nprint(actual == expected)|False;True;0;报错|序列逐项比较，第二项不同使整体不相等。
测试|32|检测失败的断言|try:\n    assert 2 + 2 == 5\nexcept AssertionError:\n    print('failed')\nelse:\n    print('ok')|failed;ok;False;无输出|普通 Python 模式下条件为假，断言引发异常并被捕获。
生成器|10|暂停的位置|def gen():\n    yield 2\n    yield 7\ng = gen()\nnext(g)\nprint(next(g))|7;2;9;报错|第一次取走 2，第二次恢复后交出 7。
生成器|11|列表的新迭代器|a = [4, 8]\nprint(next(iter(a)), next(iter(a)))|4 4;4 8;8 8;报错|两次 iter 都创建新迭代器，各自从头读取。
生成器|22|只计算第一项|g = (10 // n for n in [2, 0])\nprint(next(g))|5;0;报错;10|仅请求第一项，尚未执行除数为零的那一步。
生成器|23|两次求和|g = (n for n in [3, 4])\nprint(sum(g), sum(g))|7 0;7 7;0 7;报错|第一次求和耗尽生成器，第二次空序列求和为零。
生成器|30|委托迭代|def g():\n    yield from [1, 3]\n    yield 5\nprint(sum(g()))|9;5;4;报错|yield from 逐个交出 1、3，最后又交出 5，三个数相加。
类型标注|10|标注与赋值|a: float = 3\nprint(type(a).__name__)|int;float;str;报错|赋值使用整数字面量，类型标注不会强制转换。
类型标注|11|字典的键|d: dict[str, int] = {'a': 3}\nprint(d.get('b', 0))|0;3;None;报错|标注不改变 get 的行为，缺失键时返回给定的 0。
类型标注|22|可能的空值|def find(a: list[int]) -> int \u007c None:\n    if a:\n        return a[0]\nprint(find([]))|None;0;[];报错|空列表令条件为假，函数执行到末尾返回 None。
类型标注|23|运行时检查|def ok(x: int):\n    return isinstance(x, int)\nprint(ok('7'), ok(7))|False True;True True;False False;报错|显式调用 isinstance 才检查实参，数字文本仍然属于 str。
类型标注|31|容器的元素|a: list[int \u007c None] = [1, None, 3]\nprint(sum(x for x in a if x is not None))|4;3;None;报错|取出非空元素 1 和 3 再求和，容器可以包含 None。
输入校验|10|清除输入空白|s = ' 08 '\nprint(s.strip().isdecimal())|True;False;8;08|两端空白被移除，剩下两个十进制数字字符。
输入校验|11|最小购买量|n = int('01')\nprint(1 <= n <= 9)|True;False;1;报错|转换后的数值为 1，包含下限时可以通过。
输入校验|22|选项和子串|s = 'AB'\nprint(s in 'AB', s in {'A', 'B'})|True False;True True;False True;False False|左侧检查子串，右侧只接受两个完整元素中的一个。
输入校验|23|最大长度|s = 'abcdef'\nprint(s[:4], len(s) <= 4)|abcd False;abcd True;abc False;abcdef False|切片得到新串，原文本仍然有六个字符。
输入校验|30|全角数字|s = '３'\nprint(s.isdecimal(), s.isascii())|True False;True True;False True;False False|全角 ３ 属于十进制数字字符，但不在 ASCII 范围。
输入输出|10|文本相乘|line = '7'\nprint(line * 2, int(line) * 2)|77 14;14 14;77 77;14 77|字符串重复两次得到 77，整数乘二是 14。
输入输出|11|读取逗号字段|line = 'a,,c'\nprint(len(line.split(',')))|3;2;1;4|相邻的两个逗号会留下空字段，总共三段。
输入输出|12|指定分隔符|print('red', 'blue', sep='/')|red/blue;red blue;redblue;red/blue/|分隔符只出现在两个参数之间。
输入输出|23|跳过标题行|from io import StringIO\nf = StringIO('count\\n7\\n')\nnext(f)\nprint(int(next(f)) + 1)|8;7;count;报错|第一次 next 跳过标题，第二行转为数字后加 1。
输入输出|32|连续打印|for i in range(3):\n    print(i, end='-')\nprint('end')|0-1-2-end;0-1-2end;1-2-3-end;012end|每轮末尾都追加横线，最后的 end 紧接第三条横线。
第三方库|10|虚拟环境目录|from pathlib import PurePosixPath\np = PurePosixPath('demo/.venv/bin/python')\nprint(p.parent.parent.name)|.venv;bin;python;demo|解释器所在目录为 bin，再向上一层得到虚拟环境名。
第三方库|11|安装命令拆分|cmd = 'python -m pip install pillow'\nprint(cmd.split()[2])|pip;install;-m;pillow|拆开后下标从 0 开始，第三段为 pip。这里只处理文本。
第三方库|22|忽略注释|rows = ['pillow', '# tools', '', 'pandas']\nprint(sum(1 for s in rows if s and not s.startswith('#')))|2;3;4;1|排除空行和井号开头的注释，剩下两个依赖名。
第三方库|23|不同的版本要求|a = {'lib': '1.2'}\nb = {'lib': '2.0'}\nprint(a['lib'] == b['lib'])|False;True;1.2;报错|字典的键相同，取出的版本字符串不同。
第三方库|32|拆分固定版本|rows = ['a==1', 'b==2', 'a==3']\nd = dict(x.split('==') for x in rows)\nprint(len(d), d['a'])|2 3;3 1;2 1;3 3|按双等号拆分再构造字典，第二个 a 覆盖了第一个 a。这是字典行为，不代表 pip 会接受冲突版本。
网络|10|域名与端口|from urllib.parse import urlsplit\np = urlsplit('https://example.org:8080/book')\nprint(p.hostname, p.port)|example.org 8080;example.org:8080 443;book 8080;https 8080|hostname 仅含主机名，端口单独保存在 port。
网络|11|转义字符|from urllib.parse import unquote\nprint(unquote('a%2Fb'))|a/b;a%2Fb;a b;ab|百分号编码 2F 表示斜线。
网络|21|编码查询参数|from urllib.parse import urlencode\nprint(urlencode({'q': 'red tea'}))|q=red+tea;q=red tea;q=red%20tea;red+tea|urlencode 默认把空格编码成加号并保留键名。
网络|22|模拟数据类型|import json\nx = json.loads('[1, 2, 3]')\nprint(type(x).__name__, len(x))|list 3;tuple 3;str 9;dict 3|JSON 数组会解码成列表，包含三个元素。
网络|33|缺失参数|from urllib.parse import parse_qs\nd = parse_qs('q=&page=2', keep_blank_values=True)\nprint('q' in d, len(d['q']))|True 1;False 0;True 0;报错|开启保留空值后 q 对应一个列表，里面有一个空字符串。
项目|10|退款方向|rows = [8, -3, 5]\nprint(sum(x for x in rows if x > 0))|13;10;16;8|只算正向支出，退款 −3 没有计入。
项目|11|合并两笔单价|def subtotal(price, n):\n    return price * n\nprint(subtotal(3, 2) + subtotal(4, 1))|10;9;7;12|第一笔小计 6，第二笔小计 4，合计 10。
项目|22|读回坐标|import json\np = (3, 8)\na = json.loads(json.dumps(p))\nprint(type(a).__name__)|list;tuple;dict;str|元组写成 JSON 数组，再读回时会得到列表。
项目|23|结清的订单|d = {'tea': 8}\nd['tea'] -= 8\nprint(len(d), sum(d.values()))|1 0;0 0;1 8;报错|金额归零不会自动删除键，所以仍有一类记录。
项目|30|合并同类商品|d = {}\nfor k, n in [('A', 3), ('B', 1), ('A', 2)]:\n    d[k] = d.get(k, 0) + n\nprint(max(d, key=d.get))|A;B;5;3|A 合计 5 件，B 只有 1 件，max 使用数量比较但返回键。"""


def output_questions():
    for i, row in enumerate(ROWS.splitlines()):
        topic, indices, title, code, options, reason = row.split("|")
        level, index = map(int, indices)
        name = GRAPH[topic][index]
        key = f"output_{i:03}"
        sample = re.sub(r"\\(\\|n)", lambda m: "\n" if m[1] == "n" else "\\", code).replace(r"\u007c", "|")
        choices = options.split(";")
        solution = choices[0]
        random.Random(key).shuffle(choices)
        yield dict(id=key, title=f"{topic} · {title}", skill=topic, skills=[topic], subskill=name,
                   category=BY_SKILL[topic]["category"], kind="单选题", level=level,
                   prompt="以下代码输出什么？", sample=sample, choices=choices, solution=solution,
                   explanation=reason, hints=[
                       "最后一行 print 要显示哪些值？",
                       f"这段代码涉及「{name}」，哪一步最容易改变你的判断？",
                       "从第一行开始记下每个变量的值，哪些操作改变了原来的数据？",
                       "把最后一次更新后的值代入 print，顺序、类型和格式都与所选项一致吗？",
                   ])
