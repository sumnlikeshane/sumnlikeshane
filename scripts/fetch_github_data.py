"""Fetch and sanitize real GitHub data. Python standard library + authenticated gh.

Private identities never leave this process. Calendar publication also requires
its total to match the anonymous native profile, preventing owner-only totals.
"""
import datetime as dt
import json
import re
import subprocess
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
BASE = """query($login:String!, $from:DateTime!, $to:DateTime!) {
 user(login:$login) { contributionsCollection(from:$from,to:$to) {
 startedAt endedAt totalCommitContributions totalPullRequestContributions
 totalIssueContributions totalPullRequestReviewContributions
 totalRepositoriesWithContributedCommits restrictedContributionsCount
 contributionCalendar { totalContributions weeks {
 contributionDays {date weekday contributionCount contributionLevel} } }
 commitContributionsByRepository(maxRepositories:100) {
 repository {nameWithOwner isPrivate} contributions {totalCount} }
 } }
}"""


def api(endpoint, fields=None):
    command = ["gh", "api", endpoint]
    for key, value in (fields or {}).items():
        command += ["-f", f"{key}={value}"]
    for attempt in range(3):
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=90)
            if result.returncode:
                raise RuntimeError("GitHub API request failed; check authentication/rate limits")
            data = json.loads(result.stdout)
            if data.get("errors"):
                raise RuntimeError("GitHub returned GraphQL errors; snapshot was not replaced")
            return data
        except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def connection(login, start, end, field, node):
    cursor = None
    nodes = []
    while True:
        query = f"""query($login:String!,$from:DateTime!,$to:DateTime!,$cursor:String) {{
        user(login:$login) {{ contributionsCollection(from:$from,to:$to) {{
        {field}(first:100,after:$cursor) {{ totalCount pageInfo {{hasNextPage endCursor}}
        nodes {{ {node} {{repository {{nameWithOwner isPrivate}}}} }} }} }} }} }}"""
        fields = {"query": query, "login": login, "from": start, "to": end}
        if cursor:
            fields["cursor"] = cursor
        data = api("graphql", fields)["data"]["user"]["contributionsCollection"][field]
        if not isinstance(data["totalCount"], int):
            raise ValueError("Missing contribution connection total")
        nodes.extend(data["nodes"])
        if not data["pageInfo"]["hasNextPage"]:
            if len(nodes) != data["totalCount"]:
                raise ValueError("Incomplete contribution pagination")
            return nodes
        next_cursor = data["pageInfo"]["endCursor"]
        if not next_cursor or next_cursor == cursor:
            raise ValueError("Contribution pagination did not advance")
        cursor = next_cursor


class PublicCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.counts = {}, {}
        self.tip, self.buffer = None, ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = (attrs["data-date"], int(attrs["data-level"]))
        if tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-"):
            self.tip, self.buffer = attrs["for"], ""

    def handle_data(self, data):
        if self.tip:
            self.buffer += data

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip:
            match = re.search(r"^(No|[\d,]+) contributions? on ", self.buffer.strip())
            if match:
                self.counts[self.tip] = 0 if match[1] == "No" else int(match[1].replace(",", ""))
            self.tip = None


