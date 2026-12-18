"""Render GitHub-visible contribution data to static, theme-aware SVGs."""
import calendar
import datetime as dt
import json
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      startedAt endedAt
      totalCommitContributions totalPullRequestContributions
      totalIssueContributions totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionLevel contributionCount }
        }
      }
    }
  }
}
"""
THEMES = {
    "dark": ("#0D1117", "#161B22", "#30363D", "#E6EDF3", "#A5ABB4",
             ["#21262D", "#0E4429", "#006D32", "#26A641", "#39D353"]),
    "light": ("#FFFFFF", "#F6F8FA", "#D0D7DE", "#24292F", "#57606A",
              ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"]),
}
LEVELS = {name: i for i, name in enumerate(
    ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"))}


def fetch():
    raw = subprocess.check_output([
        "gh", "api", "graphql", "-f", f"query={QUERY}",
        "-f", "login=sumnlikeshane"
    ], text=True)
    data = json.loads(raw)
    if data.get("errors"):
        raise RuntimeError("GitHub returned GraphQL errors")
    return data["data"]["user"]["contributionsCollection"]


def render(data, theme):
    bg, panel, border, fg, muted, colors = THEMES[theme]
    def txt(x, y, value, size=16, color=fg, weight=400, anchor="start"):
        return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')
    def rect(x, y, w, h, fill, radius=5):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>'

    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="312" viewBox="0 0 960 312" role="img" aria-labelledby="title description">',
         '<title id="title">Contribution activity</title>',
         f'<g font-family="Arial, Helvetica, sans-serif"><rect x="1" y="1" width="958" height="310" rx="12" fill="{bg}" stroke="{border}"/>']
    if data is None:
        s.extend(['<desc id="description">Awaiting the first workflow run.</desc>',
                  txt(28, 47, "Contribution activity", 24, fg, 700),
                  txt(28, 83, "Run the Update contribution card workflow to populate real data.", 17, muted)])
    else:
        c = data["contributionCalendar"]
        weeks = c["weeks"]
        if not 1 <= len(weeks) <= 54:
            raise ValueError("Unexpected calendar week count")
        total = c["totalContributions"]
        s.extend([f'<desc id="description">GitHub returned {total} calendar contributions.</desc>',
                  txt(28, 43, f"{total:,}", 31, fg, 700),
                  txt(28, 67, "Contributions in the last year", 15, muted),
                  txt(932, 39, "GitHub-visible activity", 15, muted, anchor="end"),
                  txt(932, 62, f'{data["startedAt"][:10]} to {data["endedAt"][:10]}', 13, muted, anchor="end")])
        x0, y0, stride = 58, 106, 16
        last_month = None
        last_label = -4
        for i, week in enumerate(weeks):
            days = week["contributionDays"]
            if not days:
                continue
            first = dt.date.fromisoformat(days[0]["date"])
            month = (first.year, first.month)
            if month != last_month and i - last_label >= 3:
                s.append(txt(x0+i*stride, 95, calendar.month_abbr[first.month], 12, muted))
                last_label = i
                last_month = month
            for day in days:
                date = dt.date.fromisoformat(day["date"])
                y = y0 + ((date.weekday()+1) % 7)*stride
                x = x0 + i*stride
                s.append(rect(x, y, 13, 13, colors[LEVELS[day["contributionLevel"]]], 3))
        for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            s.append(txt(23, y0+row*stride+11, label, 11, muted))
        s.append(txt(28, 232, "Counts depend on GitHub visibility and contribution rules.", 12, muted))
        for i, color in enumerate(colors):
            s.append(rect(809+i*16, 221, 13, 13, color, 3))
        s.append(txt(800, 232, "Less", 11, muted, anchor="end"))
        s.append(txt(894, 232, "More", 11, muted))
        metrics = [
            ("Commits", data["totalCommitContributions"]),
            ("Pull requests", data["totalPullRequestContributions"]),
            ("Issues opened", data["totalIssueContributions"]),
            ("PR reviews", data["totalPullRequestReviewContributions"]),
        ]
        for i, (label, count) in enumerate(metrics):
            x = 25+i*230
            s.extend([rect(x, 247, 220, 50, panel, 7),
                      txt(x+13, 269, f"{count:,}", 21, fg, 700),
                      txt(x+13, 287, label, 13, muted)])
    s.append("</g></svg>")
    return "\n".join(s)+"\n"


def main():
    data = fetch()
    images = {theme: render(data, theme) for theme in THEMES}
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    for theme, svg in images.items():
        (assets / f"activity-{theme}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
