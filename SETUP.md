# Profile installation

1. Create a public repository named exactly sumnlikeshane in your GitHub account.
2. Copy the contents of this kit to the repository root, including the hidden .github folder.
3. Review the bio, project descriptions, stack and linked open-source status in README.md. Add your verified portfolio and LinkedIn links. Do not publish private project details or unapproved screenshots.
4. Commit and push to the default branch. The README is now shown on your profile.
5. On the repository's Actions tab, choose Update contribution card, select the default branch and Run workflow. Verify the generated SVGs and the profile in both themes.
6. Enable Activity overview in your profile's Contribution settings; enable anonymized private contributions only if you want to disclose activity counts.
7. Pin Heurisko, ArdorLite and LocalLens. Add public, documented projects when ready.
8. The workflow refreshes weekly using the repository's built-in token. It queries GitHub-visible data; category totals can differ from the native calendar. If permissions or API access prevent the workflow from running, use the native graph or generate locally: authenticate gh using gh auth login, run python3 scripts/activity.py, inspect outputs for disclosure, commit the two SVGs manually. Never commit credentials.
9. Update open-source statuses as reviews progress. The linked PRs and issues remain the authoritative record.
10. If scheduled workflows are disabled due to inactivity, re-enable them on the Actions tab.

The initial cards intentionally contain no invented numbers. The workflow must run to replace them. Do not edit the generated counts manually.
