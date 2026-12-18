"""Fetch → stage → validate → promote. No output is changed on a build failure."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from fetch_github_data import ROOT, fetch
from generate_assets import generate
from generate_dashboard import dashboard
from compose_readme import readme
from validate_profile import validate_data, validate_files


def build(config, data, stage):
    validate_data(data)
    generate(config, data, stage)
    for theme in ["dark", "light"]:
        for mobile in [False, True]:
            suffix = theme + ("-mobile" if mobile else "") + ".svg"
            dashboard(data, theme, mobile).save(stage / "assets/analytics" / ("activity-"+suffix))
    (stage / "README.md").write_text(readme(config, data))
    (stage / "data").mkdir(exist_ok=True)
    (stage / "data/github.json").write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")
    validate_files(stage, ROOT)


def promote(stage, root):
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    originals = {p.relative_to(stage): (root/p.relative_to(stage)).read_bytes()
                 if (root/p.relative_to(stage)).exists() else None for p in files}
    written = []
    try:
        for path in files:
            rel = path.relative_to(stage)
            target = root / rel
            if originals[rel] == path.read_bytes():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(path, target)
            written.append(rel)
    except OSError:
        for rel in reversed(written):
            if originals[rel] is None:
                (root/rel).unlink(missing_ok=True)
            else:
                (root/rel).write_bytes(originals[rel])
        raise
    return written


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-snapshot", type=Path, help="Rebuild visuals from a previously verified snapshot; no API calls")
    parser.add_argument("--check", action="store_true", help="Build and validate without replacing files")
    args = parser.parse_args()
    config = json.loads((ROOT / "data/profile.json").read_text())
    data = json.loads(args.from_snapshot.read_text()) if args.from_snapshot else fetch(config)
    with tempfile.TemporaryDirectory(prefix=".profile-stage-", dir=ROOT) as temp:
        stage = Path(temp)
        build(config, data, stage)
        if args.check:
            print("Staged profile passed validation; working files unchanged.")
        else:
            changed = promote(stage, ROOT)
            print(f"Updated {len(changed)} files; verified snapshot {data['updated_at']}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Never emit API payloads or credentials on failure.
        raise SystemExit(f"Refresh failed ({type(error).__name__}): {error}. Previous valid profile preserved.")
