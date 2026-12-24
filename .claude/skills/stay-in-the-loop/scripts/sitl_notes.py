"""Adaptive Learning document (templates/ADAPTIVE_LEARNING_TEMPLATE.md).

Claude writes the teaching sections as a candidate file. This module validates provenance,
adds the derived status section and the revision history, and builds the final text.
It never reads or writes understanding or debt state except to derive the status section.
"""
import re
from pathlib import Path

from sitl_store import sha

DERIVED, REVISIONS = "## Learning status (derived)", "## Revisions"


class Policy:
    """Source labels and presentation strategies parsed from the template."""

    def __init__(self, skill: Path):
        t = (skill / "templates" / "ADAPTIVE_LEARNING_TEMPLATE.md").read_text(encoding="utf-8")
        self.template = t
        self.sources = re.findall(r"^\| `([A-Z_]+)` \|", t.split("## Source labels", 1)[1].split("\n## ", 1)[0], re.M)
        self.geometries = re.findall(r"^\| [^|]+ \| `([A-Z_]+)` \|", t.split("## Presentation", 1)[1].split("\n## ", 1)[0], re.M)


def words(text):
    """Lowercase word tokens; apostrophes kept inside words, punctuation dropped."""
    return re.findall(r"\w+(?:'\w+)*", text.replace("’", "'").replace("İ", "i").casefold())


class Approval:
    """Update-approval classes parsed from references/amml/ADAPTIVE_LEARNING_UPDATE.md §2."""

    def __init__(self, skill: Path):
        t = (skill / "references/amml/ADAPTIVE_LEARNING_UPDATE.md").read_text(encoding="utf-8")
        body = t.split("## 2. Activation", 1)[1].split("\n## ", 1)[0]
        self.kinds = {m.group(1): [tuple(words(p)) for p in re.findall(r'"([^"]+)"', m.group(2))]
                      for m in re.finditer(r"^\| `([A-Za-z]+)` \| ([^|]+) \|", body, re.M)}

    def classify(self, message, suggestion_open):
        """REFUSAL, EXPLICIT, CLOSEOUT, CONFIRM or AMBIGUOUS for the whole learner message."""
        filler = {w for p in self.kinds["Filler"] for w in p}
        toks = tuple(w for w in words(message) if w not in filler)
        if any(w in {r[0] for r in self.kinds["Refusal"]} for w in toks):
            return "REFUSAL"
        for e in self.kinds["Explicit"]:
            if toks == e:
                return "EXPLICIT"
            if toks[:len(e)] == e and toks[len(e):] in self.kinds["Closeout"]:
                return "CLOSEOUT"
        if toks in self.kinds["Confirm"] and suggestion_open:
            return "CONFIRM"
        return "AMBIGUOUS"


def sections(body):
    """[(heading, text)] of '## ' sections."""
    parts = re.split(r"^(## .+)$", body, flags=re.M)
    return [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]


def validate(policy, body, log_events, attempt_ids):
    """Errors of a candidate body (empty list = valid)."""
    errs, seen = [], set()
    ids = {e["id"] for e in log_events}
    if re.search(r"\bUNDERSTOOD\b|\bDEMONSTRATED\b", body):
        errs.append("status words are reserved for the derived section")
    if DERIVED in body or REVISIONS in body:
        errs.append("derived and revision sections are written by the writer")
    secs = sections(body)
    if not secs:
        errs.append("no '## ' section")
    for head, text in secs:
        if head in seen:
            errs.append(f"duplicate section: {head}")
        seen.add(head)
        m = re.search(r"^Source: ([A-Z_]+)(?: \(([^)]*)\))?$", text, re.M)
        if not m or m.group(1) not in policy.sources:
            errs.append(f"{head}: missing or invalid 'Source:' line")
            continue
        refs = re.findall(r"E-\d{4}", m.group(2) or "")
        if m.group(1) == "SESSION" and (not refs or any(r not in ids for r in refs)):
            errs.append(f"{head}: SESSION source needs existing session event refs")
        if m.group(1) == "SUPPLEMENTARY" and not (m.group(2) or "").strip():
            errs.append(f"{head}: SUPPLEMENTARY source needs its source in parentheses (project file, Concept Home or reference)")
        p = re.search(r"^Presentation: ([A-Z_]+)$", text, re.M)
        if p and p.group(1) not in policy.geometries:
            errs.append(f"{head}: unknown presentation {p.group(1)}")
    for ref in re.findall(r"\bUA-\d{8}-\d+\b", body):
        if ref not in attempt_ids:
            errs.append(f"unknown attempt {ref}")
    return errs


def derived_status(contract, state, concepts, links=None):
    rows = ["| concept | status | open debt |", "|---|---|---|"]
    for c in sorted(concepts):
        debt = ", ".join(d["debt_id"] for d in state.debts if d["concept"] == c and d["debt_status"] == "OPEN") or "-"
        rows.append(f"| {c} | {contract.understanding(state.attempts, c, links)} | {debt} |")
    return "\n".join(rows)


def compose(ws, project_id, body, status_table, revisions):
    head = (f"# Adaptive Learning — {ws}\n\n"
            f"> Role: DERIVED learning material. Not evidence of learning. Status comes only from "
            f"`state/UNDERSTANDING_LOG.md` and `state/LEARNING_QUEUE.md` §B.\n\n"
            f"session_id: {ws}\nproject_id: {project_id}\n\n")
    rev = ["| revision | at | approval | body_sha256 | change |", "|---|---|---|---|---|"] + \
          [f"| {r['revision']} | {r['at']} | {r['approval']} | {r['sha']} | {r.get('change') or 'BODY'} |" for r in revisions]
    return head + body.strip() + "\n\n" + DERIVED + "\n\n" + status_table + "\n\n" + REVISIONS + "\n\n" + "\n".join(rev) + "\n"


def body_of(text):
    """Teaching body of an existing document (between the header and the derived section)."""
    if not text:
        return None
    start = text.index("project_id:")
    start = text.index("\n", start) + 1
    return text[start:text.index(DERIVED)].strip()


def revisions_of(text):
    if not text:
        return []
    rows = text.split(REVISIONS, 1)[1].strip().split("\n")[2:]
    return [dict(zip(("revision", "at", "approval", "sha", "change"), [c.strip() for c in r.strip("|").split("|")])) for r in rows]


def derived_of(text):
    """Derived status table of an existing document."""
    return text.split(DERIVED, 1)[1].split(REVISIONS, 1)[0].strip() if text else None


def change_of(existing, body, status_table):
    """What an update changes: BODY, STATUS, BODY+STATUS, or None (no-op)."""
    parts = [] if same_body(existing, body) else ["BODY"]
    if existing and derived_of(existing) != status_table.strip():
        parts.append("STATUS")
    return "+".join(parts) or None


def session_concepts(log_events):
    return {e["concept"] for e in log_events if e.get("concept")}


def same_body(existing, body):
    return body_of(existing) is not None and sha(body_of(existing)) == sha(body.strip())
