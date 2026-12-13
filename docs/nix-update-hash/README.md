# Nix Update VendorHash

The `.github/workflows/nix-update-hash.yaml` reusable GitHub Action
automatically updates the `vendorHash` in `flake.nix` when Go dependencies
change, committing the result directly back to the branch that triggered the
workflow.

## Prerequisites

The calling repository must provide:

- A **`Taskfile.yml`** with a task matching `task-command` (default:
  `nix-update-hash`).
- A command (run by that task) that recomputes the `vendorHash` and writes it
  back to `flake.nix`. The task must run without arguments and exit non-zero
  on failure.

[`nix-update`](https://github.com/Mic92/nix-update) from nixpkgs does this, so
the calling repo needs no script of its own. For a flake whose Go package is
`packages.<system>.default`:

```yaml
tasks:
  nix-update-hash:
    desc: Update the vendorHash in flake.nix after go.mod or go.sum change
    cmds:
      # --inputs-from . runs nix-update from the nixpkgs pinned in flake.lock.
      - nix run --inputs-from . nixpkgs#nix-update -- --flake --version=skip default
```

Replace `default` with the package's attribute name if it differs. `nix-update`
leaves `flake.nix` alone when the hash is already correct, and exits non-zero
when the modules fail to download.

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `go-version-file` | No | `go.mod` | Path to `go.mod`, used by `actions/setup-go` |
| `task-command` | No | `nix-update-hash` | Task command to run from the calling repo's `Taskfile.yml` |
| `flake-path` | No | `flake.nix` | Path to `flake.nix` to check and commit after the task runs |
| `commit-message` | No | `chore(nix): update vendorHash for go deps` | Commit message |

## Required Permissions

```yaml
permissions:
  contents: write
```

## Usage

```yaml
name: nix-update-hash

on:
  push:
    paths:
      - 'go.mod'
      - 'go.sum'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-hash:
    uses: datum-cloud/actions/.github/workflows/nix-update-hash.yaml@v1.23.0
    secrets: inherit
```

## How It Works

1. Checks out the repository at the triggering commit.
2. Installs Nix, Go, and Task.
3. Runs `task <task-command>`, which recomputes `vendorHash` and writes it
   back to `flake.nix`.
4. Diffs `flake.nix`. If unchanged, exits cleanly with no commit.
5. Commits the updated `flake.nix` to the triggering branch through the
   GitHub API, so GitHub signs the commit. The commit only lands if the
   branch is still at the commit the job checked out.
6. If another workflow triggered by the same push (such as
   [`update-notice`](../update-notice/)) moved the branch first, fetches the
   branch, resets the checkout to it, runs the task again from scratch, and
   commits on the new head. This repeats up to five attempts in total. Any
   other failure ends the run without a retry.

## Best Practices

- Trigger on `push` with `paths: [go.mod, go.sum]` so the workflow only runs
  when Go dependencies actually change.
- Use `secrets: inherit` so `GITHUB_TOKEN` is available to both Nix and the
  push step.
- This workflow pushes directly to the triggering branch. Do not trigger it on
  `main` — `go.mod` changes should always arrive via a pull request branch.
