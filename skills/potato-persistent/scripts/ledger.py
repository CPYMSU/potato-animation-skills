"""Local coordinator ledger. Never executes jobs, spends money or calls Git."""
import argparse
from collections import Counter
import datetime
from graphlib import TopologicalSorter
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import sys
import tempfile

ROOT = Path(".orchestrator")
DB = ROOT / "state.sqlite"
ACTIVE = {"RUNNING", "VERIFYING"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", value)


def relative(name):
    require(text(name) and not any(c in name for c in r"\:*?[]"), "use literal relative paths")
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.parts and ".." not in p.parts, "unsafe path")
    resolved = Path(p).resolve()
    require(Path.cwd() in resolved.parents, "path outside workspace")
    return resolved.relative_to(Path.cwd()).as_posix()


def read_plan(filename):
    plan = json.loads(sys.stdin.read() if filename == "-" else Path(filename).read_text(encoding="utf-8"))
    require(isinstance(plan, dict) and text(plan.get("goal")), "missing goal")
    require(plan.get("level") in ("Design", "Development", "Integration", "Release"), "unknown level")
    for key, minimum in (("slots", 1), ("budget", 0)):
        require(type(plan.get(key)) is int and plan[key] >= minimum, "invalid " + key)
    tasks = plan.get("tasks")
    require(isinstance(tasks, dict) and tasks, "no mandatory tasks")
    for key, task in tasks.items():
        require(identifier(key) and key != "all" and isinstance(task, dict), "invalid task ID")
        require(text(task.get("module")) and text(task.get("accept")), key + " needs module and acceptance")
        require(type(task.get("weight")) is int and task["weight"] > 0, "invalid weight")
        require(type(task.get("priority", 0)) is int, "invalid priority")
        deps = task.get("depends")
        require(isinstance(deps, list) and all(identifier(d) and d in tasks for d in deps),
                key + " has missing dependencies")
        require(isinstance(task.get("writes"), list), key + " needs explicit write scope")
        task["writes"] = sorted({relative(p) for p in task["writes"]})
    order(tasks)  # Reject cycles before storing anything.
    return plan


def order(tasks):
    return list(TopologicalSorter({k: t["depends"] for k, t in tasks.items()}).static_order())


def overlap(left, right):
    for a in left:
        for b in right:
            x, y = PurePosixPath(a.casefold()), PurePosixPath(b.casefold())
            if x == y or x in y.parents or y in x.parents:
                return True
    return False


def refresh(s):
    rows = s["rows"]
    for key, spec in s["plan"]["tasks"].items():
        r = rows.setdefault(key, {"state": "PENDING", "failures": 0})
        if r["state"] in ("PENDING", "READY"):
            ready = all(rows.get(d, {}).get("state") == "PASSED" for d in spec["depends"])
            r["state"] = "READY" if ready else "PENDING"


def invalidate(s, roots, reason):
    tasks, rows = s["plan"]["tasks"], s["rows"]
    affected = set(roots)
    for k in order(tasks):
        if affected.intersection(tasks[k]["depends"]):
            affected.add(k)
    for k in affected:
        if k not in rows:
            continue
        r = rows[k]
        require(r["state"] not in ACTIVE, "stop and block affected worker first: " + k)
        if r["state"] not in ("PENDING", "READY", "PAUSED"):
            r.update(state="STALE", reason=reason)
    return sorted(affected)


def digest(name):
    p = Path(relative(name))
    require(p.is_file() and p.stat().st_size, "missing or empty file: " + name)
    require(p.resolve() != DB.resolve(), "ledger cannot verify itself")
    result = hashlib.sha256()
    with p.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(part)
    return result.hexdigest()


def drift(s, keys=None):
    changed, cache = {}, {}
    for k in s["rows"] if keys is None else keys:
        r = s["rows"][k]
        if r["state"] != "PASSED":
            continue
        for path, saved in r["hashes"].items():
            if path not in cache:
                try:
                    cache[path] = digest(path)
                except (OSError, ValueError):
                    cache[path] = None
            if cache[path] != saved:
                changed.setdefault(k, []).append(path)
    return changed


