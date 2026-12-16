# Reusable GitHub Actions

This directory contains documentation for the reusable GitHub actions that are
available for use across the organization.

## Available Actions

### Publishing & Distribution

- [**Publish Docker Images**](./publish-docker/) - Build and push Docker images to GitHub Container Registry
- [**Publish Kustomize Bundle**](./publish-kustomize-bundle/) - Build and push Kustomize bundles to GitHub Container Registry
- [**Update Plugin Index**](./update-plugin-index/) - Open a PR against a datumctl plugin catalog to bump a plugin manifest to a new release, refreshing version, URLs, and checksums
- [**Docker Hub Mirror**](./docker-hub-mirror/) - Pull Docker Hub images through a public mirror, so shared rate limits on hosted runners do not fail the job

### Dependency Upkeep

- [**Nix Update VendorHash**](./nix-update-hash/) - Recompute `vendorHash` in `flake.nix` when Go dependencies change and commit it to the triggering branch
- [**Update NOTICE**](./update-notice/) - Regenerate the NOTICE file of third-party licenses when Go dependencies change and commit it to the triggering branch

### Validation & Linting

- [**Basic CI**](./ci-basic/) - Build and test a repository without publishing: Node, Go, Python (Poetry) and Dockerfile builds, each when present
- [**Lint GitHub Actions Workflows**](./lint-workflows/) - Validate workflow files using actionlint to catch errors and best practice violations
- [**Validate Kustomize Configurations**](./validate-kustomize/) - Validate all Kustomize configurations by building them and checking for errors
- [**Code Scan**](./code-scan/) - Scan source for injected code, such as process execution, dynamic code execution, and downloads piped into a shell, and fail on any finding that the central ignore file doesn't cover
- [**pnpm Policy**](./pnpm-policy/) - Fail when a pnpm project drops the org's install policy: an unpinned or old pnpm, no release delay, no trust policy, or install scripts allowed for every package
- [**Lockfile Check**](./lockfile-check/) - Fail when an npm, pnpm, or Yarn lockfile resolves a package from anywhere other than an approved registry, such as a tarball URL, a git source, or a path outside the repository
- [**Vulnerability Scan**](./vuln-scan/) - Scan Go modules, lockfiles, and container images for known vulnerabilities on every pull request and weekly, and fail on any that aren't explicitly ignored
- [**Guard Tamper**](./guard-tamper/) - Remove or weaken each guard a pull request changes and report the ones no test catches

## Usage

All workflows are designed to be used as reusable workflows. Reference them in your repository workflows using:

```yaml
jobs:
  job-name:
    uses: datum-cloud/actions/.github/workflows/<workflow-name>.yaml@v1.23.0
    with:
      # inputs here
    secrets: inherit
```

## Best Practices

- **Pin an exact release tag**: Reference workflows with an exact release tag,
  such as `@v1.23.0`, and let Renovate bump it. This repository publishes no
  major-version tag such as `@v1`, so a reference to one fails
- **Inherit secrets**: Use `secrets: inherit` to pass repository secrets to reusable workflows
- **Set permissions**: Explicitly define required permissions in your workflow
- **Review documentation**: Check individual action documentation for specific requirements and examples

## Contributing

When adding new reusable workflows:

1. Create the workflow file in `.github/workflows/`
2. Add comprehensive documentation in `docs/<workflow-name>/README.md`
3. Follow the established documentation structure
4. Update this README to include the new action
5. Create a release with appropriate version tags

## Support

For issues or questions about these actions, please open an issue in the repository.
