"""Deterministic teaching steps. No learner code runs here."""
import re

EXAMPLES = {
    "冒泡排序": ("每轮把最大的未排序元素移到右边。", "O(n²)", "O(1)", """for end in range(len(a) - 1, 0, -1):
    for j in range(end):
        if a[j] > a[j + 1]:
            a[j], a[j + 1] = a[j + 1], a[j]
print(a)"""),
    "选择排序": ("找出剩余部分的最小值，放到左边。", "O(n²)", "O(1)", """for i in range(len(a) - 1):
    best = i
    for j in range(i + 1, len(a)):
        if a[j] < a[best]:
            best = j
    if i != best:
        a[i], a[best] = a[best], a[i]
print(a)"""),
    "插入排序": ("将新元素向左移动，插入有序区间。", "O(n²)", "O(1)", """for i in range(1, len(a)):
    j = i
    while j > 0 and a[j] < a[j - 1]:
        a[j - 1], a[j] = a[j], a[j - 1]
        j -= 1
print(a)"""),
    "顺序查找": ("从左向右检查，找到第一个匹配的位置。", "O(n)", "O(1)", """found = -1
for i in range(len(a)):
    if a[i] == target:
        found = i
        break
print(found)"""),
    "二分查找": ("在升序列表里比较中间值，每次排除一半左右的候选项。", "O(log n)", "O(1)", """lo, hi = 0, len(a) - 1
found = -1
while lo <= hi:
    mid = (lo + hi) // 2
    if a[mid] == target:
        found = mid
        break
    if a[mid] < target:
        lo = mid + 1
    else:
        hi = mid - 1
print(found)"""),
    "双指针反转": ("交换左右两端的元素，直到两个指针相遇或交错。", "O(n)", "O(1)", """left, right = 0, len(a) - 1
while left < right:
    a[left], a[right] = a[right], a[left]
    left += 1
    right -= 1
print(a)"""),
    "前缀和": ("从左向右累加，每个位置记录从开头到这里的总和。", "O(n)", "O(1)", """for i in range(1, len(a)):
    a[i] += a[i - 1]
print(a)"""),
}
SEARCH = ("顺序查找", "二分查找")
PREDICTIONS = {
    "冒泡排序": ("第一轮结束，哪个数一定到达最右端？", "最大值。相邻两数比较后，较大的那个会继续向右参与下一次比较。"),
    "选择排序": ("找到更小的数时，为什么只更新 best？", "先记住最小值的位置，扫描完剩余区间后再交换，一轮最多交换一次。"),
    "插入排序": ("如果列表本来就有序，需要交换几次？", "零次。每个新元素都不小于左邻，因此不会进入交换语句。"),
    "顺序查找": ("如果目标值重复出现，返回哪个下标？", "第一个匹配的下标。记录下标后 break 会立即结束循环。"),
    "二分查找": ("目标比中间值大时，为什么可以跳过左半边？", "列表已按升序排列，左半边的数都不大于中间值。遇到重复值时，本例不保证找到最左边的一个。"),
    "双指针反转": ("元素个数为奇数时，中间的数会移动吗？", "不会。两个指针在中间相遇后，left < right 不再成立。"),
    "前缀和": ("为什么最后一个位置恰好是原列表的总和？", "每次都加上左边已经累计的和，最后一个位置就包含了所有原始元素。"),
}
DEFAULT = [7, 3, 9, 5, 2, 8, 4, 6]


def parse_values(text):
    raw = text.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1].strip()
    fields = re.split(r"\s*[,，、]\s*|\s+", raw)
    if not raw or len(fields) > 16:
        raise ValueError("请输入 1 至 16 个整数。")
    if any(not re.fullmatch(r"[+-]?[0-9]{1,3}", x) for x in fields):
        raise ValueError("请用逗号或空格分开整数，范围为 −999 至 999。")
    return [int(x) for x in fields]


