"""Crash-safe file transactions for docs/learning/ (references/amml/WORK_MODE.md §9).

One transaction = a set of full post-images. Order:
LOCK -> JOURNAL (pre/post sha + post text) -> REPLACE each file -> DELETE JOURNAL -> UNLOCK.
Recovery rolls a surviving journal forward. The journal is never a learning authority:
it holds one pending, already validated write and is deleted after it.
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

LOCK_DIR = "docs/learning/state/.sitl-write-lock"
JOURNAL = "docs/learning/state/.sitl-journal.json"


class Blocked(Exception):
    """A write that must not happen. The message is shown to the user."""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_ms():
    """UTC time with milliseconds, comparable with transcript timestamps (CLS-27 lesson plan anchor)."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def sha(text):
    return None if text is None else hashlib.sha256(text.encode("utf-8")).hexdigest()


def fault(point):
    """Deterministic abrupt termination for interruption tests (SITL_FAULT=<point>)."""
    if os.environ.get("SITL_FAULT") == point:
        os._exit(97)


def read(root, rel):
    p = Path(root) / rel
    return p.read_text(encoding="utf-8") if p.exists() else None


def replace_file(path, text):
    """Write text to path through a temp file, fsync and os.replace (atomic per file)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".sitl-tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class Lock:
    """Exclusive project write lock (same model as 06 §22.1, project scope)."""

    def __init__(self, root, op):
        self.dir, self.op = Path(root) / LOCK_DIR, op

    def __enter__(self):
        try:
            self.dir.mkdir(parents=True)
        except FileExistsError:
            info = (self.dir / "LOCK.md").read_text(encoding="utf-8") if (self.dir / "LOCK.md").exists() else "-"
            pending = (self.dir.parent / Path(JOURNAL).name).exists()
            raise Blocked(f"write lock held: {info.strip()}."
                          + (" An interrupted transaction is pending." if pending else "")
                          + " If no writer is running, the user decides: recover --break-lock (completes any pending transaction).")
        (self.dir / "LOCK.md").write_text(f"pid: {os.getpid()} | created_at: {now()} | operation: {self.op}\n", encoding="utf-8")
        return self

    def __exit__(self, *exc):
        (self.dir / "LOCK.md").unlink(missing_ok=True)
        self.dir.rmdir()


def commit(root, writes, op):
    """Journal and apply {rel_path: text}. Caller holds the lock and has validated the candidate."""
    root = Path(root)
    writes = {k: v for k, v in writes.items() if read(root, k) != v}
    if not writes:
        return []
    entries = [{"path": k, "pre_sha": sha(read(root, k)), "post_sha": sha(v), "post": v} for k, v in sorted(writes.items())]
    replace_file(root / JOURNAL, json.dumps({"op": op, "created_at": now(), "files": entries}, ensure_ascii=False))
    fault("after_journal")
    for i, e in enumerate(entries, 1):
        replace_file(root / e["path"], e["post"])
        fault(f"after_file_{i}")
    (root / JOURNAL).unlink()
    return sorted(writes)


def recover(root):
    """Roll a surviving journal forward. Returns a report dict. Raises Blocked on a conflict."""
    root = Path(root)
    for tmp in (root / "docs/learning").rglob("*.sitl-tmp") if (root / "docs/learning").exists() else []:
        tmp.unlink()
    j = root / JOURNAL
    if not j.exists():
        return {"journal": "none"}
    data = json.loads(j.read_text(encoding="utf-8"))
    applied = []
    for e in data["files"]:
        cur = sha(read(root, e["path"]))
        if cur == e["post_sha"]:
            continue
        if cur != e["pre_sha"]:
            raise Blocked(f"recovery conflict: {e['path']} changed outside the interrupted transaction ({data['op']}). "
                          "State is not marked valid. User review required.")
        replace_file(root / e["path"], e["post"])
        applied.append(e["path"])
    j.unlink()
    return {"journal": "rolled_forward", "op": data["op"], "applied": applied}
