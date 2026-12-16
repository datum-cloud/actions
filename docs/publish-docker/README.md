# Publish Docker Images

The `.github/workflows/publish-docker.yaml` reusable GitHub Action builds and
pushes a Docker image to **GitHub Container Registry**.

## 🚀 Usage

### Inputs

- **runner** (optional, default `ubuntu-latest`): Runner label for the job, for callers outside datum-cloud that run on their own runner. A single label only. Point it only at a runner with Docker, which the buildx build needs. On milo-os that is `milo-linux-kind`, being added in https://github.com/datum-cloud/infra/issues/9954.
- **image-name** (required): The name of the docker image (without the registry) that
  should be used (e.g. cloud-portal).
- **registry-organization** (optional): The GitHub organization used in the container
  registry path (e.g. `milo-os`). Defaults to `datum-cloud`.
- **extra-build-args** (optional): Additional build arguments to pass to docker build
  in multiline string format.
- **drop-distrusted-roots** (optional, default `true`): Remove distrusted CA roots
  from the image before pushing. See [Distrusted CA roots](#distrusted-ca-roots).
- **timeout-minutes** (optional, default `60`): Maximum minutes the build job may run
  before GitHub cancels it, instead of waiting for the 6 hour default. Normal builds
  across consumers take 1-23 minutes (p95 up to 16); raise it only for a build that
  legitimately runs longer, such as a multi-arch build under QEMU.
- **cache-scope** (optional, default empty): GitHub Actions cache scope for the
  BuildKit layer cache. See [Build cache](#build-cache).
- **cache-export** (optional, default `true`): Export the layer cache after the build.
  See [Build cache](#build-cache).
- **cache-mounts** (optional, default empty): JSON map of BuildKit cache mount ids to
  their Dockerfile targets, carried between runs. See [Cache mounts](#cache-mounts).
- **cache-mounts-key-files** (optional, default `**/go.sum`): `hashFiles` pattern that
  keys the `cache-mounts` cache.

### Secrets

Pass secrets under the caller job's `secrets:` block, not `with:` — GitHub does
not allow the `secrets` context in a reusable-workflow `with:`.

- **build-secrets** (optional): BuildKit build secrets to expose to the build, in
  docker/build-push-action `id=value` multiline format. Quote each entry (e.g.
  `"unikraft-apt-auth=${{ secrets.UNIKRAFT_APT_AUTH }}"`) so a multi-line credential
  such as an apt `auth.conf` is not split on newlines. Consume them in the Dockerfile
  with `RUN --mount=type=secret,id=unikraft-apt-auth ...`. Unlike build-args, secrets
  are never written into image layers or history, so use this for credentials
  (registry/apt auth, tokens) rather than `extra-build-args`.

### Automatic Build Arguments

The workflow automatically provides the following build arguments to your Dockerfile:

- **VERSION**: Generated from git tags, branch names, or commit SHA using Docker metadata action
- **GIT_COMMIT**: The full commit SHA (`${{ github.sha }}`)
- **GIT_TREE_STATE**: Set to `clean` (CI builds are always clean)
- **BUILD_DATE**: The build time, ISO8601 in UTC (e.g. `2026-08-26T22:03:21Z`)
- **SENTRY_AUTH_TOKEN**: Passed from secrets (if available)

These are commonly used for version injection in Go applications using ldflags, e.g.:

```dockerfile
ARG VERSION=dev
ARG GIT_COMMIT=unknown
ARG GIT_TREE_STATE=dirty
ARG BUILD_DATE=unknown

RUN go build -ldflags="-X k8s.io/component-base/version.gitVersion=${VERSION} \
    -X k8s.io/component-base/version.gitCommit=${GIT_COMMIT} \
    -X k8s.io/component-base/version.gitTreeState=${GIT_TREE_STATE} \
    -X k8s.io/component-base/version.buildDate=${BUILD_DATE}" \
    -o app ./cmd/app
```

## Distrusted CA roots

Base images such as distroless and Debian still ship the eMudhra emSign Root CA
C1, ECC Root CA C3 and ECC Root CA G3, which Mozilla and the major browsers no
longer trust. By default the workflow builds your Dockerfile, then adds one
layer that rewrites every CA certificate file holding one of those roots
without it, so the image only trusts what browsers trust. Image config,
entrypoint and user are unchanged, and an image with no such files gets an
empty layer.

The filter is `scripts/drop-distrusted-roots/filter.sh`. It reads bundles under
`/etc/ssl`, `/etc/pki`, `/usr/share/ca-certificates` and
`/usr/local/share/ca-certificates`, drops roots by SHA-256 fingerprint, and
writes a root's own file empty so OpenSSL's hashed symlinks to it no longer
resolve. It does not touch language-specific stores such as Python's certifi
or Java's `cacerts`. Set `drop-distrusted-roots: false` to push the Dockerfile's
output unchanged.

## Build cache

Every build reads the BuildKit layer cache from the GitHub Actions cache and, by
default, writes it back with `mode=max`, which exports every stage's layers.

- With no `cache-scope`, every image in the repository uses BuildKit's default
  scope, so each build overwrites the cache the previous image wrote. A
  repository that publishes several images should give each one its own scope,
  such as its image name.
- `cache-export: false` keeps the cache read but skips the export. Use it when
  later builds never hit the cache, for example when stage inputs change every
  run. A large multi-stage export can take several minutes and several GB of the
  repository's 10 GB cache quota.

## Cache mounts

The BuildKit layer cache does not hold `RUN --mount=type=cache` contents, so a
fresh runner starts every cache mount empty and a Go build compiles the whole
module from cold. `cache-mounts` carries named mounts between runs:

```yaml
    with:
      cache-mounts: '{"go-mod": "/go/pkg/mod", "go-build": "/root/.cache/go-build"}'
```

with Dockerfile steps such as
`RUN --mount=type=cache,id=go-build,target=/root/.cache/go-build go build ...`.

- The cache is keyed per image on the hash of `cache-mounts-key-files`. Every
  run restores it, falling back to the image's newest earlier cache when the key
  misses.
- Only a build on the default branch whose key missed extracts and saves the
  mounts, so a cache is written once per change to the key files. Pull
  requests, tags and other refs only restore it, so they cannot fill the
  repository's 10 GB cache quota or evict the default branch's entry.
- Restoring and injecting a 602 MB Go cache took 67s in a measured site image
  build, whose Go step fell from 161s to 6s. Extraction is paid only on a
  default-branch miss.
- Go's build cache is keyed on its inputs, so a warm build links the same
  binary as a cold one; use `-trimpath` so paths do not differ either.

## Best Practices

- Always use a tagged version when referencing the GitHub action workflow to
  prevent unexpected breaking changes.

### **Workflow Examples**

#### Basic Usage

Create a workflow in your repository (e.g., `.github/workflows/publish.yaml`)
that calls this reusable action:

```yaml
name: Publish Docker Image

on:
  push:
  release:
    types: ['published']

jobs:
  publish:
    uses: datum-cloud/actions/.github/workflows/publish-docker.yaml@v1.23.0
    with:
      image-name: my-app
    secrets: inherit
```

#### Advanced Usage with Extra Build Arguments

```yaml
name: Publish Docker Image

on:
  push:
  release:
    types: ['published']

jobs:
  publish:
    uses: datum-cloud/actions/.github/workflows/publish-docker.yaml@v1.23.0
    with:
      image-name: my-app
      extra-build-args: |
        CUSTOM_ARG=value
        ANOTHER_ARG=${{ github.run_number }}
    secrets: inherit
```

#### Passing Build Secrets

Credentials the build needs (registry/apt auth, tokens) go under the caller's
`secrets:` block. Quote each entry so a multi-line value (e.g. an apt
`auth.conf`) is not split on newlines. A named `secrets:` block cannot be
combined with `secrets: inherit` in the same job, so pass any other secrets the
build needs explicitly.

```yaml
name: Publish Docker Image

on:
  push:
  release:
    types: ['published']

jobs:
  publish:
    uses: datum-cloud/actions/.github/workflows/publish-docker.yaml@v1.23.0
    with:
      image-name: my-app
    secrets:
      build-secrets: |
        "my-registry-auth=${{ secrets.MY_REGISTRY_AUTH }}"
```

## Docker Hub images

The build pulls Docker Hub images through
[`docker-hub-mirror`](../docker-hub-mirror/README.md), with Docker Hub as the
fallback. The mirror can serve a moving tag a little late, so pin base images by
digest where that matters.
