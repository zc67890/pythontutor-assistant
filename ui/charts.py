"""Slim Vega-Lite charts for the dashboard and learning report."""
import streamlit as st


def daily_summary(history):
    days = {}
    for attempt in history:
        day = attempt["day"]
        if day:
            row = days.setdefault(day, [0, 0])
            row[0] += 1
            row[1] += int(attempt["passed"] or 0)
    return [{"日期": day, "提交次数": n, "正确率": passed / n}
            for day, (n, passed) in sorted(days.items())]


def _plot(data, mark, encoding, alt):
    spec = {
        "mark": mark, "encoding": encoding,
        "background": "transparent",
        "config": {
            "view": {"stroke": None},
            "axis": {"labelFontSize": 13, "titleFontSize": 13, "labelColor": "#65636d",
                     "titleColor": "#211f26", "domainColor": "#dbd8e0", "tickColor": "#dbd8e0",
                     "gridColor": "#eae7ec"},
        },
    }
    st.vega_lite_chart(data, spec=spec, width="stretch", theme=None, alt=alt)


def trend_chart(daily, field):
    # Keep local calendar dates intact even when viewed from another timezone.
    # Automatic sub-day ticks repeat the same calendar label on short histories.
    count = min(7, len(daily))
    indices = [round(i * (len(daily) - 1) / max(1, count - 1)) for i in range(count)]
    ticks = [daily[i]["日期"] + "T00:00:00Z" for i in indices]
    date = {"field": "日期", "type": "temporal", "scale": {"type": "utc"}, "title": None,
            "axis": {"format": "%Y-%m-%d", "values": ticks, "labelOverlap": "greedy", "labelSeparation": 8}}
    value = {"field": field, "type": "quantitative"}
    if field == "正确率":
        value.update(axis={"format": "%"}, scale={"domain": [0, 1]})
    else:
        value.update(axis={"tickMinStep": 1}, title="次数")
    tips = [{"field": "日期", "type": "nominal"}, {"field": field, "type": "quantitative"}]
    if field == "正确率":
        tips[-1]["format"] = ".0%"
    _plot(daily, {"type": "line", "point": True, "color": "#6e56cf"},
          {"x": date, "y": value, "tooltip": tips}, "每日" + field)


def bar_chart(rows, label, metric, *, horizontal=False, gradient=False):
    category = {"field": label, "type": "nominal"}
    score = {"field": metric, "type": "quantitative"}
    tips = [category.copy(), score.copy()]
    if metric == "掌握度":
        score["scale"] = {"domain": [0, 100]}
        tips.append({"field": "提交次数", "type": "quantitative"})
    else:
        score["axis"] = {"tickMinStep": 1}
    if horizontal:
        category.update(sort="-x", title=None)
    encoding = {"x": score if horizontal else category, "y": category if horizontal else score,
                "tooltip": tips}
    if gradient:
        encoding["color"] = {"field": metric, "type": "quantitative", "legend": None,
                             "scale": {"range": ["#d4cafe", "#6e56cf"]}}
    _plot(rows, {"type": "bar", "color": "#6e56cf", "cornerRadiusEnd": 4}, encoding, label + "与" + metric)


def mastery_chart(mastery, *, dashboard=False):
    rows = [{"知识点": item["topic"], "掌握度": item["score"], "提交次数": item["attempts"]}
            for item in mastery]
    bar_chart(rows, "知识点", "掌握度", horizontal=dashboard, gradient=dashboard)
