"""Check publication invariants before replacing a single existing asset."""
import datetime as dt
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def validate_data(data):
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported snapshot schema")
    dt.datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00"))
    start, end = (dt.date.fromisoformat(data["period"][k]) for k in ["from", "to"])
    if (end-start).days != 364:
        raise ValueError("Expected a rolling 365-day inclusive window")
    days = data["calendar"]
    expected = [(start + dt.timedelta(days=i)).isoformat() for i in range(365)]
    if [d["date"] for d in days] != expected:
        raise ValueError("Missing, duplicated or out-of-order calendar days")
    levels = {"NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"}
    for d in days:
        if type(d["count"]) is not int or d["count"] < 0 or d["level"] not in levels:
            raise ValueError("Invalid calendar cell")
        if (d["count"] == 0) != (d["level"] == "NONE"):
            raise ValueError("Calendar intensity/count disagreement")
    for value in data["metrics"].values():
        if type(value) is not int or value < 0:
            raise ValueError("Missing or invalid metric")
    if sum(d["count"] for d in days) != data["metrics"]["contributions"]:
        raise ValueError("Calendar total mismatch")
    m = data["metrics"]
    if m["all_public_prs_opened"] != m["prs_opened"] + m["personal_prs_opened"] + m["collaborative_prs_opened"]:
        raise ValueError("PR scopes do not reconcile")
    for item in data["upstream"]:
        if not item["url"].startswith("https://github.com/" + item["repo"] + "/"):
            raise ValueError("Unexpected upstream URL")
        if item["status"] == "Merged PR" and not item["merged_at"]:
            raise ValueError("Unverified merge")


def validate_files(stage, root):
    for path in stage.rglob("*.svg"):
        svg = ET.fromstring(path.read_text())
        if svg.tag != "{http://www.w3.org/2000/svg}svg" or svg.find("{http://www.w3.org/2000/svg}title") is None or svg.find("{http://www.w3.org/2000/svg}desc") is None:
            raise ValueError(f"Missing accessible SVG structure: {path.name}")
        for node in svg.iter():
            if node.tag.rsplit("}", 1)[-1] in {"script", "foreignObject", "image", "iframe"}:
                raise ValueError("Unsupported or remote SVG content")
            if any(k.lower().startswith("on") for k in node.attrib):
                raise ValueError("Event handlers are not allowed")
    readme = (stage / "README.md").read_text()
    for target in re.findall(r'(?:src|srcset)="([^"]+)"', readme):
        if not (stage / target).is_file() and not (root / target).is_file():
            raise ValueError("Broken local image: " + target)
    if any(tag in readme.lower() for tag in ["<script", "<iframe", "<style", "style="]):
        raise ValueError("Unsupported README markup")


if __name__ == "__main__":
    import json
    root = Path(__file__).resolve().parents[1]
    validate_data(json.loads((root / "data/github.json").read_text()))
    validate_files(root, root)
    print("Validated snapshot, SVG structure and README image references.")
