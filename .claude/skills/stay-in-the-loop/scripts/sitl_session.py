"""Work Session Log (templates/WORK_SESSION_LOG_TEMPLATE.md) and learner-message verification.

The log is evidence and recovery data. It never assigns understanding status.
"""
import json
import os
import re
from datetime import datetime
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


def when(ts):
    """Transcript or writer timestamp as an aware datetime (both are UTC ISO strings)."""
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


LEARNER_SOURCES = ("typed", "queued", "sdk")  # promptSource of a prompt the user sent; "system" = notifications


def _text(c):
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if x.get("type") == "text")


def _user_kind(d):
    """learner | interrupt | None for a transcript user entry (CLS-27: structure first, text rule only without promptSource)."""
    c = (d.get("message") or {}).get("content")
    if d.get("isMeta") or d.get("isCompactSummary") or (isinstance(c, list) and any(x.get("type") == "tool_result" for x in c)):
        return None
    text = _text(c)
    if "interruptedMessageId" in d or text.startswith("[Request interrupted"):
        return "interrupt"
    if "promptSource" in d:
        return "learner" if d["promptSource"] in LEARNER_SOURCES and text.strip() else None
    return "learner" if text.strip() and not text.lstrip().startswith("<") else None  # older Claude Code


def parse(path):
    """Ordered transcript items: resp (one per assistant message id), learner, interrupt.

    A learner item carries `sent` (when the user sent it) and `uuid` (its transcript entry). A queued prompt is stamped
    when it is dequeued; its send time is its enqueue record. A resp carries its id, its first and last entry times,
    texts, tool calls and stop reason.
    """
    out, by_id, enqueued = [], {}, {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        ts, c = d.get("timestamp", ""), (d.get("message") or {}).get("content")
        if d.get("type") == "queue-operation" and d.get("operation") == "enqueue":
            enqueued.setdefault(_norm(str(d.get("content"))), []).append(ts)
        elif d.get("type") == "assistant" and isinstance(c, list):
            mid = d["message"].get("id") or d.get("uuid")
            r = by_id.get(mid)
            if r is None:
                r = by_id[mid] = {"k": "resp", "id": mid, "first": ts, "ts": ts, "texts": [], "tools": 0, "stop": None}
                out.append(r)
            r["ts"], r["stop"] = ts, d["message"].get("stop_reason") or r["stop"]
            r["texts"] += [x.get("text", "") for x in c if x.get("type") == "text"]
            r["tools"] += sum(x.get("type") == "tool_use" for x in c)
        elif d.get("type") == "user":
            kind = _user_kind(d)
            if kind == "interrupt":
                out.append({"k": "interrupt", "ts": ts})
            elif kind:
                text = _text(c)
                sent = (enqueued.get(_norm(text)) or [ts]).pop(0) if d.get("promptSource") == "queued" else ts
                out.append({"k": "learner", "ts": ts, "sent": sent, "text": text, "uuid": d.get("uuid") or ts})
        elif d.get("type") == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":
            p = d["attachment"].get("prompt")  # sent while Claude was working; entry time = send time
            if isinstance(p, str) and p.strip():
                out.append({"k": "learner", "ts": ts, "sent": ts, "text": p, "uuid": d.get("uuid") or ts})
    return out


def messages(path):
    """(learner messages [(send time, text)], assistant texts) from a Claude Code transcript."""
    items = parse(path)
    return ([(i["sent"], i["text"]) for i in items if i["k"] == "learner"],
            [t for i in items if i["k"] == "resp" for t in i["texts"]])


def items_of(claude_session):
    """Parsed transcript of a Claude session. Raises ValueError without a transcript."""
    path = transcript_path(claude_session)
    if path is None:
        raise ValueError("session transcript not found: learner evidence cannot be verified, so it is not credited")
    return parse(path)


def find_learner(items, quote, after, strict=False, exact=False):
    """First learner item containing quote sent at or after `after` (strictly after when strict). Raises ValueError.

    exact: compare full timestamps (a delivery anchor); else seconds, as for records written before CLS-27.
    """
    q = _norm(quote)
    late = (lambda s: when(s) > when(after) if strict else when(s) >= when(after)) if exact else \
        (lambda s: s[:19] > after[:19] if strict else s[:19] >= after[:19])
    hit = [i for i in items if i["k"] == "learner" and q and q in _norm(i["text"]) and late(i["sent"])]
    if not hit:
        raise ValueError("quote is not in a learner message of this session sent after the question")
    return hit[0]


def learner_message(claude_session, quote, after, strict=False):
    """(send time, full text) of the first learner message containing quote, sent at or after `after`. Raises ValueError."""
    i = find_learner(items_of(claude_session), quote, after, strict)
    return i["sent"], i["text"]


def delivery(items, planned_at, question, lesson=True, evidence=None):
    """Rule T (CLS-27): (reason, response, reply). reason OK, or why the planned lesson is not delivered.

    The first assistant response that starts after the plan ended the turn (end_turn, no tool call), contains the
    question verbatim with lesson text before it, a lesson contains its planned evidence excerpt verbatim (whitespace
    normalized) in that text before the question, and the next item is a learner message sent after it was complete.
    Evidence that this text completed the turn and the learner wrote afterwards; not proof that it was read or understood.
    """
    i = next((n for n, r in enumerate(items) if r["k"] == "resp" and when(r["first"]) > when(planned_at)), None)
    if i is None:
        return "NOT_SENT", None, None
    r, q = items[i], _norm(question or "")
    text = _norm("\n".join(r["texts"]))
    if r["tools"] or r["stop"] != "end_turn":
        return "TURN_DID_NOT_END_WITH_IT", r, None
    if q and q not in text:
        return "QUESTION_NOT_IN_IT", r, None
    before = text.split(q)[0].strip() if q else text
    if lesson and not before:
        return "NO_LESSON_BEFORE_QUESTION", r, None
    if lesson and not _norm(evidence or ""):
        return "NO_DELIVERY_EVIDENCE", r, None
    if lesson and _norm(evidence) not in before:
        return "EVIDENCE_NOT_IN_LESSON", r, None
    nxt = items[i + 1] if i + 1 < len(items) else None
    if nxt is None:
        return "NO_LEARNER_MESSAGE_YET", r, None
    if nxt["k"] != "learner":
        return "NOT_FOLLOWED_BY_A_LEARNER_MESSAGE", r, None
    if when(nxt["sent"]) < when(r["ts"]):
        return "MESSAGE_SENT_BEFORE_IT_WAS_COMPLETE", r, None
    return "OK", r, nxt


def learner_messages_since(claude_session, since):
    """[(timestamp, text)] of learner messages sent at or after `since`. Raises ValueError without a transcript."""
    path = transcript_path(claude_session)
    if path is None:
        raise ValueError("session transcript not found")
    return [(ts, text) for ts, text in messages(path)[0] if ts[:19] >= since[:19]]


def copied_from_assistant(claude_session, quote, minimum=40):
    """True if a long quote appears verbatim in an assistant message (copied answer)."""
    path = transcript_path(claude_session)
    q = _norm(quote)
    return bool(path) and len(q) >= minimum and any(q in _norm(t) for t in messages(path)[1])
