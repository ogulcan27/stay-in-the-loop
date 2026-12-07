"""Work Session Log (templates/WORK_SESSION_LOG_TEMPLATE.md) and learner-message verification.

The log is evidence and recovery data. It never assigns understanding status.
"""
import json
import os
import re
from pathlib import Path

SESSIONS = "docs/learning/sessions"
LIFECYCLE = {"ACTIVATED", "RESUMED", "DEACTIVATED"}
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\bAKIA[0-9A-Z]{16}\b|\bsk-[A-Za-z0-9_\-]{20,}|"
                    r"\b(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*\S{6,}", re.I)
MAX_TEXT = 2000


def log_path(root, ws):
    return Path(root) / SESSIONS / ws / "WORK_SESSION_LOG.md"


def rel_log(ws):
    return f"{SESSIONS}/{ws}/WORK_SESSION_LOG.md"


def event_types(skill: Path):
    t = (skill / "templates" / "WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    body = t.split("## Event types", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^\| `([A-Z_]+)` \|", body, re.M)


def header(text):
    head = text.split("## Events", 1)[0]
    return dict(re.findall(r"^([a-z_]+): (.*)$", head, re.M))


def events(text):
    """Parsed events: dicts with id, at, type, fields and quote (verbatim lines)."""
    out = []
    for block in text.split("\n### ")[1:]:
        lines = block.split("\n")
        eid, at, typ = [p.strip() for p in lines[0].split("·")]
        ev = {"id": eid, "at": at, "type": typ, "quote": []}
        for l in lines[1:]:
            if l.startswith("> "):
                ev["quote"].append(l[2:])
            elif l == ">":
                ev["quote"].append("")
            elif re.match(r"^[a-z_]+: ", l):
                k, v = l.split(": ", 1)
                ev[k] = v
        ev["quote"] = "\n".join(ev["quote"])
        out.append(ev)
    return out


def status(text):
    """Lifecycle status: (ACTIVE|CLOSED, bound claude session)."""
    life = [e for e in events(text) if e["type"] in LIFECYCLE]
    last = life[-1] if life else None
    if not last or last["type"] == "DEACTIVATED":
        return "CLOSED", None
    return "ACTIVE", last.get("claude_session")


def check_text(value):
    if SECRET.search(value):
        raise ValueError("text looks like a credential or secret; record a reference instead")
    if len(value) > MAX_TEXT:
        raise ValueError(f"text longer than {MAX_TEXT} characters; record a file or artifact reference instead")


def render_event(eid, at, typ, fields, quote=None):
    out = [f"", f"### {eid} · {at} · {typ}"]
    for k, v in fields.items():
        if v not in (None, ""):
            check_text(str(v))
            out.append(f"{k}: {re.sub(r'\s+', ' ', str(v)).strip()}")
    if quote is not None:
        check_text(quote)
        out.append("quote:")
        out += ["> " + l if l else ">" for l in quote.split("\n")]
    return "\n".join(out) + "\n"


def append(text, at, typ, fields, quote=None):
    """Return (new_text, event_id)."""
    n = len(events(text)) + 1
    eid = f"E-{n:04d}"
    return text.rstrip("\n") + "\n" + render_event(eid, at, typ, fields, quote), eid


# --- learner message verification ----------------------------------------------

def transcript_path(claude_session):
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    found = sorted(base.glob(f"*/{claude_session}.jsonl")) if base.exists() else []
    return found[0] if found else None


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def messages(path):
    """(learner messages [(timestamp, text)], assistant texts) from a Claude Code transcript."""
    learner, assistant = [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        m = d.get("message") or {}
        c = m.get("content")
        if d.get("type") == "user" and not d.get("isMeta") and not d.get("isCompactSummary"):
            if isinstance(c, list):
                if any(x.get("type") == "tool_result" for x in c):
                    continue
                c = "\n".join(x.get("text", "") for x in c if x.get("type") == "text")
            if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
                learner.append((d.get("timestamp", ""), c))
        elif d.get("type") == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":
            # a message the user sent while Claude was working; timestamp = when the user sent it
            p = d["attachment"].get("prompt")
            if isinstance(p, str) and p.strip():
                learner.append((d.get("timestamp", ""), p))
        elif d.get("type") == "assistant" and isinstance(c, list):
            assistant += [x.get("text", "") for x in c if x.get("type") == "text"]
    return learner, assistant


def learner_message(claude_session, quote, after, strict=False):
    """(timestamp, full text) of the first learner message containing quote, sent at or after `after`
    (strictly after when strict). Raises ValueError."""
    path = transcript_path(claude_session)
    if path is None:
        raise ValueError("session transcript not found: learner evidence cannot be verified, so it is not credited")
    q = _norm(quote)
    learner, _ = messages(path)
    hit = [(ts, text) for ts, text in learner
           if q and q in _norm(text) and (ts[:19] > after[:19] if strict else ts[:19] >= after[:19])]
    if not hit:
        raise ValueError("quote is not in a learner message of this session sent after the question")
    return hit[0]


def learner_messages_since(claude_session, since):
    """[(timestamp, text)] of learner messages sent at or after `since`. Raises ValueError without a transcript."""
    path = transcript_path(claude_session)
    if path is None:
        raise ValueError("session transcript not found")
    return [(ts, text) for ts, text in messages(path)[0] if ts[:19] >= since[:19]]


def verify_learner(claude_session, quote, after):
    """Timestamp of the learner message that contains quote, sent at or after `after`. Raises ValueError."""
    return learner_message(claude_session, quote, after)[0]


def copied_from_assistant(claude_session, quote, minimum=40):
    """True if a long quote appears verbatim in an assistant message (copied answer)."""
    path = transcript_path(claude_session)
    q = _norm(quote)
    return bool(path) and len(q) >= minimum and any(q in _norm(t) for t in messages(path)[1])
