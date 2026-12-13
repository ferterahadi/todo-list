"""Open an isolated GitHub snapshot and publish one reviewed hub edit."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

CONFIG = Path.home() / ".config/todo-list/hub.json"
STORE = Path.home() / ".local/share/todo-list"
SESSIONS = STORE / "sessions"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(cwd, *args, check=True):
    # Never inherit a target repository's index, object store or worktree.
    env = {k: v for k, v in os.environ.items() if k not in {
        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
    }}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_LITERAL_PATHSPECS="1")
    result = subprocess.run(
        ["git", "-c", "push.followTags=false",
         "-c", "fetch.recurseSubmodules=false", *args],
        cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=120)
    if check and result.returncode:
        raise ValueError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout.rstrip("\n") if check else result


def destination():
    mode = os.getenv("TODO_HUB_MODE")
    if mode == "local" or (mode is None and not CONFIG.exists()):
        return None
    # Environment and file settings are complete alternatives. Never combine
    # a new repository with a previously saved account or branch.
    config = {}
    if mode is None:
        config = json.loads(CONFIG.read_text())
        require(isinstance(config, dict), "Invalid hub configuration")
        repo = config.get("repo")
        branch = config.get("branch", "main")
        host = config.get("ssh_host")
    else:
        require(mode == "remote", "TODO_HUB_MODE must be local or remote")
        repo = os.getenv("TODO_HUB_REPO")
        branch = os.getenv("TODO_HUB_BRANCH", "main")
        host = os.getenv("TODO_HUB_SSH_HOST")
    require(isinstance(repo, str) and re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repo)
        and repo.split("/")[1] not in (".", "..") and not repo.endswith(".git"),
        "Specify a GitHub owner/repository in TODO_HUB_REPO or hub.json")
    require(isinstance(branch, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", branch),
            "Invalid hub branch")
    git(None, "check-ref-format", "refs/heads/" + branch)
    if host is not None:
        require(isinstance(host, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host),
                "Invalid SSH host alias")
    url = f"git@{host}:{repo}.git" if host else f"https://github.com/{repo}.git"
    dest = {"url": url, "ref": "refs/heads/" + branch}
    for key in ("name", "email"):
        if key in config:
            value = config[key]
            require(isinstance(value, str) and value.strip() and value.isprintable(),
                    f"Invalid Git author {key}")
            dest[key] = value
    return dest


def check_tree(root, tree):
    entries = git(root, "ls-tree", "-rz", tree).split("\0")
    require(all(item.startswith(("100644 ", "100755 ")) for item in entries if item),
            "Hub must contain only regular files (no links or submodules)")
    require(any(item.endswith("\tindex.md") for item in entries), "Hub is missing index.md")


def open_hub(dest):
    if not dest:
        root = Path(os.getenv("TODO_HUB") or "~/todo").expanduser().absolute()
        return {"mode": "local", "root": str(root)}
    SESSIONS.mkdir(parents=True, exist_ok=True, mode=0o700)
    key = hashlib.sha256(json.dumps(dest).encode()).hexdigest()
    cache = STORE / (key + ".git")
    # Share objects, never a working directory. Serialize fetching and local
    # cloning so parallel commands each pin a complete, freshly fetched tip.
    with (STORE / (key + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not cache.exists():
            git(STORE, "init", "--bare", str(cache))
        git(cache, "fetch", "--no-tags", dest["url"], "+" + dest["ref"] + ":refs/heads/snapshot")
        check_tree(cache, "snapshot")
        root = Path(tempfile.mkdtemp(dir=SESSIONS, prefix="hub-"))
        try:
            git(STORE, "clone", "--local", "--no-checkout", "-b", "snapshot", str(cache), str(root))
            for key in ("name", "email"):
                if key in dest:
                    git(root, "config", "--local", "user." + key, dest[key])
            git(root, "checkout", "--detach", "HEAD")
            base = git(root, "rev-parse", "HEAD")
            (root / ".git/hub.json").write_text(json.dumps(dict(dest, base=base)))
        except Exception:
            shutil.rmtree(root)
            raise
    return {"mode": "remote", "url": dest["url"], "ref": dest["ref"], "root": str(root), "base": base}


def snapshot(root, dest):
    require(dest and root.parent == SESSIONS and root.name.startswith("hub-")
            and not root.is_symlink() and not (root / ".git").is_symlink(),
            "Expected an open remote hub snapshot")
    state = json.loads((root / ".git/hub.json").read_text())
    base = state.pop("base")
    require(state == dest, "Destination changed since open. Restore settings before retrying.")
    require(git(root, "rev-parse", "HEAD") == base, "Snapshot HEAD changed")
    return base


def paths(root):
    # Include ignored files so closing a snapshot cannot discard a new artifact.
    staged = git(root, "diff", "--no-renames", "--name-only", "-z", "--cached", "--")
    tracked = git(root, "diff", "--no-renames", "--name-only", "-z", "--")
    others = git(root, "ls-files", "-oz")
    return set((staged + tracked + others).split("\0")) - {""}


def save(root, dest, base, files):
    changed = paths(root)
    require(changed and changed == set(files) and len(changed) == len(files),
            "Name every changed file exactly once after --. Inspect the snapshot before saving.")
    require(all(p.startswith("projects/") or p in ("index.md", "archive.md") for p in files),
            "Only project files and the two registries can be published")
    git(root, "add", "-A", "--", *files)
    tree = git(root, "write-tree")
    check_tree(root, tree)
    actual = git(root, "diff", "--no-renames", "--name-only", "-z", base, tree, "--")
    require(set(actual.split("\0")) - {""} == changed, "Staged files differ from reviewed files")
    require(not git(root, "diff", "--name-only", "-z", "--")
            and not git(root, "ls-files", "-oz"), "Snapshot changed during staging")
    # Keep the original worktree intact through a rejection, timeout or conflict.
    # A retry can prove that an earlier push succeeded even if its reply was lost.
    receipt = root / ".git/hub-pending.json"
    pending = json.loads(receipt.read_text()) if receipt.exists() else {}
    message = "Update todo hub"
    edit = git(root, "commit-tree", tree, "-p", base, "-m", message)
    url, ref = dest["url"], dest["ref"]
    for _ in range(3):
        git(root, "fetch", "--no-tags", url, ref)
        tip = git(root, "rev-parse", "FETCH_HEAD")
        if pending and git(root, "merge-base", "--is-ancestor", pending["commit"], tip,
                           check=False).returncode == 0:
            require(pending["tree"] == tree, "Earlier save landed. Reopen before further edits.")
            return pending["commit"], tree
        require(git(root, "merge-base", "--is-ancestor", base, tip, check=False).returncode == 0,
                "Remote history changed. Reopen and reconcile.")
        commit = edit
        if tip != base:
            merged = git(root, "merge-tree", "--write-tree", tip, edit, check=False)
            require(merged.returncode == 0, "Concurrent update or merge failure. Reopen and reconcile.")
            combined = merged.stdout.splitlines()[0]
            check_tree(root, combined)
            delta = git(root, "diff", "--no-renames", "--name-only", "-z", tip, combined, "--")
            require((set(delta.split("\0")) - {""}) <= changed,
                    "Concurrent rename changed the publication scope. Reopen and reconcile.")
            if combined == git(root, "rev-parse", tip + "^{tree}"):
                return tip, tree
            commit = git(root, "commit-tree", combined, "-p", tip, "-m", message)
        pending = {"commit": commit, "tree": tree}
        receipt.write_text(json.dumps(pending))
        # The candidate is always a direct child of tip. Compare-and-swap
        # also prevents resurrecting a branch deleted between fetch and push.
        pushed = git(root, "push", "--force-with-lease=" + ref + ":" + tip,
                     url, commit + ":" + ref, check=False)
        remote = git(root, "ls-remote", "--exit-code", url, ref).split()[0]
        if remote == commit:
            return commit, tree
        require(remote != tip, pushed.stderr.strip() or "Hub push unconfirmed")
    raise ValueError("Hub changed repeatedly. Retry save with the same snapshot.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("open")
    commands.add_parser("status")
    for name in ("save", "close"):
        command = commands.add_parser(name)
        command.add_argument("root", type=Path)
        if name == "save":
            command.add_argument("files", nargs="+")
    args = parser.parse_args()
    dest = destination()
    if args.action == "status":
        if dest:
            return {"mode": "remote", "url": dest["url"], "ref": dest["ref"]}
        return {"mode": "local"}
    if args.action == "open":
        return open_hub(dest)
    root = args.root
    base = snapshot(root, dest)
    if args.action == "close":
        require(not paths(root), "Unsaved files. Keep this snapshot for recovery.")
        result = {"closed": True}
    else:
        commit, tree = save(root, dest, base, args.files)
        require(git(root, "write-tree") == tree
                and not git(root, "diff", "--name-only", "-z", "--")
                and not git(root, "ls-files", "-oz"), "Remote saved, but further edits remain")
        result = {"saved": commit, "ref": dest["ref"]}
    shutil.rmtree(root)
    return result


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"todo-list: {exc}", file=sys.stderr)
        sys.exit(1)
