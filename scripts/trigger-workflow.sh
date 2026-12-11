#!/bin/sh
# Records the installed game version, then starts the feed workflow on GitHub.
# launchd runs this at 10:00 local time; see install-launchd.sh.
# Usage: trigger-workflow.sh OWNER/REPO
#
# The version history lives in the GAME_VERSIONS repository variable, which the
# workflow reads. Set STS2_RELEASE_INFO to read the version from another path.
set -u

repo="$1"
attempts=6
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
release_info="${STS2_RELEASE_INFO:-$HOME/Library/Application Support/Steam/steamapps/common/Slay the Spire 2/SlayTheSpire2.app/Contents/Resources/release_info.json}"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"; }

record_version() {
  if [ ! -f "$release_info" ]; then
    log "no game install at $release_info; the feed keeps its recorded versions"
    return 0
  fi
  tmp="$(mktemp)"
  if ! gh variable get GAME_VERSIONS -R "$repo" > "$tmp" 2>/dev/null; then
    # Start a new history only when the variable does not exist. Any other
    # failure (network, auth) leaves the history alone.
    if ! names="$(gh variable list -R "$repo" --json name -q '.[].name')"; then
      log "could not read GAME_VERSIONS; version not recorded"
      rm -f "$tmp"
      return 0
    fi
    if printf '%s\n' "$names" | grep -qx GAME_VERSIONS; then
      log "could not read GAME_VERSIONS; version not recorded"
      rm -f "$tmp"
      return 0
    fi
    echo '{}' > "$tmp"
  fi
  cp "$tmp" "$tmp.before"
  if python3 "$repo_dir/sts2_daily.py" --versions "$tmp" --record-version "$release_info" \
    && ! cmp -s "$tmp" "$tmp.before"; then
    if gh variable set GAME_VERSIONS -R "$repo" < "$tmp"; then
      log "updated GAME_VERSIONS"
    else
      log "could not update GAME_VERSIONS"
    fi
  fi
  rm -f "$tmp" "$tmp.before"
}

record_version

i=1
while [ "$i" -le "$attempts" ]; do
  if gh workflow run daily-feed.yml -R "$repo"; then
    log "started workflow"
    exit 0
  fi
  log "attempt $i of $attempts failed"
  [ "$i" -lt "$attempts" ] && sleep 300
  i=$((i + 1))
done
exit 1
