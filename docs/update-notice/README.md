# Update NOTICE

The `.github/workflows/update-notice.yaml` reusable GitHub Action regenerates
a repository's `NOTICE` file of third-party licenses when Go dependencies
change, committing the result directly back to the branch that triggered the
workflow. Dependency update pull requests, including Renovate's, then carry
their own license attribution update.

## Prerequisites

The calling repository must provide:

- A **`Taskfile.yml`** with a task matching `task-command` (default:
  `notice`).
- A **script or command** (invoked by that task) that rewrites `NOTICE` from
  the current dependency set. The task must run without arguments, produce
  the same output on Linux as locally, and exit non-zero on failure.

See [`datumctl/scripts/licenses/notice.sh`](https://github.com/datum-cloud/datumctl/blob/main/scripts/licenses/notice.sh)
for a reference implementation that uses `go-licenses` and covers every
platform the release builds for.

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `go-version-file` | No | `go.mod` | Path to `go.mod`, used by `actions/setup-go` |
| `task-command` | No | `notice` | Task command to run from the calling repo's `Taskfile.yml` |
| `notice-path` | No | `NOTICE` | Path to the NOTICE file to check and commit after the task runs |
| `commit-message` | No | `chore: update NOTICE for go deps` | Commit message |

## Required Permissions

```yaml
permissions:
  contents: write
```

## Usage

```yaml
name: update-notice

on:
  push:
    branches-ignore:
      - main
    paths:
      - 'go.mod'
      - 'go.sum'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-notice:
    uses: datum-cloud/actions/.github/workflows/update-notice.yaml@v1.23.0
    secrets: inherit
```

## Commit as a GitHub App

By default the commit is made with `GITHUB_TOKEN`. GitHub then holds the pull
request's workflow runs for that commit until someone with write access
approves them, so a required check stays missing and auto-merge waits.

To start CI without that approval, pass a GitHub App's credentials instead of
`secrets: inherit`:

```yaml
jobs:
  update-notice:
    uses: datum-cloud/actions/.github/workflows/update-notice.yaml@<version>
    secrets:
      app-id: ${{ secrets.RELEASE_BOT_APP_ID }}
      app-private-key: ${{ secrets.RELEASE_BOT_APP_PRIVATE_KEY }}
```

`secrets: inherit` alone keeps `GITHUB_TOKEN`, because the organization's
secrets have other names. Before you switch a repository:

- Install the App on the repository, with contents write.
- If `license/cla` is a required check there, add the App's bot account to the
  CLA allowlist. Otherwise its commit leaves that check pending.

The token covers only the calling repository and only its contents. The task
from the branch runs without it in its environment.

Renovate stops rebasing a pull request once another author commits to it. To
keep it rebasing, add the bot's commit email to `gitIgnoredAuthors` in the
repository's Renovate config. A rebase drops the generated commit, and this
workflow makes it again.

## How It Works

1. Checks out the repository at the triggering commit.
2. Installs Go and Task.
3. Runs `task <task-command>`, which regenerates `NOTICE`.
4. Diffs `NOTICE`. If unchanged, exits cleanly with no commit.
5. Commits the updated `NOTICE` to the triggering branch through the GitHub
   API, so GitHub signs the commit. The commit only lands if the branch is
   still at the commit the job checked out.
6. If another workflow triggered by the same push (such as
   [`nix-update-hash`](../nix-update-hash/)) moved the branch first, fetches
   the branch, resets the checkout to it, runs the task again from scratch,
   and commits on the new head. This repeats up to five attempts in total.
   Any other failure ends the run without a retry.

## Best Practices

- Trigger on `push` with `paths: [go.mod, go.sum]` so the workflow only runs
  when Go dependencies actually change.
- Ignore `main` in the trigger. This workflow pushes directly to the
  triggering branch, and `go.mod` changes should arrive via a pull request
  branch.
- Keep the `paths` filter. The NOTICE commit changes neither file, so it does
  not re-run this workflow, also when it is made
  [as a GitHub App](#commit-as-a-github-app).
