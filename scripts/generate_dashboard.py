"""Public activity summary and contribution calendar from the verified snapshot."""
import calendar
import datetime as dt
from svg import SVG

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def calendar_grid(s, days, x, y, width, mobile=False):
    first = dt.date.fromisoformat(days[0]["date"])
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    positions = [(d, (dt.date.fromisoformat(d["date"]) - sunday).days // 7,
                  (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7) for d in days]
    n = max(c for _, c, _ in positions) + 1
    cuts = [(0, n)] if not mobile else [(0, (n + 1) // 2), ((n + 1) // 2, n)]
    for block, (left, right) in enumerate(cuts):
        top = y + block * 146
        stride = (width - 36) / (right - left)
        size = min(stride - 3, 12 if mobile else 11)
        # Actual month transitions, with collision protection at partial edges.
        last_month, last_col = None, -99
        for d, col, row in positions:
            if not left <= col < right:
                continue
            date = dt.date.fromisoformat(d["date"])
            month = (date.year, date.month)
            if month != last_month and col - last_col >= (3 if mobile else 3):
                if col < right - 1:
                    s.text(x + 36 + (col-left)*stride, top, calendar.month_abbr[date.month], 12, "muted")
                    last_col = col
                last_month = month
            xx, yy = x + 36 + (col-left)*stride, top + 14 + row*14
            s.parts.append(f'<g><title>{d["date"]}: {d["count"]} contributions</title>')
            s.rect(round(xx, 2), yy, round(size, 2), 11, s.p["heat"][LEVELS.index(d["level"])], 2)
            s.parts.append("</g>")
        for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
            s.text(x, top + 23 + row*14, label, 11, "muted")
    return y + len(cuts) * 146 - 20


def dashboard(data, theme, mobile=False):
    m, period = data["metrics"], data["period"]
    w, h = (420, 836) if mobile else (840, 524)
    s = SVG(w, h, theme, "Building in public — GitHub activity",
            f'{period["from"]} to {period["to"]}. {m["contributions"]} calendar contributions. '
            f'{m["commits"]} public commit contributions; {m["prs_opened"]} upstream PRs opened; '
            f'{m["prs_merged"]} upstream PRs merged; {m["issues"]} public issues authored; '
            f'{m["reviews"]} public PR review contributions; {m["repositories"]} public repositories with contributions.')
    s.rect(1, 1, w-2, h-2, "bg", 14, "border")
    s.text(24, 31, "01 / BUILDING IN PUBLIC", 11, "green", 600, spacing="1.4")
    s.text(24, 78, f'{m["contributions"]:,}', 40, weight=600)
    s.text(116, 60, "calendar contributions", 16, weight=500)
    s.text(116, 82, "Public GitHub activity", 13, "muted")
    if mobile:
        s.text(24, 111, f'{period["from"]} — {period["to"]} · UTC', 12, "muted")
        s.line(24, 132, 396, 132)
        s.text(24, 159, "A YEAR OF ACTIVITY", 11, "muted", 600, spacing="1")
        end = calendar_grid(s, data["calendar"], 24, 184, 372, True)
        legend_y = end + 2
        metric_y = 516
        cols, cardw, cardh = 2, 180, 84
    else:
        s.text(816, 55, "LAST 365 DAYS", 11, "muted", 500, "end", "1")
        s.text(816, 78, f'{period["from"]} — {period["to"]}', 13, "muted", anchor="end")
        metric_y = 104
        cols, cardw, cardh = 3, 256, 84
        s.text(24, 321, "A YEAR OF ACTIVITY", 11, "muted", 600, spacing="1")
        s.text(816, 321, "52 weeks + partial endpoints", 12, "muted", anchor="end")
        end = calendar_grid(s, data["calendar"], 24, 350, 792)
        legend_y = end + 2
    for i, (key, label, scope) in enumerate([
        ("commits", "Commits", "Public"),
        ("prs_opened", "PRs opened", "Upstream"),
        ("prs_merged", "PRs merged", "Upstream"),
        ("issues", "Issues", "Public"),
        ("reviews", "PR reviews", "Public"),
        ("repositories", "Repositories", "Active")]):
        x = 24 + (i % cols) * (cardw + 12)
        y = metric_y + (i // cols) * (cardh + 12)
        s.rect(x, y, cardw, cardh, "card", 9)
        s.text(x+18, y+24, label, 12.5, weight=500)
        s.text(x+cardw-18, y+24, scope.upper(), 9, "muted", 500, "end", ".7")
        s.text(x+18, y+66, f'{m[key]:,}', 34, "green" if key == "prs_merged" else "fg", 600)
    legend_x = w - 150
    s.text(legend_x - 9, legend_y + 9, "Less", 11, "muted", anchor="end")
    for i, color in enumerate(s.p["heat"]):
        s.rect(legend_x + i*14, legend_y, 10, 10, color, 2)
    s.text(legend_x+76, legend_y+9, "More", 11, "muted")
    s.text(24, h-18, "Updated " + data["updated_at"].replace("T", " ").replace("Z", " UTC"), 11, "muted")
    return s
