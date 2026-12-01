---
name: profile-showcase
description: Propose a new project for the vimkim/vimkim GitHub profile README and add it after the user confirms.
disable-model-invocation: true
---

# Profile showcase

The user lists projects that carry a good idea or a working result in the `vimkim/vimkim` profile README, which GitHub renders as their public profile. This skill proposes a **candidate** repository and writes it to the profile only after the user says yes.

Talk to the user in Korean. Keep code, paths, identifiers, and the README text in English.

## 1. Pick the candidate

- Argument given (`owner/repo`, GitHub URL, or local path): that repository.
- No argument, and the current checkout's `origin` is a `vimkim/*` GitHub repository: that repository.
- Otherwise: list repositories the profile does not link yet, newest first, with `gh repo list vimkim --limit 200 --json nameWithOwner,isPrivate,isFork,isArchived,createdAt,pushedAt,description`, and let the user choose one or more. Run steps 2–5 for each.

Done when every candidate is a concrete `owner/repo`.

## 2. Read the profile

Read the README from GitHub, since the remote `main` is the truth: `gh api repos/vimkim/vimkim/readme --jq .content | base64 -d`.

A project can appear in three places:

- `## Selected projects` table (`Project | What it helps with`): flagship tools a visitor can try.
- `### Workflow tools & daemons` table (`Tool | Type | Stage | What it does`): parts of the AI, CI, and review workflow shown in the architecture diagram.
- `## All projects` catalog: one bullet per project under a `###` category. Every showcased project has a catalog entry; the two tables are optional promotions.

Catalog entry format, which `scripts/update_project_dates.py` parses to refresh dates weekly and on each README push:

```markdown
- [name](https://github.com/vimkim/name) <sub>updated YYYY-MM-DD</sub> — One-line description
```

A private repository's description ends with ` (private)`.

If the candidate is already linked, report where and stop. When its entry has gone stale (renamed, deprecated, description no longer true), propose that edit through steps 4–5 instead.

## 3. Assess fit

Collect evidence: the repository description and README, commit count and date span, languages, usage or install instructions, visibility, fork status.

A project fits when it has a distinct idea or a usable result: its README states the purpose, its work goes past the initial scaffold, and one line can tell a profile visitor what it gives them. Scratch copies (PR snapshots, dated copies such as `*-pr-8` or `*-20261125`), forks without own work, and empty repositories get a skip recommendation.

For a private repository, the profile is public: the name and description become visible to everyone. Write the description at the level of the existing private entries, with no company-internal detail.

Done when you have a verdict (add or skip) backed by one to three evidence lines.

## 4. Propose and confirm

Show the user:

- The verdict and its evidence.
- The category: an existing `###` heading, or a new one only when none fits.
- The exact catalog line, and the exact table row when you recommend a promotion.
- For a private repository, a note that its name and description become public.

Match the description to its neighbours: English, one line, about 25 words or fewer, stating what the reader gets.

Then ask with AskUserQuestion, question `vimkim/vimkim README에 올릴까요?`, options:

- 카탈로그에 추가
- 카탈로그 + 표에 추가 (name the table)
- 올리지 않음

Mark the option matching your verdict `(Recommended)`. When the user asks for changes, revise and ask again. Write nothing to the profile until the user picks an add option.

## 5. Publish

The profile repository is Tier 1; follow `~/.agents/references/git-workflow.md` for the task worktree, ff-only merge, push, and cleanup.

1. Use the checkout at `~/gh/vimkim` (create it with `gh repo clone vimkim/vimkim ~/gh/vimkim`), and `git pull --ff-only` on `main` before branching.
2. Insert the approved lines. Within a category, keep the existing order: alphabetical when the neighbours are, otherwise append. Take the date from `gh api repos/<owner>/<repo>/commits?per_page=1 --jq '.[0].commit.committer.date'`, as a UTC date.
3. Check:
   - `python3 -B -m unittest discover -s scripts -p 'test_*.py'`
   - The date updater parses the new entry: `python3 -B -c "import sys; sys.path.insert(0, 'scripts'); import update_project_dates as u; print('\n'.join(m['repo'] for m in u.PROJECT.finditer(open('README.md').read())))" | grep -Fx '<owner>/<repo>'`
   - `git diff --check`, and the diff holds only the approved lines.
4. Commit `docs(readme): add <name>` (or `docs(readme): update <name>`), merge, and push `main` to `origin`.

Done when `origin/main` contains the commit and the GitHub README shows the new line. Report the commit and `https://github.com/vimkim`.
