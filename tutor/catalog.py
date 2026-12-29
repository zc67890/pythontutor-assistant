"""Exercise definitions and knowledge-point course links."""

COURSES = {
    "语法": ("Python 语法入门", "https://docs.python.org/zh-cn/3/tutorial/introduction.html"),
    "条件判断": ("if 条件判断", "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#if-statements"),
    "循环": ("for 循环", "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#for-statements"),
    "列表": ("列表与列表推导式", "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#more-on-lists"),
    "字典": ("字典", "https://docs.python.org/zh-cn/3/tutorial/datastructures.html#dictionaries"),
    "函数": ("定义函数", "https://docs.python.org/zh-cn/3/tutorial/controlflow.html#defining-functions"),
    "异常处理": ("异常", "https://docs.python.org/zh-cn/3/tutorial/errors.html#errors-and-exceptions"),
    "边界条件": ("数据结构与边界处理", "https://docs.python.org/zh-cn/3/tutorial/datastructures.html"),
    "类型": ("标准类型", "https://docs.python.org/zh-cn/3/library/stdtypes.html"),
    "测试": ("断言与测试", "https://docs.python.org/zh-cn/3/tutorial/errors.html#raising-exceptions"),
    "算法": ("算法与复杂度", "https://docs.python.org/zh-cn/3/tutorial/datastructures.html"),
    "排序": ("排序与列表", "https://docs.python.org/zh-cn/3/howto/sorting.html"),
    "队列": ("collections 队列", "https://docs.python.org/zh-cn/3/library/collections.html#collections.deque"),
    "文件": ("文件读写", "https://docs.python.org/zh-cn/3/tutorial/inputoutput.html#reading-and-writing-files"),
    "网络": ("urllib 网络访问", "https://docs.python.org/zh-cn/3/library/urllib.html"),
    "字符串": ("字符串处理", "https://docs.python.org/zh-cn/3/tutorial/introduction.html#strings"),
    "类": ("类与对象", "https://docs.python.org/zh-cn/3/tutorial/classes.html"),
    "项目": ("Python 模块与项目", "https://docs.python.org/zh-cn/3/tutorial/modules.html"),
}

EXERCISES = [
    {
        "id": "sum_even",
        "title": "计算偶数和",
        "skill": "列表",
        "prompt": "实现 sum_even(numbers)，返回列表中所有偶数的总和。空列表应返回 0。",
        "tests": "assert sum_even([1, 2, 3, 4, 6]) == 12\nassert sum_even([]) == 0\nassert sum_even([-2, -1, 0, 3]) == -2",
        "hint": ["检查偶数判断", "遍历列表并判断余数", "用 total 累加满足 n % 2 == 0 的元素", "参考思路：return sum(n for n in numbers if n % 2 == 0)"],
    },
    {
        "id": "count_words",
        "title": "统计单词数量",
        "skill": "字典",
        "prompt": "实现 count_words(text)，按空格拆分文本并返回单词频次字典。空文本返回空字典。",
        "tests": "assert count_words('a b a') == {'a': 2, 'b': 1}\nassert count_words('') == {}\nassert count_words('python') == {'python': 1}",
        "hint": ["检查空文本情况", "用 split() 得到单词列表", "用字典记录每个单词出现次数", "参考思路：遍历 text.split()，用 dict.get(word, 0) + 1 更新"],
    },
    {
        "id": "safe_divide",
        "title": "安全除法",
        "skill": "异常处理",
        "prompt": "实现 safe_divide(a, b)。b 为 0 时返回 None，否则返回 a / b。",
        "tests": "assert safe_divide(10, 2) == 5\nassert safe_divide(10, 0) is None\nassert safe_divide(-9, 3) == -3",
        "hint": ["先看除数的特殊值", "在除法前判断 b 是否为 0", "为零时返回 None，否则执行 a / b", "实现两分支：if b == 0: return None；return a / b"],
    },
]


def course_for(skill: str) -> tuple[str, str]:
    return COURSES.get(skill, ("Python 官方教程", "https://docs.python.org/zh-cn/3/tutorial/"))
