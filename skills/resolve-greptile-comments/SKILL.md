---
name: resolve-greptile-comments
description: "Close out replied Greptile review threads on a GitHub PR by requesting a Greptile re-review, so Greptile resolves its own threads, then list the threads left for the user to resolve. Use when the user wants to close, resolve, clean up, or dismiss Greptile or bot review threads that already have replies. Triggers on phrases like 'close greptile comments', 'resolve bot comments', 'clean up greptile threads', or 'dismiss replied review comments'."
argument-hint: "<pr-url-or-number> [--repo owner/repo]"
---

# Close Out Replied Greptile Threads

Ownership rule: an agent replies to review threads; Greptile resolves its own threads when it re-reviews; the user resolves every remaining thread personally. This skill therefore reads threads, posts one `@greptileai review this` request, and reports. Its only GitHub write is that one PR comment. Thread state changes stay with Greptile and the user, including when the user asks for this skill by its old wording ("resolve the Greptile comments"): this skill's answer to that request is the re-review plus a list of threads for the user.

The run is done when the report in Step 5 lists every unresolved Greptile thread in exactly one bucket.

## Step 1: Parse the PR reference

Extract owner, repo, and PR number from `$ARGUMENTS`:

- Full URL: `https://github.com/OWNER/REPO/pull/NUMBER`
- Short: `OWNER/REPO#NUMBER`
- Number only: `NUMBER` (uses `--repo`, or the current repo via `gh repo view`)

```bash
REF="$ARGUMENTS"
if echo "$REF" | grep -qE 'github\.com/'; then
  OWNER=$(echo "$REF" | sed -E 's|.*github\.com/([^/]+)/([^/]+)/pull/([0-9]+).*|\1|')
  REPO=$(echo "$REF" | sed -E 's|.*github\.com/([^/]+)/([^/]+)/pull/([0-9]+).*|\2|')
  PR_NUMBER=$(echo "$REF" | sed -E 's|.*github\.com/([^/]+)/([^/]+)/pull/([0-9]+).*|\3|')
elif echo "$REF" | grep -qE '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#[0-9]+$'; then
  OWNER=$(echo "$REF" | cut -d/ -f1)
  REPO=$(echo "$REF" | cut -d/ -f2 | cut -d# -f1)
  PR_NUMBER=$(echo "$REF" | cut -d# -f2)
else
  PR_NUMBER=$(echo "$REF" | grep -oE '[0-9]+')
  OWNER=$(gh repo view --json owner -q '.owner.login')
  REPO=$(gh repo view --json name -q '.name')
fi
```

## Step 2: Classify the Greptile threads

Save this read-only query as `threads.graphql` in a temporary directory; Steps 2 and 4 both run it:

```graphql
query($owner: String!, $name: String!, $number: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      author { login }
      reviewThreads(first: 100) {
        nodes {
          id
          isResolved
          comments(first: 1) { nodes { author { login } path line url } }
          latest: comments(last: 20) { nodes { author { login } createdAt } }
        }
      }
    }
  }
}
```

```bash
gh api graphql -F query=@threads.graphql -F owner="$OWNER" -F name="$REPO" -F number="$PR_NUMBER"
```

Keep the threads whose first comment author is `greptile-apps` (or `greptile-apps[bot]`) and whose `isResolved` is `false`. Sort each one into a bucket:

- **replied**: a comment by the PR author or the `viewer` login comes after the last Greptile comment in `latest`.
- **unreplied**: no such reply. These need an answer before Greptile can settle them; leave them for the user or the agent that owns the PR.

If there are no replied threads, skip to Step 5.

## Step 3: Request one Greptile re-review

Post the request once per run, after the replies (and any fix pushes) are in place:

```bash
gh pr comment "$PR_NUMBER" --repo "$OWNER/$REPO" --body "@greptileai review this"
```

Record the time just before posting as `REQUESTED_AT`. Skip the post if a `@greptileai review this` comment from the viewer already sits after the newest reply and Greptile has not answered it yet; reuse that comment's time as `REQUESTED_AT`.

## Step 4: Wait a bounded time for Greptile

Re-run the Step 2 query every 30 seconds for at most 10 minutes. Stop early once no replied thread is still unresolved. Greptile marks the threads it considers addressed as resolved; the wait ends at the bound whatever the state, with no second request.

## Step 5: Report

Print, with each thread's path, line, and URL:

- **Resolved by Greptile**: replied threads that became resolved during the wait.
- **For the user to resolve**: replied threads still unresolved after the wait. Say plainly that the user resolves these personally.
- **Needs a reply first**: unreplied threads.
- Whether the re-review request was posted, reused, or skipped, and how long the wait lasted.
