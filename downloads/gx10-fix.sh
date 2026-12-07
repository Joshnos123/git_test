#!/usr/bin/env bash
# Repair the local clip portal on an existing GX10 bootstrap installation.
set -Eeuo pipefail
umask 077
stop() { printf 'STOPPED — %s\n' "$*" >&2; exit 1; }
trap 'printf "STOPPED at line %s. Keep this window open.\n" "$LINENO" >&2' ERR

docker_cmd=(docker)
if ! docker info >/dev/null 2>&1; then
  echo 'Docker needs permission. Enter your local GX10 password if prompted.'
  docker_cmd=(sudo docker)
fi
folder="$("${docker_cmd[@]}" inspect --format '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}' private-ai-studio-api-1)" ||
  stop 'Could not locate the existing Studio API container.'
[[ "$folder" == /* && -f "$folder/compose.yaml" && -s "$folder/.env" ]] ||
  stop 'The configured Studio folder could not be found.'
cd -- "$folder"
read -r digest _ < <(sha256sum compose.yaml)
case "$digest" in
  6b679c770ed6c41dc3246509383de42a6bad079240808b59e76b6b33d5919341)
    backup="$(mktemp ./compose.before-portal.XXXXXX)"
    cp -- compose.yaml "$backup"
    sed -i 's/^    command: \["bun", "run", "src\/portal.ts"\]/    entrypoint: ["bun", "run", "src\/portal.ts"]/' compose.yaml
    echo "Saved the original configuration in $folder/$backup"
    ;;
  813fae747dd8e5dcafc42d2e58d99391e73034aa62290064d4de4db2a15a0c1a)
    echo 'The portal startup setting is already corrected.'
    ;;
  *) stop 'This installation has a different configuration. Please share this message for review.' ;;
esac
"${docker_cmd[@]}" compose -f compose.yaml config --quiet
"${docker_cmd[@]}" compose -f compose.yaml up -d --no-deps portal
for _ in {1..20}; do
  if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:8080/healthz 2>/dev/null |
      python3 -c 'import json, sys; r=json.load(sys.stdin); sys.exit(0 if r.get("ok") is True and r.get("service")=="private-ai-studio-portal" else 1)' 2>/dev/null; then
    echo 'PASS — Local clip portal is responding. Open http://127.0.0.1:8080/'
    exit 0
  fi
  sleep 1
done
"${docker_cmd[@]}" compose -f compose.yaml ps -a portal
stop 'The local portal health check failed. Share the final lines shown here.'
