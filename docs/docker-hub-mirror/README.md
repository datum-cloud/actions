# Docker Hub mirror

GitHub's hosted runners share Docker Hub's rate limits, so a pull can fail with
`429 Too Many Requests` or a rejected login that no repository owns. This
composite action sends Docker Hub pulls through Google's public mirror,
`mirror.gcr.io`, for the rest of the job. It needs no credential.

```yaml
steps:
  - uses: datum-cloud/actions/docker-hub-mirror@<release>
  - uses: docker/setup-buildx-action@<version>
```

Put it before anything that pulls an image or creates a Buildx builder.

- **Docker Hub is the fallback.** The mirror holds popular public images. Docker
  and BuildKit ask Docker Hub for the rest.
- **A tag can lag.** The mirror may serve a moving tag a little after Docker Hub
  changes it. Pin a digest where that matters.
- **It never fails the job.** Without Docker or `sudo` it prints a notice and
  pulls go direct. A daemon that already has a mirror is left alone.
- **Service containers start before any step.** Name the mirror in the image
  instead, for example `mirror.gcr.io/library/registry:3.0.0`.
- **Images pulled inside a kind cluster** use the node's own containerd, which
  this does not change.