def check_gate(s):
    require(not s["stopped"], "dispatch paused")
    require(all(r["state"] == "PASSED" for r in s["rows"].values()), "unverified tasks remain")
    paid, held = costs(s)
    require(not held and paid <= s["plan"]["budget"], "check unresolved or excess charges")
    require(not drift(s), "evidence drift, run audit")


def costs(s):
    paid = sum(q.get("actual", 0) for q in s["requests"].values())
    held = sum(q["limit"] for q in s["requests"].values() if "actual" not in q)
    return paid, held


def pending(s, key):
    return any(q["task"] == key and "actual" not in q for q in s["requests"].values())


def ready_queue(s):
    tasks, rows = s["plan"]["tasks"], s["rows"]
    scores = {k: 0 for k in tasks}
    for k in reversed(order(tasks)):
        scores[k] += tasks[k]["weight"]
        for d in tasks[k]["depends"]:
            scores[d] = max(scores[d], scores[k])
    busy = [k for k, r in rows.items() if r["state"] in ACTIVE]
    if s["stopped"] or len(busy) >= s["plan"]["slots"]:
        return []
    return sorted((k for k, r in rows.items() if r["state"] == "READY" and not pending(s, k)
                   and not any(overlap(tasks[k]["writes"], tasks[b]["writes"]) for b in busy)),
                  key=lambda k: (-tasks[k].get("priority", 0), -scores[k], k))


def change(s, cmd, args):
    rows, plan, requests = s["rows"], s["plan"], s["requests"]
    tasks = plan["tasks"]
    if cmd == "note":
        s["last_note"] = args[0]
        return {}
    if cmd == "settle":
        key, actual, receipt = args
        require(key in requests and "actual" not in requests[key], "no open reservation")
        require(int(actual) >= 0, "negative charge")
        requests[key].update(actual=int(actual), receipt=receipt)
        return {}
    if cmd == "audit":
        changed = drift(s)
        return {"changed": changed, "affected": invalidate(s, changed, "evidence changed")}
    if cmd == "revise":
        new = read_plan(args[0])
        require(all(new[f] == plan[f] for f in ("level", "budget")), "use a new run for new authority")
        require(tasks.keys() <= new["tasks"].keys(), "cannot silently drop mandatory tasks")
        require(new["slots"] >= sum(r["state"] in ACTIVE for r in rows.values()), "too many active jobs")
        def content(t):
            return {k: v for k, v in t.items() if k not in ("priority", "weight", "module")}
        roots = [k for k, t in new["tasks"].items() if k not in tasks or content(t) != content(tasks[k])]
        s["plan"] = new
        s["revision"] += 1
        return {"plan": new, "affected": invalidate(s, roots, args[1])}

    k = args[0]
    if cmd in ("pause", "resume") and k == "all":
        s["stopped"] = cmd == "pause"
        for r in rows.values():
            if s["stopped"] and r["state"] in ACTIVE:
                r.update(state="PAUSED", reason=args[1], global_pause=True)
                r.pop("owner")
            elif not s["stopped"] and r.pop("global_pause", False):
                r.update(state="PENDING")
        return {}
    require(k in rows, "unknown task")
    r = rows[k]
    state = r["state"]
    if cmd == "invalidate":
        s["revision"] += 1
        return {"affected": invalidate(s, [k], args[1])}
    if cmd == "start":
        require(k in ready_queue(s), "unavailable: dependency, slot, lock, stop or open request")
        require(not any(row.get("owner") == args[1] for row in rows.values()), "owner busy")
        r.update(state="RUNNING", owner=args[1])
        r.pop("reason", None)
        r.pop("hashes", None)
    elif cmd == "reserve":
        _, key, limit = args
        require(state == "RUNNING" and not pending(s, k), "check task and pending requests")
        require(identifier(key) and key not in requests, "duplicate or invalid idempotency key")
        require(0 < int(limit) <= plan["budget"] - sum(costs(s)), "unapproved or excessive cost")
        requests[key] = {"task": k, "limit": int(limit)}
    elif cmd == "verify":
        require(state == "RUNNING" and not pending(s, k), "not running or request unresolved")
        r["state"] = "VERIFYING"
    elif cmd == "pass":
        require(state == "VERIFYING", "verify the task first")
        # Check direct inputs per task. The final gate rechecks the entire graph.
        require(not drift(s, tasks[k]["depends"]), "upstream evidence drift, run audit")
        r["hashes"] = {name: digest(name) for name in args[1:]}
        r.update(state="PASSED", revision=s["revision"])
        r.pop("owner")
        return {"hashes": r["hashes"]}
    elif cmd in ("fail", "block", "pause"):
        require(state in ACTIVE or (cmd != "fail" and state in ("PENDING", "READY")), "invalid transition")
        r.update(state={"fail": "FAILED", "pause": "PAUSED", "block": "BLOCKED"}[cmd], reason=args[1])
        r.pop("owner", None)
        if cmd == "fail":
            r["failures"] += 1
    elif cmd in ("resume", "diagnose"):
        require(state in ("PAUSED", "BLOCKED", "FAILED", "STALE") and not pending(s, k),
                "check state and resolve outstanding requests first")
        require(r["failures"] < 3 or cmd == "diagnose", "diagnose repeated failure before retry")
        if cmd == "diagnose":
            r["failures"] = 0
        r.update(state="PENDING", reason=args[1])
        r.pop("global_pause", None)
    return {}