def demo(name, values, target=5):
    """Each frame shows the result of the highlighted operation."""
    if not 1 <= len(values) <= 16 or any(type(x) is not int or abs(x) > 999 for x in values):
        raise ValueError("请输入 1 至 16 个整数，范围为 −999 至 999。")
    if name == "二分查找" and list(values) != sorted(values):
        raise ValueError("二分查找需要升序数据。请先排列数据，查找结果按排序后的下标计算。")
    if name in SEARCH and (type(target) is not int or abs(target) > 999):
        raise ValueError("请输入 −999 至 999 之间的整数目标值。")
    a, frames = list(values), []
    goal, cost, space, code = EXAMPLES[name]
    offset = 2 if name in SEARCH else 1
    source = f"a = {a}\n" + (f"target = {target}\n" if name in SEARCH else "") + code
    n, comparisons, swaps = len(a), 0, 0
    done = set()
    changed = set()
    found = -1

    def step(line, text, active=(), **local):
        stats = {}
        if name.endswith("排序") or name == "双指针反转":
            if name.endswith("排序"):
                stats["比较"] = comparisons
            stats["交换"] = swaps
        elif name in SEARCH:
            stats.update({"目标": target, "检查位置": comparisons})
        else:
            stats["累加"] = len(done - {0})
        frames.append(dict(line=line + offset, text=text, values=a.copy(), active=list(active),
                           done=sorted(done), changed=sorted(changed), stats=stats, local=local))
        changed.clear()

    def swap(i, j):
        nonlocal swaps
        a[i], a[j] = a[j], a[i]
        swaps += 1
        changed.update([i, j])

    step(0, goal)
    if name == "冒泡排序":
        for end in range(n - 1, 0, -1):
            for j in range(end):
                comparisons += 1
                move = a[j] > a[j + 1]
                step(3, f"比较 {a[j]} 和 {a[j+1]}。" + ("左边较大，需要交换。" if move else "顺序正确，保留位置。"),
                     [j, j+1], end=end, j=j)
                if move:
                    swap(j, j+1)
                    step(4, f"交换后，{a[j+1]} 向右移动一格。", [j, j+1], end=end, j=j)
            done.add(end)
            step(1, f"本轮结束，{a[end]} 已固定在下标 {end}。", end=end)
    elif name == "选择排序":
        for i in range(n-1):
            best = i
            step(2, f"先假设 {a[i]} 是剩余元素中的最小值。", [i], i=i, best=best)
            for j in range(i+1, n):
                comparisons += 1
                step(4, f"用 {a[j]} 与候选最小值 {a[best]} 比较。", [j, best], i=i, j=j, best=best)
                if a[j] < a[best]:
                    best = j
                    step(5, f"更新最小值为 {a[best]}。", [best], i=i, j=j, best=best)
            if best != i:
                swap(i, best)
            done.add(i)
            step(7 if best != i else 6, f"下标 {i} 确定为 {a[i]}。", i=i, best=best)
    elif name == "插入排序":
        done.add(0)
        for i in range(1, n):
            j = i
            step(2, f"将 {a[i]} 插入左侧有序区间。", [i], i=i, j=j)
            while j > 0:
                comparisons += 1
                step(3, f"比较 {a[j]} 和左邻 {a[j-1]}。", [j-1, j], i=i, j=j)
                if a[j] >= a[j-1]:
                    break
                swap(j-1, j)
                step(4, f"{a[j-1]} 更小，向左移动一格。", [j-1, j], i=i, j=j)
                j -= 1
            done.add(i)
            step(3, f"前 {i+1} 个数已有序，后续仍可能移动。", i=i, j=j)
    elif name == "顺序查找":
        for i, value in enumerate(a):
            comparisons += 1
            step(3, f"下标 {i} 的值是 {value}，目标是 {target}。", [i], i=i)
            if value == target:
                found = i
                step(4, f"匹配成功，记录下标 {i}。", [i], found=i)
                break
            done.add(i)
    elif name == "二分查找":
        lo, hi = 0, n-1
        while lo <= hi:
            mid = (lo + hi) // 2
            comparisons += 1
            step(4, f"在下标 {lo} 到 {hi} 之间取中点 {mid}，值是 {a[mid]}。",
                 [mid], lo=lo, mid=mid, hi=hi)
            if a[mid] == target:
                found = mid
                step(6, f"中间值等于 {target}，找到一个匹配位置。", [mid], found=mid)
                break
            if a[mid] < target:
                lo = mid + 1
                done.update(range(lo))
                step(9, f"{a[mid]} 小于 {target}，排除中点及其左侧。", lo=lo, hi=hi)
            else:
                hi = mid - 1
                done.update(range(hi+1, n))
                step(11, f"{a[mid]} 大于 {target}，排除中点及其右侧。", lo=lo, hi=hi)
    elif name == "双指针反转":
        left, right = 0, n-1
        while left < right:
            step(2, f"左右指针指向 {a[left]} 和 {a[right]}。", [left, right], left=left, right=right)
            swap(left, right)
            done.update([left, right])
            step(3, "交换两端，下一步向中间靠拢。", left=left, right=right)
            left += 1
            right -= 1
    elif name == "前缀和":
        done.add(0)
        for i in range(1, n):
            value = a[i]
            step(1, f"把上一个前缀和 {a[i-1]} 加到 {value} 上。", [i-1, i], i=i)
            a[i] += a[i-1]
            done.add(i)
            changed.add(i)
            step(2, f"{a[i-1]} + ({value}) = {a[i]}，这是前 {i+1} 个数的和。", i=i)
    last = len(code.splitlines())
    if name in SEARCH:
        match = [] if found < 0 else [found]
        message = f"没有找到 {target}，返回 −1。" if found < 0 else f"找到 {target}，下标是 {found}。"
        step(last, message, match, found=found)
        result = found
    else:
        done.update(range(n))
        result = a
        step(last, f"完成，输出 {result}。")
    return dict(title=name, source=source, frames=frames, result=result, prediction=PREDICTIONS[name],
                note=f"最坏时间 {cost}　辅助空间 {space}",
                legend="已排除" if name in SEARCH else "有序区间" if name == "插入排序" else "已完成")