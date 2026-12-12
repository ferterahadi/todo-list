"""Run with python3 tests/infographic-review-contract.py. No browser required."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "skills/todo-infographic/scripts/refresh-infographic.py"
STATE = re.compile(r'<script id="todo-infographic-refresh-state" type="application/json">(.*?)</script>')


def check(project):
    output = project / "artifacts/infographic.html"
    plan = project / "plan.md"
    tasks = project / "tasks.md"

    def run(command, fail=False):
        args = [sys.executable, "-B", str(HELPER), command, str(project)]
        if command != "verify":
            args.extend(["--date", "2026-12-12", "--status", "ready"])
        before = output.read_bytes() if output.exists() else None
        result = subprocess.run(args, text=True, capture_output=True)
        if fail:
            assert result.returncode == 2 and output.read_bytes() == before, result
            return
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    def state():
        return json.loads(STATE.search(output.read_text())[1])

    base = plan.read_text()
    source = tasks.read_text()
    assert run("review")["result"] == "written"
    html = output.read_text()
    assert run("inspect")["mode"] == "fresh"
    assert run("review")["result"] == "fresh"
    assert run("verify")["values"]["task-total"] == "10"
    assert len(state()["review"]["requirements"]) == 6
    assert len(state()["review"]["tasks"]) == 10
    assert state()["review"]["questions"][0]["about"] == "C1"

    tasks.write_text(source.replace("[ ] Add a token-bucket", "[x] Add a token-bucket"))
    run("verify", fail=True)
    assert run("inspect")["mode"] == "fast-refresh"
    run("apply")
    assert run("verify")["values"]["task-done"] == "1"
    assert all(r["result"] == "Pending" for r in state()["review"]["requirements"])

    checks = "\n## Requirement Checks\n| ID | Result | Evidence |\n|---|---|---|\n"
    tasks.write_text(source + checks + "| FR-01 | Passed | — |\n")
    run("apply", fail=True)
    tasks.write_text(source + checks + "| FR-01 | Passed | run-123 |\n")
    literal = r'Path C:\test\1 </script><img src=x onerror=alert(1)>'
    plan.write_text(base.replace("last_refill_ms", literal).replace(
        "## Trade-offs", "- **D4 — Fixture.** First test.\n\n## Trade-offs"))
    assert run("inspect")["mode"] == "fast-refresh"
    run("apply")
    run("verify")
    updated = output.read_text()
    assert STATE.sub("", updated) == STATE.sub("", html)
    assert literal not in updated and state()["review"]["contracts"][2]["name"] == literal
    assert state()["review"]["requirements"][0]["result"] == "Passed"
    assert state()["review"]["decisions"][-1]["id"] == "D4"

    for old, new in (("S1 | S2", "S1 | S99"), ("| C2 |", "| C1 |"), ("Q1 | C1", "Q1 | C99")):
        plan.write_text(base.replace(old, new))
        run("apply", fail=True)
    plan.write_text(base)
    tasks.write_text(source.replace("[FR-01]", "[FR-80]"))
    run("review", fail=True)
    tasks.write_text(source)
    output.write_text(updated.replace("<style>", "<style>body{opacity:0}"))
    run("review", fail=True)
    run("verify", fail=True)
    output.write_text("<html>Keep my custom page.</html>")
    run("review", fail=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(shutil.copytree(ROOT / "seed/projects/work/example-feature", Path(tmp) / "example-feature"))
    print("ok - technical review refresh contract")