def report(s, brief=False):
    rows, plan = s["rows"], s["plan"]
    paid, held = costs(s)
    counts = Counter(r["state"] for r in rows.values())
    modules = {}
    for k, task in plan["tasks"].items():
        pair = modules.setdefault(task["module"], [0, 0])
        pair[1] += task["weight"]
        if rows[k]["state"] == "PASSED":
            pair[0] += task["weight"]
    done, total = map(sum, zip(*modules.values()))
    lines = [f"# {s['run']} · r{s['revision']} · {plan['level']} · {s['updated']}", "",
             plan["goal"], "", f"已驗收權重 {done}/{total} ({100 * done / total:.1f}%)",
             f"席位 {counts['RUNNING'] + counts['VERIFYING']}/{plan['slots']}，"
             f"已付 {paid}，預留 {held}，上限 {plan['budget']}",
             "已停止派工" if s["stopped"] else "可派候選順序 " + (", ".join(ready_queue(s)[:10]) or "—"),
             " · ".join(f"{key} {counts[key]}" for key in sorted(counts)),
             "最近備註 " + s.get("last_note", "—"), "", "## 模組與任務", ""]
    lines.extend(f"- {name} {d}/{t}" for name, (d, t) in modules.items())
    lines.append("")
    for k, r in rows.items():
        if brief and r["state"] not in ACTIVE | {"FAILED", "BLOCKED", "PAUSED"}:
            continue
        spec = plan["tasks"][k]
        info = r.get("owner", r.get("reason", ""))
        lines.append(f"- {k} · {r['state']} · {spec['accept']} {info}")
        if r["state"] == "PASSED":
            lines.extend(f"  - `{path}` `{h}`" for path, h in r["hashes"].items())
    for key, q in s["requests"].items():
        if "actual" not in q:
            lines.append(f"- 待查原請求 {key} · {q['task']} · 預留 {q['limit']}")
    if paid + held > plan["budget"]:
        lines.append("**費用超限，停止支出並回報。**")
    lines.append("\n帳本快照。續作與交付前執行 audit 並核對實際成果。")
    return "\n".join(lines) + "\n"


