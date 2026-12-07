"""I-1 learning-state contract: rules parsed from the skill templates, line-preserving table edits, candidate checks.

Authorities: state/UNDERSTANDING_LOG.md (attempts, derived status), state/LEARNING_QUEUE.md §B (debt).
Checks mirror 07 P-29, P-30, P-31 and the UA branch of P-12. Legacy LE- rows are never rewritten.
"""
import re
from pathlib import Path

UALOG = "docs/learning/state/UNDERSTANDING_LOG.md"
QUEUE = "docs/learning/state/LEARNING_QUEUE.md"
UA_HEAD, DEBT_HEAD = "## Attempts", "## B. Knowledge Debt"


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def clean(value):
    """One table cell: no pipe, no newline."""
    return re.sub(r"\s+", " ", str(value).replace("|", "/")).strip() or "-"


def section_lines(lines, heading):
    """(start, end) line indexes of a '## ' section body."""
    start = next(i for i, l in enumerate(lines) if l.strip() == heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, end


def table(text, heading, first_col):
    """Rows of the first table under heading whose header starts with first_col: [(line_index, cells)], header, last index."""
    lines = text.split("\n")
    s, e = section_lines(lines, heading)
    i = next(i for i in range(s, e) if lines[i].startswith("| " + first_col + " |"))
    header, rows, j = cells(lines[i]), [], i + 2
    while j < e and lines[j].startswith("|"):
        rows.append((j, dict(zip(header, cells(lines[j])))))
        j += 1
    return rows, header, j - 1


def render(header, row):
    return "| " + " | ".join(clean(row.get(c, "-")) for c in header) + " |"


def append_row(text, heading, first_col, row):
    _, header, last = table(text, heading, first_col)
    lines = text.split("\n")
    lines.insert(last + 1, render(header, row))
    return "\n".join(lines)


def replace_row(text, index, header, row):
    lines = text.split("\n")
    lines[index] = render(header, row)
    return "\n".join(lines)


def norm(concept):
    return re.sub(r"[\s_\-]+", " ", concept).strip().casefold()


IDENT = re.compile(r"^(Concept ID|Canonical Name|Aliases|Status|Project Appearances):\s*(.*?)\s*$", re.M)


def ids_in(value):
    return [v.strip() for v in re.split(r"[;,]", value or "") if v.strip() and v.strip() != "-"]


def identities(root):
    """Concept identities known to the project (06 §7, §12, §18.1): {concept_id: {name, aliases, status, appearances}}.

    Source: docs/learning/concepts/*.md (Concept Home Identity or pointer). The personal registry, when configured and
    readable, wins for name, aliases and status. No second registry is kept.
    """
    out = {}
    cfg = Path(root) / "docs/learning/state/LEARNING_CONFIG.md"
    cfg = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
    pid = re.search(r"^project_id:\s*(\S+)", cfg, re.M)
    for p in sorted((Path(root) / "docs/learning/concepts").glob("CH-*.md")):
        text = p.read_text(encoding="utf-8")
        f = dict(IDENT.findall(text))
        seen = ids_in(f.get("Project Appearances"))  # pointer line
        if "## Project Appearances" in text:  # Concept Home table, rows of this project
            seen += [r["event_id"] for _, r in table(text, "## Project Appearances", "project_id")[0]
                     if pid and r["project_id"] == pid.group(1)]
        out[f.get("Concept ID") or p.stem] = {"name": f.get("Canonical Name", ""), "aliases": ids_in(f.get("Aliases")),
                                              "status": f.get("Status", "ACTIVE"), "appearances": seen}
    m = re.search(r"^personal_library_path:\s*(.+?)\s*$", cfg, re.M)
    reg = Path(m.group(1)) / "registry/CONCEPT_REGISTRY.md" if m and m.group(1) != "UNCONFIGURED" else None
    if reg and reg.exists():
        for _, r in table(reg.read_text(encoding="utf-8"), "## Concepts", "Concept ID")[0]:
            i = out.setdefault(r["Concept ID"], {"appearances": []})
            i.update(name=r["Canonical Name"], aliases=ids_in(r["Aliases"]), status=r["Status"])
    return out


def identity_error(concept, idents):
    """07 P-05 / P-06 for the concept name a learning record would use; None if it resolves safely."""
    active = {k: v for k, v in idents.items() if v["status"] != "MERGED"}
    same = sorted(k for k, v in active.items() if norm(v["name"]) == norm(concept))
    if len(same) > 1:
        return f"P-05 AMBIGUOUS concept identity: '{concept}' is the Canonical Name of {same}; the user resolves it first"
    alias = sorted(k for k, v in active.items() if norm(concept) in map(norm, v["aliases"]) and norm(v["name"]) != norm(concept))
    if alias:
        return f"P-06 '{concept}' is an alias of {alias}; use the Canonical Name"
    return None


def event_concepts(root, debts, event_id):
    """Concept names an existing historical LE- event is linked to by authoritative records (queue §B, concept identity, graph)."""
    names = {d["concept"] for d in debts if d.get("originating_event_id") == event_id}
    names |= {v["name"] for v in identities(root).values() if v["status"] != "MERGED" and event_id in v["appearances"]}
    g = Path(root) / "docs/learning/maps/SEMANTIC_GRAPH.md"
    if g.exists():
        names |= {r["canonical_name"] for _, r in table(g.read_text(encoding="utf-8"), "## Nodes", "node_id")[0]
                  if event_id in ids_in(r.get("source_event_ids"))}
    return names


class Contract:
    """Rules from templates/UNDERSTANDING_LOG_TEMPLATE.md and templates/LEARNING_QUEUE_TEMPLATE.md."""

    def __init__(self, skill: Path):
        u = (skill / "templates" / "UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
        self.ua_template = u
        self.ua_cols = table(u, UA_HEAD, "attempt_id")[1]
        lines = u.split("\n")
        s, e = section_lines(lines, UA_HEAD)
        out = [l for l in lines[s:e] if l.startswith("| `outcome` |")][0]
        self.outcomes = re.findall(r"`([A-Z_]+)`", out.split("|")[2])
        s, e = section_lines(lines, "## Understanding status (derived)")
        self.status = {}
        for l in lines[s:e]:
            if l.startswith("| ") and not l.startswith("| Durum") and "`" in l:
                c = cells(l)
                key = re.findall(r"`([A-Z_]+)`", c[0])
                self.status[key[0] if key else None] = c[1].strip("`")
        s, e = section_lines(lines, "## Evidence")
        self.self_report = [w.casefold() for l in lines[s:e] if "beyan" in l for w in re.findall(r'"([^"]+)"', l)]
        q = (skill / "templates" / "LEARNING_QUEUE_TEMPLATE.md").read_text(encoding="utf-8")
        self.debt_cols = table(q, DEBT_HEAD, "debt_id")[1]

    def understanding(self, attempts, concept):
        rs = [a for a in attempts if a["concept"] == concept]
        done = [a for a in rs if a["answer_to"] != "-"]
        return self.status[done[-1]["outcome"] if done else ("PENDING" if rs else None)]

    def attempt_errors(self, attempts, debts):
        """07 P-29: structure and subject binding of the attempt rows."""
        bad, seen, kd = [], {}, {d["debt_id"]: d["concept"] for d in debts}
        for a in attempts:
            q = seen.get(a["answer_to"])
            if a["attempt_id"] in seen or a["outcome"] not in self.outcomes:
                bad.append(a["attempt_id"])
            elif a["subject_ref"].startswith("KD-") and kd.get(a["subject_ref"]) != a["concept"]:
                bad.append(a["attempt_id"])
            elif q and q["subject_ref"] != a["subject_ref"]:
                bad.append(a["attempt_id"])
            elif a["outcome"] == "PENDING" and a["answer_to"] != "-":
                bad.append(a["attempt_id"])
            elif a["outcome"] != "PENDING" and not (q and q["outcome"] == "PENDING" and q["concept"] == a["concept"]
                                                     and a["learner_evidence"] not in ("", "-")):
                bad.append(a["attempt_id"])
            seen[a["attempt_id"]] = a
        return bad

    def errors(self, attempts, debts, prev_debts):
        """Candidate state checks. Returns sorted list of failing codes."""
        f = set()
        if self.attempt_errors(attempts, debts):
            f.add("P-29")
        ua = {a["attempt_id"]: a for a in attempts}
        prev = {d["debt_id"]: d for d in prev_debts}
        for d in debts:
            if d["debt_status"] == "OPEN" and self.understanding(attempts, d["concept"]) == "UNDERSTOOD":
                f.add("P-30")
            ref = d.get("resolution_ref", "-")
            if d["debt_status"] == "RESOLVED" and ref.startswith("LE-"):
                p = prev.get(d["debt_id"])
                if not (p and p["debt_status"] == "RESOLVED" and p.get("resolution_ref") == ref):
                    f.add("P-31")
            elif d["debt_status"] == "RESOLVED":
                a = ua.get(ref)
                if not (a and a["outcome"] == "DEMONSTRATED" and a["concept"] == d["concept"] and a["subject_ref"] == d["debt_id"]):
                    f.add("P-12")
        return sorted(f)


class State:
    """Parsed authoritative learning state of one project (text kept for line-level edits)."""

    def __init__(self, root, contract):
        root = Path(root)
        self.c = contract
        q = root / QUEUE
        if not q.exists():
            raise FileNotFoundError(QUEUE)
        self.queue = q.read_text(encoding="utf-8")
        u = root / UALOG
        self.ualog = u.read_text(encoding="utf-8") if u.exists() else None
        self.reload()

    def reload(self):
        self.debt_rows, self.debt_header, _ = table(self.queue, DEBT_HEAD, "debt_id")
        self.debts = [r for _, r in self.debt_rows]
        self.attempts = [r for _, r in table(self.ualog, UA_HEAD, "attempt_id")[0]] if self.ualog else []

    def add_attempt(self, row):
        if self.ualog is None:
            self.ualog = self.c.ua_template
        self.ualog = append_row(self.ualog, UA_HEAD, "attempt_id", row)
        self.reload()

    def add_debt(self, row):
        self.queue = append_row(self.queue, DEBT_HEAD, "debt_id", row)
        self.reload()

    def set_debt(self, debt_id, **changes):
        idx, row = next((i, r) for i, r in self.debt_rows if r["debt_id"] == debt_id)
        self.queue = replace_row(self.queue, idx, self.debt_header, dict(row, **changes))
        self.reload()

    def known_concepts(self):
        return {d["concept"] for d in self.debts} | {a["concept"] for a in self.attempts}
