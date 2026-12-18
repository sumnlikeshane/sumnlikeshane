"""Temporary GitHub-width preview. Optional preview tools are not CI dependencies."""
import argparse
import json
import subprocess
from fetch_github_data import ROOT

CSS = """
* { box-sizing:border-box; }
:root { color-scheme:light; --bg:#fff; --fg:#1f2328; --muted:#59636e; --border:#d0d7de; --link:#0969da; --soft:#f6f8fa; }
@media(prefers-color-scheme:dark) { :root { color-scheme:dark; --bg:#0d1117; --fg:#e6edf3; --muted:#8b949e; --border:#30363d; --link:#58a6ff; --soft:#161b22; } }
body { margin:0; background:var(--bg); color:var(--fg); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif; font-size:16px; line-height:1.5; }
.preview-bar { max-width:908px; margin:24px auto 12px; color:var(--muted); font-size:12px; display:flex; justify-content:space-between; padding:0 1px; }
article { max-width:908px; padding:32px; margin:0 auto 40px; border:1px solid var(--border); border-radius:6px; overflow-wrap:break-word; }
article>:first-child { margin-top:0; } article>:last-child { margin-bottom:0; }
p,details,ul,ol { margin-top:0; margin-bottom:16px; }
img { max-width:100%; height:auto; vertical-align:middle; background-color:var(--bg); }
picture,themed-picture { display:block; }
a { color:var(--link); text-decoration:none; } a:hover { text-decoration:underline; }
strong { font-weight:600; } summary { cursor:pointer; } details { font-size:14px; }
details[open] summary { margin-bottom:16px; } details p { margin-top:16px; }
ul { padding-left:2em; } li+li { margin-top:.25em; }
hr { height:.25em; padding:0; margin:24px 0; background:var(--border); border:0; }
h1,h2,h3 { line-height:1.25; margin-top:24px; margin-bottom:16px; }
h2 { padding-bottom:.3em; border-bottom:1px solid var(--border); font-size:1.5em; }
h3 { font-size:1.25em; }
sub { font-size:85%; }
blockquote { margin:0 0 16px; padding:0 1em; color:var(--muted); border-left:.25em solid var(--border); }
blockquote p { margin:0; }
table { display:block; width:max-content; max-width:100%; overflow:auto; border-spacing:0; border-collapse:collapse; margin-bottom:16px; }
th,td { padding:6px 13px; border:1px solid var(--border); }
th { font-weight:600; } tr:nth-child(2n) { background:var(--soft); }
code { background:var(--soft); padding:.2em .4em; border-radius:6px; font-size:85%; }
@media(max-width:1100px) and (min-width:601px) { article,.preview-bar { max-width:708px; } }
@media(max-width:600px) { article { margin:0; padding:16px; border:0; border-radius:0; } .preview-bar { margin:12px 16px 0; font-size:10px; } }
"""


def make_preview(official=False):
    output = ROOT / ".preview"
    output.mkdir(exist_ok=True)
    if official:
        html = subprocess.check_output(["gh", "api", "markdown", "-F", "text=@README.md", "-f", "mode=gfm", "-f", "context=sumnlikeshane/sumnlikeshane"], cwd=ROOT, text=True)
        (output / "github-rendered.html").write_text(html)
    else:
        import markdown
        html = markdown.markdown((ROOT / "README.md").read_text(), extensions=["md_in_html", "sane_lists", "tables"])
    page = f'<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><base href="../"><title>Shane Joseph · Profile preview</title><style>{CSS}</style></head><body><div class="preview-bar"><span>sumnlikeshane / README.md</span><span>LOCAL DESIGN PREVIEW · UNPUBLISHED</span></div><article class="markdown-body">{html}</article></body></html>'
    (output / "index.html").write_text(page)
    print("Preview: http://127.0.0.1:8765/.preview/index.html")


def inspect(url, executable=None):
    from playwright.sync_api import sync_playwright
    output = ROOT / ".preview"
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable, headless=True)
        for device, width, height in [("desktop", 1440, 1080), ("laptop", 1024, 900), ("mobile", 390, 844)]:
            for theme in ["dark", "light"]:
                page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=theme, device_scale_factor=1)
                page.goto(url, wait_until="networkidle")
                page.evaluate("async()=>{await Promise.all([...document.images].map(async i=>{try{await i.decode()}catch{if(i.currentSrc){i.src=i.currentSrc;await i.decode().catch(()=>{})}}}));await document.fonts.ready}")
                report = page.evaluate("""()=>({overflow:document.documentElement.scrollWidth>innerWidth,
                  images:[...document.images].map(i=>({alt:i.alt,loaded:i.complete&&i.naturalWidth>0,source:i.currentSrc})),
                  contentWidth:document.querySelector('article').clientWidth-parseFloat(getComputedStyle(document.querySelector('article')).paddingLeft)*2})""")
                page.screenshot(path=str(output/f"{device}-{theme}.png"), full_page=True)
                page.screenshot(path=str(output/f"{device}-{theme}-top.png"))
                report["svg_clipping"] = []
                for image in report["images"]:
                    if not image["source"].endswith(".svg"):
                        continue
                    asset = browser.new_page()
                    asset.goto(image["source"])
                    clips = asset.evaluate("""()=>{const s=document.querySelector('svg'),v=s.viewBox.baseVal;return [...s.querySelectorAll('text')].map(t=>({text:t.textContent,b:t.getBBox()})).filter(({b})=>b.x<-.5||b.y<-.5||b.x+b.width>v.width+.5||b.y+b.height>v.height+.5).map(t=>t.text)}""")
                    if clips:
                        report["svg_clipping"].append({"asset": image["source"], "text": clips})
                    asset.close()
                results.append({"device": device, "theme": theme, **report})
                print(device, theme, "content width", report["contentWidth"], "overflow", report["overflow"], "broken images", sum(not i["loaded"] for i in report["images"]), "clipped SVGs", len(report["svg_clipping"]))
                page.close()
        browser.close()
    (output/"inspection.json").write_text(json.dumps(results, indent=2))
    if any(r["overflow"] or r["svg_clipping"] or any(not i["loaded"] for i in r["images"]) for r in results):
        raise SystemExit("Preview inspection found layout failures; see .preview/inspection.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--official", action="store_true")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8765/.preview/index.html")
    parser.add_argument("--executable")
    args = parser.parse_args()
    make_preview(args.official)
    if args.inspect:
        inspect(args.url, args.executable)
