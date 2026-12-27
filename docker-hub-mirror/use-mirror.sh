#!/usr/bin/env bash
# Points this job's Docker at mirror.gcr.io. A job that cannot use the mirror
# still has Docker Hub, so nothing here fails the job.
set -euo pipefail

mirror=mirror.gcr.io
daemon_config=${DOCKER_DAEMON_CONFIG:-/etc/docker/daemon.json}

skip() {
  echo "::notice title=Docker Hub mirror::$1; Docker Hub pulls go direct"
  exit 0
}

mirrors=$(docker info --format '{{join .RegistryConfig.Mirrors " "}}' 2>/dev/null) || skip "no Docker daemon answers"
if [[ -n $mirrors ]]; then
  echo "Docker already uses $mirrors"
  exit 0
fi

# Buildx gives this file to every builder that names no config of its own.
buildkit_config=${BUILDX_CONFIG:-${DOCKER_CONFIG:-$HOME/.docker}/buildx}/buildkitd.default.toml
if [[ ! -e $buildkit_config ]] && ! { mkdir -p "${buildkit_config%/*}" &&
  printf '[registry."docker.io"]\n  mirrors = ["%s"]\n' "$mirror" >"$buildkit_config"; } 2>/dev/null; then
  skip "$buildkit_config is not writable"
fi

current=$(sudo -n cat "$daemon_config" 2>/dev/null || echo '{}')
updated=$(jq --arg mirror "https://$mirror" '."registry-mirrors" = [$mirror]' <<<"$current") || skip "$daemon_config is not JSON"
if ! { sudo -n mkdir -p "${daemon_config%/*}" && sudo -n tee "$daemon_config" <<<"$updated" >/dev/null; }; then
  skip "$daemon_config is not writable"
fi
# A reload applies mirrors without stopping the job's service containers.
sudo -n systemctl reload docker || skip "the Docker daemon did not reload"

for _ in {1..20}; do
  if [[ $(docker info --format '{{join .RegistryConfig.Mirrors " "}}' 2>/dev/null) == *"$mirror"* ]]; then
    echo "Docker Hub pulls go through $mirror"
    exit 0
  fi
  sleep 0.5
done
skip "the Docker daemon did not take the mirror"