def verify_public_calendar(login, days):
    request = urllib.request.Request(f"https://github.com/users/{login}/contributions",
                                     headers={"User-Agent": "profile-dashboard/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        parser = PublicCalendar()
        parser.feed(response.read().decode())
    public = {date: (parser.counts[key], level) for key, (date, level) in parser.cells.items()
              if key in parser.counts}
    if len(public) < 365:
        raise ValueError("Anonymous calendar response is incomplete or its markup changed")
    # The native HTML and GraphQL API can allocate activity to adjacent dates
    # differently (observed in this audit). Keep the actual API dates, never
    # shift a cell to force a match. Reconcile the complete public window total.
    anonymous_total = 0
    for day in days:
        if day["date"] not in public and day["count"] == 0:
            continue
        if day["date"] not in public:
            raise ValueError("Anonymous profile lacks an active calendar date")
        anonymous_total += public[day["date"]][0]
    if sum(d["count"] for d in days) != anonymous_total:
        raise ValueError("Calendar total differs from the anonymous public profile; use a public-scoped token")
    return anonymous_total


def fetch(config, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    today = now.date()
    start_date = today - dt.timedelta(days=364)
    start = start_date.isoformat() + "T00:00:00Z"
    end = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    login = config["login"]
    c = api("graphql", {"query": BASE, "login": login, "from": start, "to": end})["data"]["user"]["contributionsCollection"]
    days = sorted([{"date": d["date"], "count": d["contributionCount"], "level": d["contributionLevel"]}
                   for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]
                   if start_date.isoformat() <= d["date"] <= today.isoformat()], key=lambda d: d["date"])
    if len(days) != 365 or len({d["date"] for d in days}) != 365:
        raise ValueError("Incomplete calendar; previous data preserved")
    anonymous_total = verify_public_calendar(login, days)
    commit_repos = c["commitContributionsByRepository"]
    if len(commit_repos) != c["totalRepositoriesWithContributedCommits"]:
        raise ValueError("Commit repository list is incomplete (API maximum 100)")
    public_commits = [r for r in commit_repos if not r["repository"]["isPrivate"]]
    metrics = {"commits": sum(r["contributions"]["totalCount"] for r in public_commits)}
    repos = {r["repository"]["nameWithOwner"] for r in public_commits}
    for key, field, node in [("prs_opened", "pullRequestContributions", "pullRequest"),
                             ("issues", "issueContributions", "issue"),
                             ("reviews", "pullRequestReviewContributions", "pullRequest")]:
        items = connection(login, start, end, field, node)
        public_items = [item[node] for item in items if item.get(node) and not item[node]["repository"]["isPrivate"]]
        metrics[key] = len(public_items)
        repos.update(item["repository"]["nameWithOwner"] for item in public_items)
        if key == "prs_opened":
            upstream_repos = {x["repo"] for x in config["upstream"]}
            metrics["all_public_prs_opened"] = len(public_items)
            metrics["personal_prs_opened"] = sum(x["repository"]["nameWithOwner"].startswith(login + "/") for x in public_items)
            metrics["prs_opened"] = sum(x["repository"]["nameWithOwner"] in upstream_repos for x in public_items)
            metrics["collaborative_prs_opened"] = len(public_items) - metrics["personal_prs_opened"] - metrics["prs_opened"]
    repo_filter = " ".join("repo:" + repo for repo in sorted({x["repo"] for x in config["upstream"]}))
    query = f"is:pr author:{login} is:public is:merged merged:{start_date.isoformat()}..{today.isoformat()} {repo_filter}"
    result = api("graphql", {"query": "query($q:String!) {search(query:$q,type:ISSUE,first:1){issueCount}}", "q": query})
    metrics["prs_merged"] = result["data"]["search"]["issueCount"]
    metrics["repositories"] = len(repos)
    metrics["contributions"] = sum(d["count"] for d in days)
    upstream = []
    for item in config["upstream"]:
        endpoint = "pulls" if item["kind"] == "pull" else "issues"
        raw = api(f'repos/{item["repo"]}/{endpoint}/{item["number"]}')
        if raw["user"]["login"].lower() != login.lower():
            raise ValueError("Curated contribution author mismatch")
        if item["kind"] == "pull":
            status = "Merged PR" if raw["merged_at"] else "Open PR" if raw["state"] == "open" else "Closed · unmerged"
        else:
            status = "Reported issue · " + raw["state"]
        upstream.append({**item, "status": status, "api_title": raw["title"], "url": raw["html_url"],
                         "state": raw["state"], "merged_at": raw.get("merged_at"), "updated_at": raw["updated_at"]})
    return {"schema_version": 1, "login": login, "updated_at": end,
            "period": {"from": start_date.isoformat(), "to": today.isoformat(), "days": 365},
            "visibility": "API calendar with anonymous public total reconciliation; public-only contribution categories and merge search.",
            "anonymous_calendar_total": anonymous_total,
            "metrics": metrics, "calendar": days, "upstream": upstream,
            "sources": {"calendar": "GitHub GraphQL contributionCalendar; total reconciled against anonymous native profile",
                        "categories": "GitHub GraphQL ContributionsCollection, filtered to public repositories",
                        "merged": query}}


if __name__ == "__main__":
    # Standalone retrieval writes only to stdout. refresh.py stages the full build.
    print(json.dumps(fetch(json.loads((ROOT / "data/profile.json").read_text())), indent=2))
