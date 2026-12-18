"""Small, dependency-free SVG vocabulary shared by every profile component."""
from html import escape
from pathlib import Path
import textwrap

THEMES = {
    "dark": {"bg": "#0D1117", "card": "#161B22", "secondary": "#21262D", "border": "#30363D",
             "fg": "#E6EDF3", "muted": "#8B949E", "green": "#3FB950", "blue": "#58A6FF",
             "amber": "#D29922", "purple": "#BC8CFF", "heat": ["#21262D", "#0E4429", "#006D32", "#26A641", "#3FB950"]},
    "light": {"bg": "#FFFFFF", "card": "#F6F8FA", "secondary": "#EAEEF2", "border": "#D0D7DE",
              "fg": "#1F2328", "muted": "#59636E", "green": "#1A7F37", "blue": "#0969DA",
              "amber": "#9A6700", "purple": "#8250DF", "heat": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"]}
}


class SVG:
    def __init__(self, width, height, theme, title, description=""):
        self.w, self.h, self.p = width, height, THEMES[theme]
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
                      f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description or title)}</desc>',
                      '<g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif">']

    def color(self, key):
        return self.p.get(key, key)

    def rect(self, x, y, w, h, fill="card", radius=12, stroke=None):
        border = f' stroke="{self.color(stroke)}"' if stroke else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{self.color(fill)}"{border}/>')

    def text(self, x, y, value, size=16, color="fg", weight=400, anchor="start", spacing=None):
        extra = f' letter-spacing="{spacing}"' if spacing else ""
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{self.color(color)}" font-weight="{weight}" text-anchor="{anchor}"{extra}>{escape(str(value))}</text>')

    def lines(self, x, y, value, chars=70, size=16, color="muted", leading=24, weight=400):
        lines = textwrap.wrap(value, width=chars)
        for i, line in enumerate(lines):
            self.text(x, y + i * leading, line, size, color, weight)
        return y + len(lines) * leading

    def line(self, x1, y1, x2, y2, color="border", width=1):
        self.parts.append(f'<path d="M{x1} {y1}H{x2}" fill="none" stroke="{self.color(color)}" stroke-width="{width}"/>' if y1 == y2 else f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{self.color(color)}" stroke-width="{width}"/>')

    def path(self, d, stroke="border", fill="none", width=1, opacity=1):
        self.parts.append(f'<path d="{d}" stroke="{self.color(stroke)}" fill="{self.color(fill)}" stroke-width="{width}" stroke-linejoin="round" opacity="{opacity}"/>')

    def dot(self, x, y, radius=3, color="green"):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{self.color(color)}"/>')

    def finish(self):
        return "\n".join(self.parts + ["</g></svg>"]) + "\n"

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.finish())
