#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
helper="$repo/skills/todo-conventions/scripts/hub.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/home" TODO_HUB="$tmp/old hub" GIT_CONFIG_NOSYSTEM=1
unset TODO_HUB_MODE TODO_HUB_BRANCH TODO_HUB_REPO TODO_HUB_SSH_HOST GIT_CONFIG_GLOBAL
export GIT_ALLOW_PROTOCOL=file
mkdir -p "$HOME" "$TODO_HUB"
git config --global user.email test@example.invalid
git config --global user.name Tester
git init -q --bare "$tmp/origin"
git init -q -b notes/current "$tmp/seed"
cp -R "$repo/seed/." "$tmp/seed"
git -C "$tmp/seed" add .
git -C "$tmp/seed" commit -qm seed
git -C "$tmp/seed" push -q "$tmp/origin" HEAD
git config --global url."$tmp/origin".insteadOf https://github.com/example/hub.git
git config --global --add url."$tmp/origin".insteadOf git@personal:example/hub.git

hub() { python3 "$helper" "$@"; }
field() { python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }
start() { hub open | field root; }
reject() {
  if "$@" >"$tmp/out" 2>"$tmp/error"; then echo "Unexpected success: $*" >&2; exit 1; fi
}
remote() { git -C "$tmp/origin" "$@"; }
[ "$(start)" = "$TODO_HUB" ]
export TODO_HUB_MODE=remote
reject hub open
export TODO_HUB_REPO=example/hub TODO_HUB_BRANCH=notes/current
(TODO_HUB_REPO=../hub reject hub open)
(TODO_HUB_BRANCH=bad..ref reject hub open)
(TODO_HUB_SSH_HOST='bad host' reject hub open)
for hook in "$repo"/hooks/*.sh; do
  [ "${hook##*/}" = hub-mode.sh ] && continue
  PLUGIN_ROOT="$repo" bash "$hook" </dev/null >/dev/null
done
[ -z "$(ls -A "$TODO_HUB")" ]
echo 'ok - local fallback is disabled and maintenance hooks leave the old hub untouched'

a="$(start)"
b="$(start)"
[ "$a" != "$b" ]
task=projects/work/example-feature/tasks.md
printf '\nfirst\n' >> "$a/$task"
printf '\nregistry change\n' >> "$a/index.md"
printf '\nother client\n' >> "$b/archive.md"
reject hub close "$a"
reject hub save "$a" -- "$task"
(TODO_HUB_BRANCH=main reject hub save "$a" -- "$task" index.md)
saved="$(hub save "$a" -- "$task" index.md | field saved)"
[ ! -d "$a" ]
[ "$saved" = "$(remote rev-parse notes/current)" ]
[ "$(remote diff-tree --no-commit-id --name-only -r "$saved" | wc -l)" -eq 2 ]
hub save "$b" -- archive.md >/dev/null
c="$(start)"
grep -q '^first$' "$c/$task"
grep -q '^other client$' "$c/archive.md"
grep -q '^registry change$' "$c/index.md"
echo 'ok - isolated snapshots, scoped atomic writes, independent concurrent updates'

d="$(start)"
echo left >> "$c/index.md"
echo right >> "$d/index.md"
hub save "$c" -- index.md >/dev/null
reject hub save "$d" -- index.md
grep -q 'Concurrent update' "$tmp/error"
grep -q '^right$' "$d/index.md"
remote show notes/current:index.md | grep '^left$'
echo 'ok - conflicting edits remain recoverable and never overwrite the remote'

renamed="$(start)"
writer="$(start)"
mv "$renamed/$task" "$renamed/projects/moved.md"
echo update >> "$writer/$task"
hub save "$renamed" -- "$task" projects/moved.md >/dev/null
reject hub save "$writer" -- "$task"
grep -q 'publication scope' "$tmp/error"
echo 'ok - concurrent renames cannot redirect a reviewed change'

e="$(start)"
echo new > "$e/projects/new file.md"
echo unrelated > "$e/private"
reject hub save "$e" -- 'projects/new file.md' private
rm "$e/private"
printf '#!/bin/sh\nexit 1\n' > "$tmp/origin/hooks/pre-receive"
chmod +x "$tmp/origin/hooks/pre-receive"
reject hub save "$e" -- 'projects/new file.md'
[ -f "$e/projects/new file.md" ]
rm "$tmp/origin/hooks/pre-receive"
hub save "$e" -- 'projects/new file.md' >/dev/null
remote show 'notes/current:projects/new file.md' | grep '^new$'
echo 'ok - failed push retains work, retry publishes the requested file'

# Simulate a lost reply after the server has accepted a commit.
export REAL_GIT="$(command -v git)"
mkdir "$tmp/bin"
cat > "$tmp/bin/git" <<'SHIM'
#!/bin/sh
for arg in "$@"; do
  if [ "$arg" = ls-remote ]; then exit 1; fi
done
exec "$REAL_GIT" "$@"
SHIM
chmod +x "$tmp/bin/git"
lost="$(start)"
echo change >> "$lost/archive.md"
PATH="$tmp/bin:$PATH" reject hub save "$lost" -- archive.md
accepted="$(remote rev-parse notes/current)"
[ -f "$lost/archive.md" ]
[ "$(hub save "$lost" -- archive.md | field saved)" = "$accepted" ]
[ "$(remote rev-parse notes/current)" = "$accepted" ]
echo 'ok - lost confirmation retries without double publication'

unset TODO_HUB_MODE TODO_HUB_REPO TODO_HUB_BRANCH
mkdir -p "$HOME/.config/todo-list"
echo '{"repo":"example/hub","branch":"notes/current","ssh_host":"personal","name":"Test Hub"}' > "$HOME/.config/todo-list/hub.json"
f="$(start)"
[ "$(git -C "$f" config user.name)" = "Test Hub" ]
hub close "$f" >/dev/null
[ ! -e "$f" ]
[ "$(TODO_HUB_MODE=local start)" = "$TODO_HUB" ]
mv "$tmp/origin" "$tmp/unavailable"
reject hub open
[ -z "$(ls -A "$TODO_HUB")" ]
echo 'ok - shared configuration, SSH host selection, clean close and offline behavior'
for skill in "$repo"/skills/*/SKILL.md; do
  case "$skill" in */todo-style/*|*/todo-conventions/*) continue ;; esac
  if grep -q TODO_HUB "$skill"; then
    grep -q 'scripts/hub.py open' "$skill"
    grep -q '#remote-snapshots' "$skill"
  fi
done
echo 'ok - every project skill uses the snapshot protocol'