def write_handoff(run, output):
    folder = ROOT / run
    require(not folder.is_symlink(), "invalid handoff directory")
    folder.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as f:
        f.write(output)
    os.replace(f.name, folder / "CODEX_HANDOFF.md")


# A single coordinator commits one event and one current snapshot together.
USAGE = {
    "check": "plan.json", "init": "plan.json", "status": "", "show": "", "history": "",
    "plan": "", "gate": "",
    "audit": "", "handoff": "", "note": "text", "revise": "plan.json reason",
    "start": "task owner", "verify": "task", "pass": "task evidence [files...]",
    "reserve": "task request-key limit", "settle": "request-key actual receipt",
    "invalidate": "task reason", "pause": "task|all reason", "resume": "task|all reason",
    "fail": "task reason", "block": "task reason", "diagnose": "task diagnosis",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter,
                                     epilog="\n".join(f"{k} {v}" for k, v in USAGE.items()))
    parser.add_argument("run")
    parser.add_argument("command", choices=USAGE)
    parser.add_argument("args", nargs="*")
    ns = parser.parse_args()
    run, cmd, args = ns.run, ns.command, ns.args
    require(identifier(run) and run != DB.name, "invalid run ID")
    ok = len(args) >= 2 if cmd == "pass" else len(args) == len(USAGE[cmd].split())
    require(ok and all(map(text, args)), cmd + " " + USAGE[cmd])
    if cmd == "check":
        plan = read_plan(args[0])
        print("OK", plan["level"], *order(plan["tasks"]))
        return
    require(not ROOT.is_symlink() and not DB.is_symlink(), "invalid ledger location")
    if cmd == "init":
        plan = read_plan(args[0])
        require(plan["level"] != "Design", "Design is read-only, use check")
        ROOT.mkdir(mode=0o700, exist_ok=True)
    require(cmd == "init" or DB.is_file(), "no ledger in this directory")
    read_only = cmd in ("status", "show", "history", "plan", "gate")
    with sqlite3.connect(DB.resolve().as_uri() + ("?mode=ro" if read_only else "?mode=rwc"), uri=True) as db:
        db.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
        if cmd == "init":
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS events (run TEXT, at TEXT, detail TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS reservations (key TEXT PRIMARY KEY, run TEXT)")
        row = db.execute("SELECT data FROM runs WHERE id=?", (run,)).fetchone()
        if cmd == "init":
            require(row is None, "run already exists")
            s = dict(run=run, revision=1, plan=plan, rows={}, requests={}, stopped=False)
            detail = {"plan": plan}
        else:
            require(row, "unknown run")
            s = json.loads(row[0])
            if cmd == "history":
                for at, data in db.execute("SELECT at,detail FROM events WHERE run=? ORDER BY rowid", (run,)):
                    print(at, data)
                return
            if cmd in ("show", "plan"):
                print(json.dumps(s["plan"] if cmd == "plan" else s, ensure_ascii=False, indent=2))
                return
            if cmd == "status":
                print(report(s, brief=True), end="")
                return
            if cmd == "gate":
                check_gate(s)
                print("OK: recorded tasks, file hashes and spending only")
                return
            detail = {} if cmd == "handoff" else change(s, cmd, args)
            if cmd == "reserve":
                db.execute("INSERT INTO reservations VALUES (?,?)", (args[1], run))
        refresh(s)
        if cmd != "handoff":
            s["updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            detail.update(command=cmd, args=args, revision=s["revision"])
            db.execute("INSERT INTO events VALUES (?,?,?)", (run, s["updated"], json.dumps(detail, ensure_ascii=False)))
            db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (run, json.dumps(s, ensure_ascii=False)))
        output = report(s)
    # The DB commit is durable even if handoff generation is interrupted.
    write_handoff(run, output)
    print(report(s, brief=True), end="")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error, OSError) as exc:
        sys.exit(f"ledger: {exc}")
