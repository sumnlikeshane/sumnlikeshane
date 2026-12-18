# Shane Joseph · profile system

The profile leads with Shane’s mountain photograph, name and short introduction, followed by three matching numbered panels: **01 / Building in public**, **02 / Selected projects**, and **03 / Tools I work with**. The subtitle below the name, activity-details disclosure, open-source section and footer links have been removed. Project screenshots remain outside the README.

## Visual references

The December 2026 revision followed a review of real profile READMEs:

- [Anthony Fu](https://github.com/antfu/antfu): restrained navigation and spacing.
- [Tierney Cyren](https://github.com/bnb/bnb): direct personal writing and linked work.
- [DenverCoder1](https://github.com/DenverCoder1/DenverCoder1): technology logos and clear separation of projects, contributions and tools.

The panels share the same background, rounded border, padding and green numbered heading. Activity metrics use a spacious three-column, two-row grid on desktop and two columns on mobile. Each tile has a short label, compact scope tag and large value, with consistent padding and alignment. Selected projects form one container with compact rows; each entire row links only to its repository. Adjacent SVG slices keep these links outside the image documents, where GitHub supports them. The last row includes the bottom border, keeping the card continuous.

The tools panel contains one tightly packed grid of 39 labeled badges, without category subheadings. Each badge uses a bright brand-colored background, a contrasting label and an original Devicon logo on a small dark tile. Badge text chooses a light or dark foreground based on background luminance. Nested SVG IDs are namespaced so gradients and accessibility labels remain isolated.

Hero and panel artwork have dark/light and desktop/mobile variants. Desktop uses an 840-unit grid; mobile uses 420 units with wrapped project descriptions and a reflowed badge grid. The mobile calendar preserves all 365 days in two contiguous blocks. Visible images have descriptive alternative text; generated SVGs include titles and descriptions. There are no external image-service dependencies at viewing or refresh time.

The header is assets/hero/mountains.jpg, converted from Shane’s supplied final photo crop. Original project captures remain in assets/projects and their provenance remains in data/profile.json; they do not appear in the README. Adding a project now requires only a configuration entry, with no screenshot requirement.

## Data and metric definitions

`data/github.json` is the existing sanitized snapshot from GitHub GraphQL and REST APIs. Numbers, dates and contribution statuses are generated from it. Copy/layout edits use `--from-snapshot` and do not change its verification timestamp. Never hand-edit generated counts or merge states.

The window covers **365 inclusive UTC dates**, ending at the successful fetch time on the final date. It is a rolling year, usually 53 Sunday-aligned calendar columns. Missing, duplicated or unordered dates fail validation.

- **Calendar contributions:** actual GraphQL contributionCalendar days, summed over the window. GitHub’s calendar can include repository creation and publicly enabled anonymized private activity.
- **Commit contributions:** summed public commitContributionsByRepository entries, using GitHub’s eligibility rules. Completeness is checked against totalRepositoriesWithContributedCommits; the API’s 100-repository cap cannot silently truncate the published total.
- **Upstream PRs:** complete paginated opened-PR records restricted to tracked libraries in the configuration: UnoCSS, Keras, PyTorch, Fairlearn and DeepInverse.
- **Upstream merged:** separate public search scoped to author, tracked libraries and merge date. A PR can have been opened before the window. Only a non-null merged_at yields a merged status.
- **Other PRs:** owned-repository and other collaborative-project PRs are classified separately from tracked libraries. The snapshot has 11 owned, 4 collaborative and 4 upstream PRs opened, reconciling to 19 public PRs.
- **Issues/reviews:** public entries from fully paginated contribution connections. Issue reports and open or unmerged PRs keep their respective statuses.
- **Repositories:** the deduplicated union of public repositories with commit, PR, issue or review contributions.

Private repository nodes are filtered before serialization. Raw API payloads and credentials are not persisted. The calendar total must reconcile with the anonymous native profile total for the same dates. A mismatch or API error aborts the refresh and preserves the previous valid profile. The existing snapshot has 157 calendar contributions, 117 public commit contributions, 4 upstream PRs opened, 1 upstream PR merged, 4 public issues, 0 review contributions and 23 repositories with activity.

References: [GitHub contribution rules](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile), [ContributionsCollection schema](https://docs.github.com/en/graphql/reference/users#contributionscollection), [REST PR metadata](https://docs.github.com/en/rest/pulls/pulls#get-a-pull-request).

## Native contribution breakdown graph

The four-axis graph in Shane’s reference is GitHub’s native **Activity overview**. It belongs to the profile below the native contribution calendar, outside the README. The README does not recreate or embed it.

To display it, open the [GitHub profile](https://github.com/sumnlikeshane), then select **Contribution settings → Activity overview** above the contributions graph. See [GitHub’s instructions](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/showing-an-overview-of-your-activity-on-your-profile). Browser access was unavailable during this revision, so the account setting was not changed or verified.

## Technology logo attribution

Badges are generated locally with original [Devicon v2.17.0](https://github.com/devicons/devicon/tree/v2.17.0) SVG logo artwork. Source logos are in assets/stack/logos, with the upstream MIT license in that directory. Their sizing and accessible descriptions are adapted for this profile. Brand marks remain the property of their respective owners.

## Maintenance and validation

Copy: scripts/compose_readme.py. Project/tool selections: data/profile.json. Header/badges: scripts/generate_assets.py. Activity layout: scripts/generate_dashboard.py and scripts/svg.py.

```sh
python3 scripts/refresh.py --from-snapshot data/github.json
python3 scripts/validate_profile.py
python3 -m unittest discover -s tests -v
```

The scheduled workflow runs daily at **04:17 UTC / 09:47 IST**, plus manual dispatch. It uses the built-in GITHUB_TOKEN with job-level contents:write. Fetching, staged generation and validation precede promotion. Write failures roll back replacements. The bot commits only README, assets and the sanitized snapshot. API failures never become zero data.

Optional local preview dependencies are Markdown and Playwright. The preview uses GitHub-like typography and table styling and supports local file URLs:

```sh
python3 scripts/preview.py --inspect --url file:///ABSOLUTE/REPOSITORY/PATH/.preview/index.html --executable /path/to/chrome
```

Preview output is ignored by Git. Local checks cover image loads, document overflow and SVG text bounds in dark/light themes at desktop, laptop and mobile widths. Hosted GitHub rendering, Camo caching, workflow permissions and bot pushes remain publication checks. No push or account-setting change is part of this revision.
