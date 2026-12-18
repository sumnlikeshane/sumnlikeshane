# Profile setup and maintenance

Review the local visual preview before publishing. Design, source provenance, metric limitations and manual GitHub settings are in [PROFILE_DESIGN.md](docs/PROFILE_DESIGN.md).

## Automatic refreshes

Once the approved version is on main, **Refresh profile** runs daily at **04:17 UTC / 09:47 IST**. It fetches real GitHub data and commits changed assets as github-actions[bot]. You do not need to make daily commits or supply a personal token. Manual refresh: **Actions → Refresh profile → Run workflow → main → Run workflow**.

The built-in token needs the workflow’s job-level contents:write permission. Repository policy/branch protection must permit the bot push. A failed fetch or generation preserves the previous valid dashboard and timestamp. Hosted execution must be checked after approved publication.

```sh
gh auth status
python3 scripts/refresh.py
python3 -m unittest discover -s tests -v
python3 scripts/validate_profile.py
```

## Editing and previewing

- Personal copy: scripts/compose_readme.py and scripts/generate_assets.py.
- Projects, summaries and tracked upstream repositories: data/profile.json.
- Analytics layout: scripts/generate_dashboard.py and scripts/svg.py.
- Generated data: data/github.json. Do not hand-edit counts or merge states.

After copy/layout edits, run `python3 scripts/refresh.py --from-snapshot data/github.json`. The scheduler maintains numbers/statuses, while new project and tool selections remain editorial changes.

```sh
python3 scripts/preview.py --official
python3 -m http.server 8765 --bind 127.0.0.1
```

Open http://127.0.0.1:8765/.preview/index.html. Check desktop, narrow laptop and mobile widths in dark/light mode. Temporary preview files are ignored.

## First publication, after approval

1. Shane reviews and approves the final visual previews.
2. Publish the reviewed files to the profile repository’s default branch.
3. Dispatch **Refresh profile** and verify its bot commit and hosted appearance.
4. Enable the native four-axis graph using **Contribution settings → Activity overview** above the calendar on your GitHub profile. This graph is separate from the README; no custom copy is embedded.
5. Keep the three existing project pins. Native settings and other repositories have not been changed.

If schedules are disabled after inactivity, use **Actions → Refresh profile → Enable workflow**. PR metrics cover tracked libraries; other project PRs retain separate scope labels.
