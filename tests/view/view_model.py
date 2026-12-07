"""Reference model of 09_KNOWLEDGE_VIEW: one derived human-facing knowledge file per project.

Rules (authority rules table, structure order, marker grammar, HS mapping, status lines, KN parts and artifact mapping,
collapsed parts, retrieval plan, sync-only write scope, 07 §V checks) are parsed from the skill files.
Sources are the authoritative machine files of a temporary project (sync state + records, graph, ULA artifacts, queue §B).
Every source or view read goes through Reader.log so tests can assert what was (not) read.
"""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sync"))
import sync_model as sm  # noqa: E402

VIEW_F = "docs/learning/STAY_IN_THE_LOOP.md"
GRAPH_F = "docs/learning/maps/SEMANTIC_GRAPH.md"
QUEUE_F = "docs/learning/state/LEARNING_QUEUE.md"
TICK = re.compile(r"`([^`]+)`")
MARK = re.compile(r"^<!-- SITL:(INDEX|MODEL|JOURNEY|MAP|DEBT|HS:HS-[0-9a-f]{8}|KN:KN-[0-9a-f]{8}):(START|END)((?: [a-z]+=\S+)*) -->$")
HEAD_MARK = re.compile(r"^<!-- SITL:VIEW project_id=(\S+) -->$")
HEADING = re.compile(r"^(#{1,6}) (.*)$")
TITLE = "# Stay in the Loop — Project Knowledge"
NOTE = "> Derived human-facing view. Authority: `docs/learning/` state. Elle düzenleme. Rules: `09_KNOWLEDGE_VIEW`."
TERM =re.compile(r'^"(.+?)"\s*↔\s*(.+)$')
SYMBOL = re.compile(r"(?<![\w-])(?:[A-Z]{1,5}-[A-Z0-9]{1,6}|[A-Z]\([A-Za-z]\)|[B-HJ-Z])(?![\w(-])")


def undefined_symbols(human):
    """09 §5.2: project symbols whose first occurrence in the HUMAN layer has no plain meaning attached."""
    known, bad, fence = set(), [], False
    for line in human.splitlines():
        if line.startswith("```"):
            fence = not fence
            continue
        for m in SYMBOL.finditer(line):
            sym = m.group(0)
            if sym in known or (fence and len(sym) == 1):
                continue
            before, after = line[: m.start()], line[m.end():]
            inline = before.endswith("(") and after.startswith(")") and re.search(r"\w", before[:-1])
            dashed = before.endswith(" — ") and re.search(r"\w", before[:-3])
            if inline or dashed or re.match(r"\s*=\s*[a-zçğıöşü]", after):
                known.add(sym)
            elif sym not in bad:
                bad.append(sym)
    return bad


def cells(block):
    return [r for t in sm.tables(block) for r in t]


def slug(heading):
    """09 §3.2: GitHub heading slug."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors_of(text):
    """Every anchor the rendered file produces, in order: explicit <a id> and heading slugs (fence-aware)."""
    out, fence = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if fence:
            continue
        out += re.findall(r'<a id="([^"]+)"></a>', line)
        m = HEADING.match(line)
        if m:
            out.append(slug(m.group(2)))
    return out


def link_targets(text):
    return re.findall(r"\]\(#([^)]+)\)", text)


class Protocol:
    def __init__(self, skill: Path):
        p = (skill / "references" / "09_KNOWLEDGE_VIEW.md").read_text(encoding="utf-8")
        auth = sm.tables(sm.section(p, "## 1. Authority boundary"))
        self.rules = {r[0]: r[1] for r in auth[0]}
        self.path = self.rules["view_path"].strip("`")
        self.collapsed = [x.strip() for x in self.rules["collapsed"].split(";")]
        self.primary = [x.strip() for x in self.rules["primary"].split(";")]
        structure = sm.tables(sm.section(p, "## 3. Structure"))[0]
        self.order = [TICK.findall(r[1])[0] for r in structure]
        self.heading = {TICK.findall(r[1])[0]: TICK.findall(r[2])[0] for r in structure}
        self.model_heading = self.heading["MODEL"]
        self.anchor_rows = [(TICK.findall(r[0])[0], r[1].strip("`"), r[2]) for r in sm.tables(sm.section(p, "### 3.2 Anchors"))[0]]
        self.anchor = {target: a for a, target, src in self.anchor_rows if src == "heading"}
        hs = sm.tables(sm.section(p, "### 5.1 Parts"))
        self.hs_map = [(r[0].strip("`"), r[1], r[2]) for r in hs[0]]
        self.status_line = {TICK.findall(r[0])[0]: TICK.findall(r[1])[0] for r in hs[1]}
        self.model_map = [tuple(r) for r in sm.tables(sm.section(p, "### 5.3 Project in 60 Seconds"))[0]]
        part_rows = {r[0]: r for r in sm.tables(sm.section(p, "### 6.1 Parts"))[0]}
        self.parts = list(part_rows)
        self.orientation = ("In one sentence", TICK.findall(part_rows["In one sentence"][1])[0])
        self.rel_groups = [(TICK.findall(r[0])[0], TICK.findall(r[1])[0], "source" if "source = node" in r[1] else "target", TICK.findall(r[2])[0])
                           for r in sm.tables(sm.section(p, "### 6.4 Semantic Relationships"))[0]]
        rec = sm.section(p, "### 6.6 Recall")
        lines = {r[0]: (TICK.findall(r[1])[0], TICK.findall(r[2])[0]) for r in sm.tables(rec)[0]}
        self.recall_rule = {"relations": [x.strip() for x in self.rules["recall_relations"].split(";")], "evidence": self.rules["recall_evidence"],
                            "capsule": lines["capsule"], "used": lines["used"],
                            "side": re.search(r"^- Kaynak: (source|target) = bu node", rec, re.M).group(1),
                            "earlier": bool(re.search(r"^- Hedef KN section'ı olan node'dur ve §3 section sırasında bu section'dan önce durur", rec, re.M)),
                            "one_per_target": bool(re.search(r"^- Hedef başına en fazla bir capsule", rec, re.M)),
                            "edge_id_order": all(s in rec for s in ("`edge_id` sırasıyla birer `used` satırıdır",
                                                                     "Capsule'lar ilk edge'lerinin `edge_id` sırasıyla durur"))}
        ev = sm.section(p, "### 6.7 Source event references")
        er = {r[0]: TICK.findall(r[1])[0] for r in sm.tables(ev)[0]}
        self.event_ref = {"reference": re.compile(r"\b" + re.escape(er["reference"]).replace("<NN>", r"(\d+)") + r"\b", re.I),
                          "pass": re.compile(re.escape(er["pass"]).replace("<learning\\-pass\\-id>", "([^/]+)")),
                          "event_id": er["event_id"], "link": er["link"],
                          "single_owner": bool(re.search(r"^- Link yalnız tam bir owner node varsa", ev, re.M))}
        heading = lambda c: TICK.findall(c)[0].lstrip("# ") if "`" in c else None  # noqa: E731
        mapping = sm.tables(sm.section(p, "### 6.2 Artifact mapping"))
        self.artifact_map = {r[0]: {"LIGHT": heading(r[1]), "FULL": heading(r[2])} for r in mapping[0]}
        pattern = lambda c: (len(c) - len(c.lstrip("#")), re.compile(re.escape(c.lstrip("# ")).replace("…", ".+") + "$"))  # noqa: E731
        self.block_map = {r[0]: [pattern(c) for c in TICK.findall(r[1])] for r in mapping[1]}
        skip = re.search(r"^- Block'un (.+) paragrafları gösterilmez", sm.section(p, "### 6.2 Artifact mapping"), re.M)
        self.block_skip = [re.escape(w) for w in TICK.findall(skip.group(1))] if skip else []
        self.debt_structural = bool(re.search(r"^- `DEBT` structural top-level destination", sm.section(p, "## 3. Structure"), re.M))
        self.journey_structural = bool(re.search(r"^- `JOURNEY` structural top-level destination", sm.section(p, "## 3. Structure"), re.M))
        jr = {r[0]: TICK.findall(r[1]) for r in sm.tables(sm.section(p, "### 5.4 Project Journey"))[0]}
        rev = re.escape(jr["revision"][0]).replace("<parent>", "(.+)").replace("<n>", r"\d+")
        self.journey = {"statuses": jr["node"][:-1], "order": jr["node"][-1], "field": jr["adım"][0],
                        "revision": re.compile(f"^{rev}$"), "link": jr["link"][0]}
        self.plan = {TICK.findall(r[0])[0]: (TICK.findall(r[1]), TICK.findall(r[2]))
                     for r in sm.tables(sm.section(p, "## 9. Section-level retrieval"))[0]}
        self.reader_questions = [r[1] for r in sm.tables(sm.section(p, "### 13.1 Reader questions"))[0]]
        self.grammar = {TICK.findall(r[0])[0]: r for r in sm.tables(sm.section(p, "## 14. Visual grammar"))[0]}
        self.callout = {TICK.findall(r[3])[0]: re.search(r"\[!([A-Z]+)\]", r[1]).group(1) for r in self.grammar.values() if r[1].startswith("`> [!")}
        metrics = sm.tables(sm.section(p, "### 13.2 Metrics"))
        self.metrics = [r[0].strip("`") for r in metrics[0]]
        self.local_sources = [r[0].strip("`") for r in metrics[1]]
        self.domains = {r[0].strip("`"): TICK.findall(r[1]) for r in sm.tables(sm.section(p, "### 13.3 Navigation domains"))[0]}
        self.edge_classes = {r[0].strip("`"): TICK.findall(r[1]) for r in sm.tables(sm.section(p, "### 13.4 Navigation order and semantic dependency"))[0]}
        self.layers = {r[0]: (r[1], TICK.findall(r[2])) for r in sm.tables(sm.section(p, "### 13.5 Authority"))[0]}
        gm = sm.tables(sm.section(p, "### 7.1 Global map"))
        self.map_edges = [(r[0], TICK.findall(r[1])[0], TICK.findall(r[2])[0], TICK.findall(r[3])[0]) for r in gm[0]]
        self.map_lines = [TICK.findall(r[0])[0] for r in gm[1]]
        self.orphan = {TICK.findall(r[0])[0]: TICK.findall(r[2])[0] for r in sm.tables(sm.section(p, "### 7.3 Orphan concepts"))[0] if r[3] == "Evet"}
        self.l0_part = next(x for x in self.parts if x.startswith("L0 —"))
        self.where_part = self.parts[0]
        cb = (skill / "ula" / "CONTENT_BUILDER.md").read_text(encoding="utf-8").split("# 31. LOCAL MAP OUTPUT", 1)[1]
        self.block_map_prefix = re.search(r"^# (.+) — \[PARENT BLOCK\]$", cb, re.M).group(1)
        p08 = (skill / "references" / "08_HUMAN_SYNC_STATE.md").read_text(encoding="utf-8")
        row = {r[0].strip("`"): r[1] for r in sm.tables(sm.section(p08, "## 11. Sync-only run loop"))[0]}[Path(self.path).name]
        kinds = r"\b(HS|KN|MAP|DEBT|JOURNEY|MODEL|INDEX)\b"
        self.sync_only_kinds = ["HS", "KN", "MAP", "DEBT", "JOURNEY", "MODEL", "INDEX"] if row == "YES" else re.findall(kinds, row)
        s07 = sm.section((skill / "references" / "07_INTEGRITY_CHECKS.md").read_text(encoding="utf-8"), "## V. Knowledge View Integrity")
        self.checks = {r[0]: r[2] for r in sm.tables(s07)[0]}
        t = skill / "templates"
        tpl = (t / "KNOWLEDGE_VIEW_TEMPLATE.md").read_text(encoding="utf-8")
        hs_tpl = tpl.split(":START v=", 1)[1].split(":END", 1)[0]
        self.hs_sections = [h or b for h, b in re.findall(r"^(?:#### (.+)|\*\*(.+?:)\*\* )", hs_tpl, re.M) if b != "Status:"]
        model_tpl = tpl.split("<!-- SITL:MODEL:START -->", 1)[1].split("<!-- SITL:MODEL:END -->", 1)[0]
        self.model_sections = re.findall(r"^#### (.+)$", model_tpl, re.M)
        self.model_template_heading = re.search(r"^## (.+)$", model_tpl, re.M).group(0)
        g = (t / "SEMANTIC_GRAPH_TEMPLATE.md").read_text(encoding="utf-8")
        self.node_cols = sm.header(sm.section(g, "## Nodes"))
        self.edge_cols = sm.header(sm.section(g, "## Edges"))
        self.relation_types = next(TICK.findall(r[1]) for r in cells(sm.section(g, "## Field Reference")) if r[0] == "`relation_type`")
        self.debt_cols = sm.header(sm.section((t / "LEARNING_QUEUE_TEMPLATE.md").read_text(encoding="utf-8"), "## B. Knowledge Debt"))

    def int_rule(self, name):
        return int(self.rules[name])

    def href(self, heading):
        """'#anchor' of a fixed heading (09 §3.2)."""
        return "#" + self.anchor[heading]

    def home_link(self):
        return f"[↑ Project Home]({self.href(self.heading['INDEX'])})"


# --- authoritative sources ------------------------------------------------------------

def render_graph(P, version, nodes, edges):
    def table(cols, rows):
        return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows])
    return (f"# Semantic Graph\n\n## Metadata\n\n```yaml\nschema_version: 1\ngraph_version: {version}\nlast_updated: 2026-10-28\n```\n\n"
            f"## Nodes\n\n{table(P.node_cols, nodes)}\n\n## Edges\n\n{table(P.edge_cols, edges)}\n")


def parse_graph(P, text):
    if not text:
        return 0, [], []
    version = int(re.search(r"^graph_version: (\d+)$", text, re.M).group(1))
    nodes = [dict(zip(P.node_cols, r)) for r in sm.tables(sm.section(text, "## Nodes"))[0]]
    edges = [dict(zip(P.edge_cols, r)) for r in sm.tables(sm.section(text, "## Edges"))[0]]
    return version, nodes, edges


def render_queue(P, debts):
    rows = "\n".join("| " + " | ".join(d[c] for c in P.debt_cols) + " |" for d in debts)
    return ("# Learning Queue\n\n## A. Deferred Work Units\n\n## B. Knowledge Debt\n\n| " + " | ".join(P.debt_cols) + " |\n|"
            + "---|" * len(P.debt_cols) + "\n" + rows + "\n")


def parse_queue(P, text):
    return [dict(zip(P.debt_cols, r)) for r in sm.tables(sm.section(text, "## B. Knowledge Debt"))[0]] if text else []


def depth_list(v):
    return [] if v in ("-", "") else [x.strip() for x in v.split(";")]


# --- markdown helpers --------------------------------------------------------------------

def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def shift(text, delta):
    """Move every heading outside code fences down by delta levels (max 6)."""
    out, fence = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        m = None if fence else HEADING.match(line)
        out.append(f"{'#' * min(6, len(m.group(1)) + delta)} {m.group(2)}" if m else line)
    return "\n".join(out)


def parts_of(text, level):
    """Split a document into {heading: body} at the given heading level (fence-aware)."""
    out, cur, fence = {}, None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        m = None if fence else HEADING.match(line)
        if m and len(m.group(1)) <= level:
            cur = m.group(2).strip() if len(m.group(1)) == level else None
            if cur is not None:
                out[cur] = []
            continue
        if cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def callout(kind, body):
    """09 §14: a GitHub callout; every body line quoted, blank lines as '>'; text unchanged."""
    return "\n".join([f"> [!{kind}]"] + [f"> {l}" if l else ">" for l in body.splitlines()])


def short_part(part):
    """09 §6.5 short name: 'L2 — Mechanism' -> 'L2'; other parts keep their name."""
    level = re.match(r"(L\d) —", part)
    return level.group(1) if level else part


def primary_expansions(block, primary):
    """09 §15: <details> blocks that hold a primary part (summary or #### part heading inside the block)."""
    count, depth, hit = 0, 0, False
    for line in block.splitlines():
        if line == "<details>":
            hit = hit if depth else False
            depth += 1
            continue
        if line == "</details>":
            depth -= 1
            count += depth == 0 and hit
            continue
        m = re.fullmatch(r"<summary><strong>(.+)</strong></summary>|#### (.+)", line)
        hit |= bool(depth and m and short_part(m.group(1) or m.group(2)) in primary)
    return count


def step_id(work_unit_id):
    """02 §4 native step ID: after '#' for phase-doc, after ':' otherwise."""
    source, native = work_unit_id.split(":", 1)
    return native.split("#", 1)[1] if source == "phase-doc" and "#" in native else native


def mermaid_id(node_id):
    return node_id.replace("-", "_")


def label(P, node):
    name = node["canonical_name"].replace('"', "'")
    n = P.int_rule("map_label_max_chars")
    name = name if len(name) <= n else name[: n - 1] + "…"
    return f'{name}{" (DEBT)" if node["node_status"] == "DEBT" else ""} ({node["node_id"]})'


# --- reader ------------------------------------------------------------------------------

class Reader:
    def __init__(self):
        self.log = []

    def read(self, kind, key="-", lines=0):
        self.log.append((kind, key, lines))

    def kinds(self):
        return [k for k, _, _ in self.log]


class ViewBlocked(Exception):
    """str() is the check id or error; `where` is the 07 §V finding location."""

    def __init__(self, code, where="-"):
        super().__init__(code)
        self.where = where


# --- view engine ----------------------------------------------------------------------------

class View:
    """One active project root. Builds, patches, reads and checks docs/learning/STAY_IN_THE_LOOP.md."""

    def __init__(self, P, root: Path):
        self.P, self.root = P, root
        self.f = root / P.path

    def read_file(self, rel):
        f = self.root / rel
        return f.read_text(encoding="utf-8") if f.exists() else None

    # sources (state first; no lesson content)
    def sources(self):
        cfg = dict(sm.KV.findall(self.read_file(sm.CONFIG_F) or ""))
        st = self.read_file(sm.STATE_F)
        rows = []
        if st:
            cols = sm.header(sm.section(st, "## Work Units"))
            rows = [dict(zip(cols, r)) for r in sm.tables(sm.section(st, "## Work Units"))[0]]
            for r in rows:
                r["seq"] = int(r["seq"])
        gv, nodes, edges = parse_graph(self.P, self.read_file(GRAPH_F))
        return {"project_id": cfg.get("project_id", "UNCONFIGURED"), "rows": sorted(rows, key=lambda r: r["seq"]),
                "graph_version": gv, "nodes": nodes, "edges": edges, "debts": parse_queue(self.P, self.read_file(QUEUE_F))}

    # eligibility
    def hs_rows(self, S):
        return [r for r in S["rows"] if r["sync_status"] in self.P.status_line and r["record_id"] != "-"]

    def kn_nodes(self, S):
        return [n for n in S["nodes"] if n["node_status"] == "ACTIVE" and depth_list(n["available_depth"])]

    def has_content(self, S):
        return bool(self.hs_rows(S) or self.kn_nodes(S) or [d for d in S["debts"] if d["debt_status"] == "OPEN"])

    # --- renderers ---
    def terms(self, body):
        """09 §5.1: '"plain" ↔ Term' -> 'plain (Term)' or 'plain — Term(...)'; first key_terms_max shown, the rest in More Terms."""
        pairs, other = [], []
        for line in body.splitlines():
            m = TERM.match(line.strip())
            if m:
                term = m.group(2).strip()
                pairs.append(f"{m.group(1)} — {term}" if "(" in term else f"{m.group(1)} ({term})")
            elif line.strip() and not line.startswith("```") and line.strip() != "Yok.":
                other.append(line.strip())
        n = self.P.int_rule("key_terms_max")
        return " · ".join(pairs[:n]), "\n".join(f"- {x}" for x in pairs[n:] + other)

    def render_hs(self, S, row, rd):
        """09 §5: HUMAN parts open, TRACE parts in one collapsed block. Every record line appears once."""
        rd.read("RECORD", row["record_id"])
        sec = parts_of(self.read_file(f"{sm.SYNC}/records/{row['record_id']}.md"), 2)
        head = dict(sm.KV.findall(sec.get("Header", "")))
        rid = row["record_id"]
        key_terms, more = self.terms(sec.get("Technical Translation", ""))
        special = {"Anahtar kavramlar:": key_terms, "More Terms": more,
                   "Record:": f"`{rid}` v{head['record_version']} · `{head['work_unit_id']}` · `{head['checkpoint']}`"}
        keep = {self.P.hs_map[0][0], "Record:"}
        layers = {"HUMAN": [], "TRACE": []}
        for view, src, layer in self.P.hs_map:
            body = special[view] if view in special else shift(sec.get(src, "Yok."), 2).strip()
            if body in ("", "Yok.") and view not in keep:
                continue
            layers[layer].append(f"**{view}** {body}" if view.endswith(":") else f"#### {view}\n\n{body}")
        out = [f"<!-- SITL:HS:{rid}:START v={row['record_version']} -->", f'<a id="{rid.lower()}"></a>', f"### {row['label']}", "",
               f"**Status:** {self.P.status_line[row['sync_status']]}"]
        out += [x for p in layers["HUMAN"] for x in ("", p)]
        out += ["", "<details>", "<summary><strong>Technical Trace</strong></summary>"] + [x for p in layers["TRACE"] for x in ("", p)] + ["", "</details>"]
        return "\n".join(out + ["", self.P.home_link(), f"<!-- SITL:HS:{rid}:END -->"])

    def artifact_parts(self, node, rd):
        """Per part: body from the last COMPLETE source artifact that carries it (09 §6.2)."""
        found = {}
        for path in [p.strip() for p in node["source_artifacts"].split(";") if p.strip() not in ("", "-")]:
            rd.read("ARTIFACT", path)
            text = self.read_file(path) or ""
            mode = "FULL" if Path(path).name == "CONTENT.md" else "LIGHT"
            done = re.search(r"^(?:status|artifact_status): COMPLETE\b", text, re.M)
            if not done:
                continue
            level = 1 if mode == "FULL" else 2
            src = parts_of(text, level)
            if mode == "FULL" and self.P.artifact_map["L1 — Simple Mental Model"]["FULL"] not in src and self.blocks_of(src):
                found.update({part: (body, path) for part, body in self.block_parts(src).items() if body})
                continue
            for part, m in self.P.artifact_map.items():
                body = re.sub(r"\n*-{3,}\s*$", "", strip_comments(src.get(m[mode] or "\0", "")).strip())
                if body:
                    found[part] = (shift(body, 4 - level), path)
        return found

    def blocks_of(self, tops):
        """09 §6.2: {block heading: {level heading: body}} for `#` headings that carry `## L1 — …` – `## L4 — …`."""
        levels = [rx for part, pats in self.P.block_map.items() for d, rx in pats if d == 2]
        subs = {h: parts_of(b, 2) for h, b in tops.items()}
        return {h: s for h, s in subs.items() if any(rx.match(k) for k in s for rx in levels)}

    def block_parts(self, tops):
        """09 §6.2 block-structured Full CONTENT.md: level parts gathered per block under `##### <block heading>`."""
        skip = re.compile(rf"^(?:{'|'.join(self.P.block_skip)}).*(?:\n.+)*\n?", re.M) if self.P.block_skip else None
        clean = lambda b: re.sub(r"\n*-{3,}\s*$", "", (skip.sub("", strip_comments(b)) if skip else strip_comments(b)).strip())  # noqa: E731
        blocks, out = self.blocks_of(tops), {}
        for part, pats in self.P.block_map.items():
            chunks = []
            for i, (depth, rx) in enumerate(pats):
                if depth == 2:
                    std = self.P.artifact_map[part]["FULL"]
                    note = lambda k: "" if k == std else f"{k.split(' — ', 1)[1]}.\n\n"  # noqa: E731
                    chunks += [f"##### {h}\n\n{note(k)}{shift(clean(b), 3)}" for h, s in blocks.items() for k, b in s.items() if rx.match(k) and clean(b)]
                elif i == 0:
                    chunks += [shift(clean(b), 3) for h, b in tops.items() if rx.match(h) and clean(b)]
                else:
                    chunks += [f"##### {h}\n\n{shift(clean(b), 4)}" for h, b in tops.items() if rx.match(h) and clean(b)]
            out[part] = "\n\n".join(chunks)
        return out

    def chain(self, S, node):
        by = {n["node_id"]: n for n in S["nodes"]}
        out, cur, seen = [], node, set()
        while cur and cur["node_id"] not in seen:
            seen.add(cur["node_id"])
            out.insert(0, cur)
            cur = by.get(cur["parent_id"])
        return out

    def link(self, S, n):
        eligible = {x["node_id"] for x in self.kn_nodes(S)}
        tag = " (DEBT)" if n["node_status"] == "DEBT" else ""
        return f"[{n['canonical_name']}](#{n['node_id'].lower()}){tag}" if n["node_id"] in eligible else n["canonical_name"] + tag

    def children(self, S, node):
        return [n for n in S["nodes"] if n["parent_id"] == node["node_id"] and n["node_status"] != "SUPERSEDED"]

    def local_map(self, S, node):
        kids = self.children(S, node)
        if len(kids) < self.P.int_rule("local_map_min_children"):
            return None
        by = {n["node_id"]: n for n in S["nodes"]}
        lines = ["```mermaid", "flowchart LR", f'    {mermaid_id(node["node_id"])}["{label(self.P, node)}"]']
        lines += [f'    {mermaid_id(node["node_id"])} --> {mermaid_id(k["node_id"])}["{label(self.P, k)}"]' for k in kids]
        for e in S["edges"]:
            if e["source_node_id"] == node["node_id"] and e["relation_type"] not in ("PART_OF", "NEXT") and e["target_node_id"] in by:
                t = by[e["target_node_id"]]
                lines.append(f'    {mermaid_id(node["node_id"])} -- {e["relation_type"]} --> {mermaid_id(t["node_id"])}["{label(self.P, t)}"]')
        return "\n".join(lines + ["```"])

    def reading_order(self, S, node):
        """09 §6.3: Previous = incoming NAVIGATION (§13.4: NEXT) sources, Next = outgoing targets; SUPERSEDED hidden."""
        by = {n["node_id"]: n for n in S["nodes"]}
        ok = lambda i: i in by and by[i]["node_status"] != "SUPERSEDED"  # noqa: E731
        nav = [e for e in S["edges"] if e["relation_type"] in self.P.edge_classes["NAVIGATION"]]
        nid = node["node_id"]
        prev = [by[e["source_node_id"]] for e in nav if e["target_node_id"] == nid and ok(e["source_node_id"])]
        nxt = [by[e["target_node_id"]] for e in nav if e["source_node_id"] == nid and ok(e["target_node_id"])]
        return prev, nxt

    def navigation(self, S, node):
        """09 §6.3: breadcrumb (Home → Map → parent_id chain; the crumb before the node is the conceptual parent), reading order."""
        chain = self.chain(S, node)
        home = f"[Project Home]({self.P.href(self.P.heading['INDEX'])})"
        kmap = f"[Knowledge Map]({self.P.href(self.P.heading['MAP'])})"
        crumbs = [home, kmap] + [self.link(S, n) if n is not node else f"**{n['canonical_name']}**" for n in chain]
        out = [" → ".join(crumbs)]
        prev, nxt = self.reading_order(S, node)
        sides = [f"{side}: " + ", ".join(self.link(S, n) for n in ns) for side, ns in (("Previous", prev), ("Next", nxt)) if ns]
        if sides:
            out += ["", "Reading order — " + " · ".join(sides)]
        return "\n".join(out)

    def orientation(self, node):
        """09 §6.3: the graph short_meaning verbatim; None when empty or '-' (V-22 reports the gap)."""
        name, field = self.P.orientation
        return None if node[field].strip() in ("", "-") else f"**{name}:** {node[field]}"

    def relations(self, S, node):
        """09 §6.4: outgoing / incoming SEMANTIC edges, stored token and direction, edge_id order; NEXT and PART_OF never listed."""
        by = {n["node_id"]: n for n in S["nodes"]}
        live = lambda i: i in by and by[i]["node_status"] != "SUPERSEDED"  # noqa: E731
        nid, out = node["node_id"], ["#### Semantic Relationships"]
        for label, cls, side, tpl in self.P.rel_groups:
            other = "target" if side == "source" else "source"
            lines, seen = [], set()
            for e in S["edges"]:
                key = (e["source_node_id"], e["relation_type"], e["target_node_id"])
                if e["relation_type"] in self.P.edge_classes[cls] and e[f"{side}_node_id"] == nid and live(e[f"{other}_node_id"]) and key not in seen:
                    seen.add(key)
                    lines.append(tpl.replace("<node>", node["canonical_name"]).replace("<RELATION>", e["relation_type"])
                                 .replace(f"<{other}>", self.link(S, by[e[f"{other}_node_id"]])))
            if lines:
                out += ["", label, ""] + lines
        return "\n".join(out + (["", "Yok."] if len(out) == 1 else []))

    def recall_capsules(self, S, node):
        """09 §6.6: [(target, edges)] for earlier KN targets of qualifying edges, and the [(target, edges)] omitted for empty text (V-24)."""
        R, nid = self.P.recall_rule, node["node_id"]
        order = {n["node_id"]: i for i, n in enumerate(self.kn_nodes(S))}
        if nid not in order:
            return [], []
        by = {n["node_id"]: n for n in S["nodes"]}
        other = "target" if R["side"] == "source" else "source"
        groups, seen = {}, set()
        edges = sorted(S["edges"], key=lambda e: int(e["edge_id"].removeprefix("KE-"))) if R["edge_id_order"] else S["edges"]
        for e in edges:
            t, key = e[f"{other}_node_id"], (e["source_node_id"], e["relation_type"], e["target_node_id"])
            if (e[f"{R['side']}_node_id"] == nid and e["relation_type"] in R["relations"] and e["evidence_status"].startswith(R["evidence"])
                    and t in order and t != nid and (not R["earlier"] or order[t] < order[nid]) and key not in seen):
                seen.add(key)
                groups.setdefault(t if R["one_per_target"] else e["edge_id"], (by[t], []))[1].append(e)
        blank = lambda v: v.strip() in ("", "-")  # noqa: E731
        keep = [g for g in groups.values() if not blank(g[0][R["capsule"][0]]) and not any(blank(e[R["used"][0]]) for e in g[1])]
        return keep, [g for g in groups.values() if g not in keep]

    def recall(self, S, node):
        """09 §6.6 Recall part: per capsule the linked target and its short_meaning, one 'Used here' line per edge; None without capsules."""
        R = self.P.recall_rule
        keep = self.recall_capsules(S, node)[0]
        if not keep:
            return None
        out = []
        for t, es in keep:
            out.append(R["capsule"][1].replace("<target>", t["canonical_name"]).replace("kn-xxxxxxxx", t["node_id"].lower())
                       .replace("<short_meaning>", t[R["capsule"][0]]))
            out += [R["used"][1].replace("<meaning>", e[R["used"][0]]).replace("<RELATION>", e["relation_type"]) for e in es]
        body = "\n".join(out)
        return "#### Recall\n\n" + (callout(self.P.callout["Recall"], body) if "Recall" in self.P.callout else body)

    def event_links(self, S, body, path):
        """09 §6.7: (body with each `event NN` linked to its single owner's KN section, [(reference, outcome)]).
        Outcome LINKED, MISSING (no owner, no section or no pass in the path) or AMBIGUOUS; unlinked text is unchanged."""
        E = self.P.event_ref
        lp = E["pass"].search(path)
        eligible = {n["node_id"] for n in self.kn_nodes(S)}
        rx = re.compile(r"(?P<skip>(?s:(?P<fence>`{3,}|~{3,}).*?(?P=fence))"      # ``` or ~~~ fenced block
                        r"|(?P<tick>`+)[^\n]*?(?<!`)(?P=tick)(?!`)"                # code span, any backtick run
                        r"|(?:\A|(?<=\n\n))(?: {4}|\t)[^\n]*(?:\n(?: {4}|\t)[^\n]*)*"  # indented code block
                        r"|\[[^\]\n]*\]\([^)\n]*\))|" + E["reference"].pattern, re.I)
        seen = []

        def sub(m):
            if m.group("skip"):
                return m.group(0)
            eid = E["event_id"].replace("<learning-pass-id>", lp.group(1)).replace("<NN>", m.groups()[-1]) if lp else None
            owners = [n["node_id"] for n in S["nodes"] if eid and eid in [x.strip() for x in n["source_event_ids"].split(";")]]
            if len(owners) > 1 and E["single_owner"]:
                seen.append((m.group(0), "AMBIGUOUS"))
                return m.group(0)
            if not owners or owners[0] not in eligible:
                seen.append((m.group(0), "MISSING"))
                return m.group(0)
            seen.append((m.group(0), "LINKED"))
            return E["link"].replace("<reference>", m.group(0)).replace("kn-xxxxxxxx", owners[0].lower())

        return rx.sub(sub, body), seen

    def short_part(self, part):
        return short_part(part)

    def learning_path(self, shown):
        """09 §6.5: the shown learning parts in section order; collapsed parts marked."""
        items = [s + (" (collapsed)" if s in self.P.collapsed else "") for s in map(self.short_part, shown)]
        return "#### Learning Path\n\n" + (" → ".join(items) or "Yok.")

    def render_kn(self, S, node, rd):
        """09 §6: Concept Home View: navigation, orientation, local map, semantic relationships, recall, learning path, ULA parts."""
        by = {n["node_id"]: n for n in S["nodes"]}
        nid, depth = node["node_id"], depth_list(node["available_depth"])
        parts = self.artifact_parts(node, rd)
        out = [f"<!-- SITL:KN:{nid}:START depth={';'.join(depth)} -->", f'<a id="{nid.lower()}"></a>', f"### {nid} — {node['canonical_name']}",
               "", "#### Where am I?", "", self.navigation(S, node)]
        also = [by[e["target_node_id"]] for e in S["edges"] if e["source_node_id"] == nid and e["relation_type"] == "PART_OF" and e["target_node_id"] in by]
        if also:
            out += ["", "Also part of: " + ", ".join(self.link(S, n) for n in also)]
        orient = self.orientation(node)
        if orient:
            out += ["", orient]
        events = node["source_event_ids"].replace(" ", "")
        paths = sorted({p for _, p in parts.values()})
        out += ["", f"Learning depth: {' · '.join(depth)} · Source: `{events}`" + "".join(f" (`{p}`)" for p in paths)]
        lm = self.local_map(S, node)
        if lm:
            out += ["", lm]
        shown = [p for p in self.P.parts if p in parts and (self.short_part(p) == p or self.short_part(p) == "L0" or self.short_part(p) in depth)]
        rc = self.recall(S, node)
        out += ["", self.relations(S, node)] + (["", rc] if rc else []) + ["", self.learning_path(shown)]
        for part in shown:
            body = self.event_links(S, *parts[part])[0]
            if self.short_part(part) in self.P.collapsed:
                out += ["", "<details>", f"<summary><strong>{part}</strong></summary>", "", shift(body, 1), "", "</details>"]
            else:
                out += ["", f"#### {part}", "", callout(self.P.callout[part], body) if part in self.P.callout else body]
        return "\n".join(out + [f"<!-- SITL:KN:{nid}:END -->"])

    def map_nodes(self, S, depth):
        """09 §7.1: ROOT and unplaced nodes, then parent_id children breadth-first up to depth; SUPERSEDED hidden."""
        roots = [n for n in S["nodes"] if n["node_status"] != "SUPERSEDED" and (n["node_type"] == "ROOT" or n["parent_id"] == "-")]
        shown, frontier = {}, [(r, 0) for r in roots]
        while frontier:
            n, d = frontier.pop(0)
            if n["node_id"] in shown:
                continue
            shown[n["node_id"]] = n
            if d < depth:
                frontier += [(k, d + 1) for k in self.children(S, n)]
        return shown

    def map_scope(self, S):
        """09 §7.1: reduce depth by one while the map exceeds global_map_max_nodes (minimum 1); then keep the first nodes in map order."""
        depth, cap = self.P.int_rule("global_map_depth"), self.P.int_rule("global_map_max_nodes")
        shown = self.map_nodes(S, depth)
        while depth > 1 and len(shown) > cap:
            depth -= 1
            shown = self.map_nodes(S, depth)
        return dict(list(shown.items())[:cap]), depth

    def deeper_groups(self, S, shown, orphan):
        """09 §7.1 Deeper concepts: (parent, hidden children) per primary parent, parents in map order."""
        out = []
        for p in self.map_nodes(S, len(S["nodes"])).values():
            kids = [k for k in self.children(S, p) if k["node_id"] not in shown and k["node_id"] not in orphan]
            if kids:
                out.append((p, kids))
        return out

    def orphans(self, S):
        """09 §7.3: {node_id: state} for non-ROOT, non-SUPERSEDED nodes whose parent_id chain does not reach ROOT."""
        by, out = {n["node_id"]: n for n in S["nodes"]}, {}
        for n in S["nodes"]:
            if n["node_status"] == "SUPERSEDED" or n["node_type"] == "ROOT":
                continue
            cur, seen, state = n, set(), None
            while cur["node_type"] != "ROOT":
                seen.add(cur["node_id"])
                p = cur["parent_id"]
                state = ("UNPLACED" if p == "-" else "MISSING_PARENT" if p not in by else
                         "SUPERSEDED_PARENT" if by[p]["node_status"] == "SUPERSEDED" else "CYCLE" if p in seen else None)
                if state:
                    break
                cur = by[p]
            state = state if state is None or cur is n or state == "CYCLE" else "ORPHAN_ANCESTOR"
            if state in self.P.orphan:
                out[n["node_id"]] = state
        return out

    def map_edge_rows(self, S):
        """09 §7.1: (row, source, relation, target) per drawable graph edge, deduplicated, in table then edge_id order."""
        live = {n["node_id"] for n in S["nodes"] if n["node_status"] != "SUPERSEDED"}
        out, seen = [], set()
        for row, src, _, _ in self.P.map_edges[1:]:
            rels = self.P.edge_classes.get(src, [src])
            for e in S["edges"]:
                key = (e["source_node_id"], e["relation_type"], e["target_node_id"])
                if e["relation_type"] in rels and key[0] in live and key[2] in live and key not in seen:
                    seen.add(key)
                    out.append((row,) + key)
        return out

    def map_name(self, S, n):
        """09 §7.1 Concepts: link to the KN section if it exists; otherwise the plain name and why there is no link."""
        name = self.link(S, n)
        if name.startswith("[") or n["node_status"] == "DEBT":
            return name
        return f"{name} ({'root' if n['node_type'] == 'ROOT' else 'no section'})"

    def reading_chains(self, S, rows):
        """09 §7.1 Reading order: NAVIGATION edges joined into chains through nodes with exactly one in and one out edge."""
        nav = [(s, t) for row, s, _, t in rows if row == "navigation"]
        ins, outs = Counter(t for _, t in nav), Counter(s for s, _ in nav)
        succ = {s: t for s, t in nav}
        inner = lambda x: ins[x] == 1 and outs[x] == 1  # noqa: E731
        used, chains = set(), []
        for heads_only in (True, False):
            for s, t in nav:
                if (s, t) in used or (heads_only and inner(s)):
                    continue
                chain, x = [s, t], t
                used.add((s, t))
                while inner(x) and (x, succ[x]) not in used:
                    used.add((x, succ[x]))
                    x = succ[x]
                    chain.append(x)
                chains.append(chain)
        return chains

    def render_map(self, S):
        """09 §7.1: semantic global map + Legend / Concepts / Deeper / Relationships / Reading order / Orphans (§7.3)."""
        lines = ["<!-- SITL:MAP:START -->", "## Knowledge Map", ""]
        shown, depth = self.map_scope(S)
        if not shown:
            return "\n".join(lines + ["Yok.", "", self.P.home_link(), "<!-- SITL:MAP:END -->"])
        by = {n["node_id"]: n for n in S["nodes"]}
        style = {row: mer for row, _, mer, _ in self.P.map_edges}
        rows = self.map_edge_rows(S)
        drawn = [(row, s, r, t) for row, s, r, t in rows if s in shown and t in shown]
        lines += ["```mermaid", "flowchart LR"] + [f'    {mermaid_id(i)}["{label(self.P, n)}"]' for i, n in shown.items()]
        tree = [i for i, n in shown.items() if n["parent_id"] in shown]
        lines += [f'    {mermaid_id(shown[i]["parent_id"])} {style["hierarchy"]} {mermaid_id(i)}' for i in tree]
        lines += [f'    {mermaid_id(s)} {style[row].replace("<RELATION>", r)} {mermaid_id(t)}' for row, s, r, t in drawn]
        lines += ["```"]
        kinds = {"hierarchy"} if tree else set()
        kinds |= {row for row, _, _, _ in drawn}
        orphan = self.orphans(S)
        groups = self.deeper_groups(S, shown, orphan)
        deeper = [f"- {self.map_name(S, p)} → " + " · ".join(self.map_name(S, k) for k in kids) for p, kids in groups]
        hidden, cap = sum(len(kids) for _, kids in groups), self.P.int_rule("global_map_max_nodes")
        rel = [f"- {self.link(S, by[s])} — {r} → {self.link(S, by[t])}" for row, s, r, t in rows if row != "navigation"]
        chains = [f"- {' → '.join(self.link(S, by[x]) for x in c)}" for c in self.reading_chains(S, rows)]
        out = {"**Legend:**": " · ".join(f"`{mer}` {text}" for row, _, mer, text in self.P.map_edges if row in kinds),
               "**Concepts:**": " · ".join(self.map_name(S, n) for n in shown.values()),
               "**Deeper concepts:**": f"{hidden} not drawn (map depth {depth}, at most {cap} nodes), by primary parent:\n\n" + "\n".join(deeper) if deeper else "",
               "**Relationships:**": "\n\n" + "\n".join(rel) if rel else "",
               "**Reading order**": " (navigation only, not a dependency):\n\n" + "\n".join(chains) if chains else "",
               "**Orphan concepts:**": " · ".join(f"{self.link(S, by[i])} ({self.P.orphan[s]})" for i, s in orphan.items())}
        for head in self.P.map_lines:
            if out.get(head):
                lines += ["", head + ("" if out[head].startswith(("\n", " (")) else " ") + out[head]]
        return "\n".join(lines + ["", self.P.home_link(), "<!-- SITL:MAP:END -->"])

    def render_index(self, S, rd):
        """09 §3.1 Project Home: entry point; Current Position / Open Questions link only to MODEL parts that exist."""
        P, shown = self.P, {k for k in self.model_layers(rd)["HUMAN_VIEWS"]}
        part = lambda name, view: f"[{name}]({P.href('#### ' + view)})" if view in shown else name  # noqa: E731
        hs = [f"- [{r['label']}](#{r['record_id'].lower()})" + (" · needs refresh" if r["sync_status"] == "STALE" else "") for r in self.hs_rows(S)]
        kn = [f"- [{n['node_id']} — {n['canonical_name']}](#{n['node_id'].lower()}) · {' '.join(depth_list(n['available_depth']))}"
              for n in self.kn_nodes(S)]
        start = (f"**Start here:** [Project in 60 Seconds]({P.href(P.heading['MODEL'])}) · {part('Current Position', 'Where are we now?')} · "
                 f"[Project Journey]({P.href(P.heading['JOURNEY'])})")
        arch = f"**Knowledge Architecture:** [Knowledge Map]({P.href(P.heading['MAP'])})"
        debt = (f"**Open Questions / Learning Debt:** {part('Open Questions', 'What is still unresolved?')} · "
                f"[Open Learning Debt]({P.href(P.heading['DEBT'])})")
        base = self.root / Path(P.path).parent / "sessions"
        notes = sorted((p.parent.name for p in base.glob("WS-*/ADAPTIVE_LEARNING.md")), reverse=True) if base.exists() else []
        sessions = (["", "**Learning Sessions:** " + " · ".join(f"[{w}](sessions/{w}/ADAPTIVE_LEARNING.md)"
                                                                for w in notes[:P.int_rule("sessions_max")])] if notes else [])
        return "\n".join(["<!-- SITL:INDEX:START -->", P.heading["INDEX"], "", start, "", "**Human Sync** — project comprehension", ""] + (hs or ["- Yok."])
                         + ["", "**Learning** — technical learning. Human Sync ≠ learned.", ""] + (kn or ["- Yok."])
                         + ["", arch, "", debt] + sessions + ["<!-- SITL:INDEX:END -->"])

    def model_layers(self, rd):
        """09 §5.3 parts per layer; HUMAN_VIEWS lists the shown HUMAN part names."""
        rd.read("CONTEXT")
        ctx = parts_of(self.read_file(sm.CONTEXT_F) or "", 2)
        text = {k: shift(v, 2).strip() for k, v in ctx.items()}
        remember = next(src for _, src, _ in self.P.model_map if ";" in src)
        pooled = [k.strip() for k in remember.split(";")]
        pool = [(k, l) for k in pooled for l in text.get(k, "").splitlines() if l.startswith("- ")]
        used = pool[: self.P.int_rule("remember_max")]
        layers = {"HUMAN": [], "SNAPSHOT": [], "HUMAN_VIEWS": []}
        for view, src, layer in self.P.model_map:
            if src == remember:
                body = "\n".join(l for _, l in used)
            elif src in pooled:
                body = "\n".join(l for l in text.get(src, "").splitlines() if (src, l) not in used).strip()
            else:
                body = text.get(src, "")
            if body:
                layers[layer].append(f"#### {view}\n\n{callout(self.P.callout[view], body) if view in self.P.callout else body}")
                if layer == "HUMAN":
                    layers["HUMAN_VIEWS"].append(view)
        return layers

    def render_model(self, rd):
        """09 §5.3: Project in 60 Seconds; snapshot collapsed; remembered items are not repeated in the snapshot."""
        layers = self.model_layers(rd)
        out = [x for p in layers["HUMAN"] for x in ("", p)]
        if layers["SNAPSHOT"]:
            out += ["", "<details>", "<summary><strong>Technical Project Snapshot</strong></summary>"] + \
                   [x for p in layers["SNAPSHOT"] for x in ("", p)] + ["", "</details>"]
        return "\n".join(["<!-- SITL:MODEL:START -->", self.P.model_heading] + (out or ["", "Yok."]) + ["<!-- SITL:MODEL:END -->"])

    def journey_tree(self, S):
        """09 §5.4: [(top node, [revision nodes])] in order, orphan revisions top-level with their missing parent."""
        J = self.P.journey
        rows = sorted(S["rows"], key=lambda r: r[J["order"]])
        nodes = [r for r in rows if r["sync_status"] in J["statuses"] and r["record_id"] != "-"]
        by_step = {step_id(r["work_unit_id"]): r for r in nodes}

        def parent(r):
            cur = step_id(r["work_unit_id"])
            while (m := J["revision"].match(cur)):
                cur = m.group(1)
                if cur in by_step:
                    return by_step[cur]
            return None

        def root(r):
            while (p := parent(r)) is not None:
                r = p
            return r

        tops = [r for r in nodes if parent(r) is None]
        return [(t, [r for r in nodes if r is not t and root(r) is t]) for t in tops], rows

    def journey_line(self, row, last, top=False):
        """One node line: label link, Purpose (Result bold when it is Problem → Action → Result), fixed markers only."""
        J = self.P.journey
        rec = parts_of(self.read_file(f"{sm.SYNC}/records/{row['record_id']}.md") or "", 2)
        purpose = rec.get(J["field"], "").strip()
        bits = purpose.split(" → ")
        text = f"{bits[0]} → {bits[1]} → **{bits[2]}**" if len(bits) == 3 else purpose
        href = J["link"].replace("xxxxxxxx", row["record_id"][3:].lower())
        orphan = J["revision"].match(step_id(row["work_unit_id"])) if top else None
        out = f"[{row['label']}]({href}) — {text}"
        if row["sync_status"] == "STALE":
            out += f" · {self.P.status_line['STALE']}"
        if orphan:
            out += f" · revision of {orphan.group(1)}"
        return out + (" · **Current position**" if last else "")

    def render_journey(self, S, rd):
        """09 §5.4 Project Journey: Human Sync state rows + record Purpose only."""
        rd.read("JOURNEY")
        tree, rows = self.journey_tree(S)
        position = max([t["seq"] for t, kids in tree] + [k["seq"] for _, kids in tree for k in kids], default=0)
        lines = []
        for top, kids in tree:
            lines.append(f"- {self.journey_line(top, top['seq'] == position, top=True)}")
            lines += [f"  - Revision: {self.journey_line(k, k['seq'] == position)}" for k in kids]
        waiting = [r["label"] for r in rows if r["sync_status"] not in self.P.journey["statuses"] or r["record_id"] == "-"]
        out = ["<!-- SITL:JOURNEY:START -->", self.P.heading["JOURNEY"], ""] + (lines or ["Yok."])
        if waiting:
            out += ["", "Not yet synced: " + ", ".join(waiting)]
        return "\n".join(out + ["", self.P.home_link(), "<!-- SITL:JOURNEY:END -->"])

    def render_debt(self, S):
        rows = [f"- `{d['debt_id']}` — {d['concept']} · {d['priority']} · {d['work_unit_ids']}" for d in S["debts"] if d["debt_status"] == "OPEN"]
        return "\n".join(["<!-- SITL:DEBT:START -->", "## Open Learning Debt", ""] + (rows or ["Yok."]) + ["", self.P.home_link(), "<!-- SITL:DEBT:END -->"])

    def block(self, S, key, rd):
        if key.startswith("HS:"):
            return self.render_hs(S, next(r for r in S["rows"] if r["record_id"] == key[3:]), rd)
        if key.startswith("KN:"):
            return self.render_kn(S, next(n for n in S["nodes"] if n["node_id"] == key[3:]), rd)
        return {"MAP": lambda: self.render_map(S), "INDEX": lambda: self.render_index(S, rd), "DEBT": lambda: self.render_debt(S),
                "MODEL": lambda: self.render_model(rd), "JOURNEY": lambda: self.render_journey(S, rd)}[key]()

    def rebuild(self, rd=None):
        """09 §12: deterministic full build from authoritative state."""
        rd, S = rd or Reader(), self.sources()
        rd.read("WHOLE_REBUILD")
        hs = [self.render_hs(S, r, rd) for r in self.hs_rows(S)]
        kn = [self.render_kn(S, n, rd) for n in self.kn_nodes(S)]
        parts = [TITLE, "", f"<!-- SITL:VIEW project_id={S['project_id']} -->", "", NOTE, "", self.render_index(S, rd), "", self.render_model(rd), "",
                 self.render_journey(S, rd), "",
                 "## Human Sync", ""] + [x for b in hs for x in (b, "")] + ["## Learning", ""] + [x for b in kn for x in (b, "")] + \
                [self.render_map(S), "", self.render_debt(S)]
        return "\n".join(parts) + "\n"

    # --- markers / sections ---
    @staticmethod
    def markers(text):
        """Return ([(kind_key, START|END, attrs, line_no)], unknown_lines)."""
        out, unknown = [], []
        for i, line in enumerate(text.splitlines()):
            if "SITL:" not in line:
                continue
            m = MARK.match(line)
            if m:
                out.append((m.group(1), m.group(2), dict(a.split("=", 1) for a in m.group(3).split()), i))
            elif not HEAD_MARK.match(line):
                unknown.append(i)
        return out, unknown

    @classmethod
    def spans(cls, text):
        """{key: (start_line, end_line, attrs)}; raises ViewBlocked('V-03'/'V-02') on structural errors."""
        ms, unknown = cls.markers(text)
        if unknown:
            raise ViewBlocked("V-03", f"line {unknown[0] + 1}")
        out, open_ = {}, None
        for key, kind, attrs, i in ms:
            if kind == "START":
                if open_:
                    raise ViewBlocked("V-03", f"{open_[0]} line {open_[1] + 1}")
                if key in out:
                    raise ViewBlocked("V-02", key)
                open_ = (key, i, attrs)
            else:
                if not open_ or open_[0] != key:
                    raise ViewBlocked("V-03", f"{key} line {i + 1}")
                out[key] = (open_[1], i, open_[2])
                open_ = None
        if open_:
            raise ViewBlocked("V-03", f"{open_[0]} line {open_[1] + 1}")
        return out

    @staticmethod
    def lines_of(text, span):
        return "\n".join(text.splitlines()[span[0]: span[1] + 1])

    def insertion_line(self, text, key, spans, S):
        """09 §3 insertion point (line index) for a new HS / KN block."""
        lines = text.splitlines()
        if key.startswith("HS:"):
            order = [f"HS:{r['record_id']}" for r in self.hs_rows(S)]
            stop = lines.index("## Learning")
        else:
            order = [f"KN:{n['node_id']}" for n in self.kn_nodes(S)]
            stop = spans["MAP"][0]
        later = [spans[k][0] for k in order[order.index(key) + 1:] if k in spans]
        return min(later) if later else stop

    def patch(self, text, key, block, S):
        spans = self.spans(text)
        lines = text.splitlines()
        if key in spans:
            s, e, _ = spans[key]
            lines[s: e + 1] = block.splitlines()
        elif key in ("DEBT", "JOURNEY"):
            at = spans["MAP" if key == "DEBT" else "MODEL"][1] + 1
            lines[at:at] = [""] + block.splitlines()
        else:
            at = self.insertion_line(text, key, spans, S)
            lines[at:at] = block.splitlines() + [""]
        return "\n".join(lines) + "\n"

    # --- write (09 §10) ---
    def order_keys(self, keys):
        rank = {"HS": 0, "KN": 0, "MAP": 1, "DEBT": 2, "JOURNEY": 3, "MODEL": 4, "INDEX": 5}
        return sorted(set(keys), key=lambda k: (rank[k.split(":")[0]], k))

    def update(self, keys, rd=None, sync_only=False, fail_on=None):
        """Section-level update. Returns 'NO_CONTENT' | 'CREATED' | 'UPDATED' | 'UNCHANGED'; raises ViewBlocked."""
        rd, S = rd or Reader(), self.sources()
        if S["project_id"] == "UNCONFIGURED" or not self.read_file(sm.CONFIG_F):
            return "NO_CONTENT"
        if not self.f.exists():
            if not self.has_content(S):
                return "NO_CONTENT"
            new = self.rebuild(rd)
            self.fail_check(self.integrity(new, S, structural_only=True))
            self.write_seq([new], 0 if fail_on else None)
            return "CREATED"
        if self.P.rules["write_mode"] != "SECTION_PATCH":
            new = self.rebuild(rd)
            self.fail_check(self.integrity(new, S, structural_only=True))
            self.write_seq([new])
            return "UPDATED"
        rd.read("MARKERS")
        cur = self.f.read_text(encoding="utf-8")
        self.fail_check(self.integrity(cur, S, structural_only=True))
        spans, steps, text = self.spans(cur), [], cur
        if sync_only:
            keys = [k for k in keys if k.split(":")[0] in self.P.sync_only_kinds]
        if "MODEL" in keys:
            keys = keys + ["INDEX"]
        for key in self.order_keys(keys):
            exists = key in spans
            if exists:
                rd.read("SECTION", key, spans[key][1] - spans[key][0] + 1)
            if key.startswith("HS:") and not any(r["record_id"] == key[3:] for r in self.hs_rows(S)):
                continue
            if key.startswith("KN:") and not any(n["node_id"] == key[3:] for n in self.kn_nodes(S)):
                continue
            block = self.block(S, key, rd)
            if exists and self.lines_of(text, self.spans(text)[key]) == block:
                continue
            text = self.patch(text, key, block, S)
            steps.append((key, text))
        if not steps:
            return "UNCHANGED"
        found = self.integrity(text, S, structural_only=True)
        if sync_only:
            before, after = self.spans(cur), self.spans(text)
            if any(self.lines_of(cur, before[k]) != self.lines_of(text, after[k]) for k in before
                   if k.split(":")[0] in ("KN", "MAP", "DEBT") and k in after):
                found.append(("V-13", self.P.checks.get("V-13")))
        self.fail_check(found)
        order = [k for k, _ in steps]
        self.write_seq([t for _, t in steps], order.index(fail_on) if fail_on in order else None)
        return "UPDATED"

    def write_seq(self, texts, fail_at=None):
        """One write per block in 09 §10 order; any error restores the pre-image."""
        pre = self.f.read_bytes() if self.f.exists() else None
        try:
            for i, t in enumerate(texts):
                if i == fail_at:
                    self.f.parent.mkdir(parents=True, exist_ok=True)
                    self.f.write_bytes(t.encode("utf-8")[: len(t) // 2])
                    raise OSError("injected write failure")
                self.f.parent.mkdir(parents=True, exist_ok=True)
                self.f.write_bytes(t.encode("utf-8"))
        except OSError:
            if pre is None:
                self.f.unlink(missing_ok=True)
            else:
                self.f.write_bytes(pre)
            raise ViewBlocked("write error")

    def fail_check(self, found):
        fails = [c for c, sev in found if sev == "FAIL"]
        if fails:
            raise ViewBlocked(",".join(sorted(set(fails))))

    # --- triggers (09 §8) ---
    def on_sync(self, pre_rows, rd=None, sync_only=True, fail_on=None):
        post = {r["record_id"]: r for r in self.sources()["rows"] if r["record_id"] != "-"}
        pre = {r["record_id"]: (r["sync_status"], r["record_version"]) for r in pre_rows if r["record_id"] != "-"}
        keys = [f"HS:{k}" for k, r in post.items() if pre.get(k) != (r["sync_status"], r["record_version"])]
        return self.update(keys + ["JOURNEY", "MODEL", "INDEX"], rd, sync_only=sync_only, fail_on=fail_on)

    def node_sig(self, S, n):
        by = {x["node_id"]: x for x in S["nodes"]}
        end = lambda i: tuple(by.get(i, {}).get(c) for c in ("canonical_name", "node_status", "available_depth"))  # noqa: E731
        rel = [(e["source_node_id"], e["relation_type"], e["target_node_id"], end(e["source_node_id"]), end(e["target_node_id"]))
               for e in S["edges"] if n["node_id"] in (e["source_node_id"], e["target_node_id"])]
        kids = [(k["node_id"], k["canonical_name"], k["node_status"]) for k in self.children(S, n)]
        crumbs = [(c["node_id"], c["canonical_name"], c["node_status"], c["available_depth"]) for c in self.chain(S, n)]
        return (n["canonical_name"], n[self.P.orientation[1]], n["available_depth"], n["node_status"], n["source_artifacts"], n["source_event_ids"],
                rel, kids, crumbs, self.recall(S, n))

    def on_map_sync(self, pre_graph_text, rd=None, fail_on=None):
        """Changed KN sections only: compares graph rows before and after the map sync write (graph only)."""
        S = self.sources()
        pv, pn, pe = parse_graph(self.P, pre_graph_text)
        P_ = dict(S, nodes=pn, edges=pe)
        old = {n["node_id"]: self.node_sig(P_, n) for n in pn}
        keys = [f"KN:{n['node_id']}" for n in self.kn_nodes(S) if old.get(n["node_id"]) != self.node_sig(S, n)]
        return self.update(keys + ["MAP", "INDEX"], rd, fail_on=fail_on)

    def on_debt(self, rd=None):
        return self.update(["DEBT"], rd)

    # --- retrieval (09 §9) ---
    def retrieve(self, request, target=None, deps=False, rd=None):
        """Execute the 09 §9 plan for one request. Returns {key: text}."""
        rd = rd or Reader()
        reads, _ = self.P.plan[request]
        text = self.f.read_text(encoding="utf-8")
        S, out = self.sources(), {}
        spans = None
        for code in reads:
            if code == "WHOLE_VIEW":
                rd.read("WHOLE_VIEW", "-", len(text.splitlines()))
                out["*"] = text
            elif code == "MARKERS":
                spans = self.spans(text)
                rd.read("MARKERS", "-", len(self.markers(text)[0]))
            elif code in ("INDEX", "TARGET") or (code == "DEP_SECTIONS" and deps):
                spans = spans or self.spans(text)
                keys = ["INDEX"] if code == "INDEX" else [target] if code == "TARGET" else self.dep_keys(S, target)
                for k in keys:
                    if k in spans:
                        rd.read("SECTION", k, spans[k][1] - spans[k][0] + 1)
                        out[k] = self.lines_of(text, spans[k])
        return out

    def dep_keys(self, S, target):
        if target.startswith("HS:"):
            row = next(r for r in S["rows"] if r["record_id"] == target[3:])
            ids = {r["work_unit_id"]: r["record_id"] for r in S["rows"]}
            return [f"HS:{ids[w]}" for w in sm.split(row["depends_on"]) if ids.get(w, "-") != "-"]
        return [f"KN:{e['target_node_id']}" for e in S["edges"] if e["source_node_id"] == target[3:] and e["relation_type"] in ("REQUIRES", "DEPENDS_ON")]

    # --- 07 §V ---
    def integrity(self, text, S=None, structural_only=False):
        """Return sorted [(check_id, severity)] for the given view text (None = file missing)."""
        return sorted({(c, s) for c, s, _ in self.diagnose(text, S, structural_only)})

    def diagnose(self, text, S=None, structural_only=False):
        """07 §V findings with their location: sorted [(check_id, severity, where)]."""
        S = S or self.sources()
        sev = self.P.checks
        found = []

        def add(cid, where):
            if cid in sev:
                found.append((cid, sev[cid], where))

        if text is None:
            if self.has_content(S):
                add("V-08", "file")
            return sorted(set(found))
        head = next((HEAD_MARK.match(l) for l in text.splitlines() if HEAD_MARK.match(l)), None)
        if not head:
            add("V-12", "SITL:VIEW")
            return sorted(set(found))
        if head.group(1) != S["project_id"]:
            add("V-05", "SITL:VIEW")
        try:
            spans = self.spans(text)
        except ViewBlocked as e:
            add(str(e), e.where)
            return sorted(set(found))
        rows = {r["record_id"]: r for r in S["rows"] if r["record_id"] != "-"}
        nodes = {n["node_id"]: n for n in S["nodes"]}
        made = anchors_of(text)
        nav = set(self.P.anchor.values()) | {s[3:].lower() for s in spans if s[:3] in ("HS:", "KN:")}
        for a in sorted(a for a in nav if made.count(a) > 1):
            add("V-16", f"#{a}")
        for key in self.nav_stale(text, spans, S):
            add("V-17", key)
        for key, span in spans.items():
            body = self.lines_of(text, span)
            kind, kid = (key.split(":") + [None])[:2]
            if body.count("```") % 2 or body.count("<details>") != body.count("</details>"):
                add("V-09", key)
            heads, fence = [], False
            for line in body.splitlines():
                if line.startswith("```"):
                    fence = not fence
                m = None if fence else HEADING.match(line)
                if m:
                    heads.append((len(m.group(1)), m.group(2)))
            own = 3 if kind in ("HS", "KN") else 2
            top = [h for h in heads if h[0] <= 3]
            if len(top) != 1 or top[0][0] != own:
                add("V-10", key)
            if kind in ("HS", "KN"):
                a = re.search(r'<a id="([^"]+)"></a>', body)
                if kind == "KN":
                    title = top[0][1] if top else ""
                    if not a or a.group(1) != kid.lower() or not title.startswith(f"{kid} — ") or kid not in nodes:
                        add("V-04", key)
                        continue
                    n = nodes[kid]
                    if title != f"{kid} — {n['canonical_name']}" or span[2].get("depth", "") != ";".join(depth_list(n["available_depth"])):
                        add("V-07", key)
                    levels = set(re.findall(r"^(?:#### |<summary><strong>)(L[1-4]) —", body, re.M))
                    if n["node_status"] != "ACTIVE" or not depth_list(n["available_depth"]) or levels - set(depth_list(n["available_depth"])):
                        add("V-11", key)
                else:
                    r = rows.get(kid)
                    if r is None:
                        add("V-05", key)
                        continue
                    if r["sync_status"] not in self.P.status_line:
                        add("V-11", key)
                        continue
                    shown = re.search(r"^\*\*Status:\*\* (.+)$", body, re.M)
                    if not shown or shown.group(1) != self.P.status_line[r["sync_status"]]:
                        add("V-06", key)
                    if span[2].get("v") != r["record_version"]:
                        add("V-07", key)
                    human = body.split(shown.group(0), 1)[1].split("<details>", 1)[0] if shown else ""
                    if undefined_symbols(human):
                        add("V-15", key)
            if kind == "MAP":
                for nid, lab in re.findall(r'(KN_[0-9a-f]{8})\["([^"]*)"\]', body):
                    n = nodes.get(nid.replace("_", "-"))
                    if not n or len(lab.split(" (KN-")[0].replace(" (DEBT)", "")) > self.P.int_rule("map_label_max_chars"):
                        add("V-14", key)
        if structural_only:
            return sorted({f for f in found if f[1] == "FAIL"})
        for key, target in self.broken_links(text, spans):
            add("V-01", f"{key} -> #{target}")
        want = [f"HS:{r['record_id']}" for r in self.hs_rows(S)] + [f"KN:{n['node_id']}" for n in self.kn_nodes(S)]
        want += ["DEBT"] * self.P.debt_structural + ["JOURNEY"] * self.P.journey_structural
        for key in want:
            if key not in spans:
                add("V-08", key)
        if self.journey_stale(text, spans, S):
            add("V-18", "JOURNEY")
        for nid, state in self.orphans(S).items():
            add("V-19", f"{nid} ({state})")
        if self.map_stale(text, spans, S):
            add("V-20", "MAP")
        for key in self.home_stale(text, spans, S):
            add("V-21", key)
        kn_shown = [n for n in self.kn_nodes(S) if f"KN:{n['node_id']}" in spans]
        for n in kn_shown:
            if not self.orientation(n):
                add("V-22", f"KN:{n['node_id']}")
            for t, _ in self.recall_capsules(S, n)[1]:
                add("V-24", f"KN:{n['node_id']} -> {t['node_id']}")
        for key in self.recall_stale(text, spans, S):
            add("V-23", key)
        for key in self.grammar_stale(text, spans):
            add("V-25", key)
        for key in self.disclosure_stale(text, spans):
            add("V-26", key)
        for key in self.structure_stale(text, spans, S):
            add("V-27", key)
        return sorted(set(found))

    def nav_stale(self, text, spans, S):
        """07 V-17: sections whose navigation differs from the graph or 09 §3.1 / §6.3."""
        nodes, out = {n["node_id"]: n for n in S["nodes"]}, []
        for key, span in spans.items():
            body = self.lines_of(text, span)
            if key.startswith("KN:"):
                n = nodes.get(key[3:])
                if n and f"#### Where am I?\n\n{self.navigation(S, n)}\n\n" not in body:
                    out.append(key)
            elif key.split(":")[0] in ("JOURNEY", "HS", "MAP", "DEBT") and body.splitlines()[-2] != self.P.home_link():
                out.append(key)
        return out

    def journey_stale(self, text, spans, S):
        """07 V-18: JOURNEY section differs from the 09 §5.4 render of Human Sync state + record Purpose."""
        return "JOURNEY" in spans and self.lines_of(text, spans["JOURNEY"]) != self.render_journey(S, Reader())

    def map_stale(self, text, spans, S):
        """07 V-20: MAP section differs from the 09 §7.1 render of the Semantic Graph."""
        return "MAP" in spans and self.lines_of(text, spans["MAP"]) != self.render_map(S)

    def home_stale(self, text, spans, S):
        """07 V-21: KN sections whose orientation line or semantic relationship groups differ from the graph render (09 §6.3, §6.4)."""
        nodes, label, out = {n["node_id"]: n for n in S["nodes"]}, f"**{self.P.orientation[0]}:**", []
        for key, span in spans.items():
            n = nodes.get(key[3:]) if key.startswith("KN:") else None
            if not n:
                continue
            body = self.lines_of(text, span)
            orient = [l for l in body.splitlines() if l.startswith(label)]
            if orient != [x for x in [self.orientation(n)] if x] or f"\n\n{self.relations(S, n)}\n\n#### " not in body:
                out.append(key)
        return out

    def recall_stale(self, text, spans, S):
        """07 V-23: KN sections whose Recall part differs from the 09 §6.6 render or does not stand before Learning Path."""
        nodes, out = {n["node_id"]: n for n in S["nodes"]}, []
        for key, span in spans.items():
            n = nodes.get(key[3:]) if key.startswith("KN:") else None
            if not n:
                continue
            body = self.lines_of(text, span)
            want = self.recall(S, n)
            got = re.findall(r"^#### Recall\n.*?(?=\n\n(?:#### |<details>)|\n<!-- SITL:)", body, re.M | re.S)
            head = body.split("\n#### Learning Path\n", 1)[0]
            if got != ([want] if want else []) or (want and want not in head):
                out.append(key)
        return out

    def grammar_stale(self, text, spans):
        """07 V-25: KN / MODEL sections with a part outside its 09 §14 primitive (callout kind, collapsed part, callout inside <details>)."""
        out = []
        for key, span in spans.items():
            if key.split(":")[0] not in ("KN", "MODEL"):
                continue
            body, bad = self.lines_of(text, span), False
            for use, kind in self.P.callout.items():
                bad |= f"<summary><strong>{use}</strong></summary>" in body
                bad |= any(m != f"> [!{kind}]" for m in re.findall(rf"^#### {re.escape(use)}\n\n(.*)$", body, re.M))
            if key.startswith("KN:"):
                bad |= any(f"\n#### {p}\n" in body for p in self.P.parts if self.short_part(p) in self.P.collapsed)
            depth = 0
            for line in body.splitlines():
                depth += (line == "<details>") - (line == "</details>")
                bad |= depth > 0 and line.startswith("> [!")
            if bad:
                out.append(key)
        return out

    def disclosure_stale(self, text, spans):
        """07 V-26: KN sections with a primary part inside <details>; any section nested deeper than details_max_depth (09 §15)."""
        out, limit = [], self.P.int_rule("details_max_depth")
        for key, span in spans.items():
            body, depth, deepest = self.lines_of(text, span), 0, 0
            for line in body.splitlines():
                depth += (line == "<details>") - (line == "</details>")
                deepest = max(deepest, depth)
            if deepest > limit or (key.startswith("KN:") and primary_expansions(body, self.P.primary)):
                out.append(key)
        return out

    def broken_links(self, text, spans):
        """07 V-01: [(section, target)] for internal links to an anchor the file does not produce (GitHub -1, -2 suffixes included)."""
        made, seen = set(), {}
        for a in anchors_of(text):
            made.add(f"{a}-{seen[a]}" if a in seen else a)
            seen[a] = seen.get(a, 0) + 1
        return [(k, t) for k, s in spans.items() for t in dict.fromkeys(link_targets(self.lines_of(text, s))) if t not in made]

    def broken_link_keys(self, text, spans):
        return list(dict.fromkeys(k for k, _ in self.broken_links(text, spans)))

    def structure_stale(self, text, spans, S):
        """07 V-27: KN sections whose Also part of / Learning depth / Local Map lines differ from the graph render,
        or whose Learning Path differs from the learning parts the section shows (09 §6.3, §6.5, §7.2)."""
        nodes, out = {n["node_id"]: n for n in S["nodes"]}, []
        for key, span in spans.items():
            n = nodes.get(key[3:]) if key.startswith("KN:") else None
            if not n:
                continue
            body = self.lines_of(text, span)
            head, _, tail = body.partition("\n\n#### Semantic Relationships\n")
            also = [nodes[e["target_node_id"]] for e in S["edges"]
                    if e["source_node_id"] == n["node_id"] and e["relation_type"] == "PART_OF" and e["target_node_id"] in nodes]
            depth = f"Learning depth: {' · '.join(depth_list(n['available_depth']))} · Source: `{n['source_event_ids'].replace(' ', '')}`"
            lm = self.local_map(S, n)
            ok = [l for l in head.splitlines() if l.startswith("Also part of:")] == (["Also part of: " + ", ".join(self.link(S, x) for x in also)] if also else [])
            ok &= [l.split(" (`", 1)[0] for l in head.splitlines() if l.startswith("Learning depth:")] == [depth]
            ok &= re.findall(r"^```mermaid\n.*?^```$", head, re.M | re.S) == ([lm] if lm else [])
            parts = tail.partition("\n#### Learning Path\n\n")[2]
            shown = [p for p in re.findall(r"^(?:#### |<summary><strong>)(.+?)(?:</strong></summary>)?$", parts, re.M) if p in self.P.artifact_map]
            ok &= parts.split("\n", 1)[0] == self.learning_path(shown).split("\n\n", 1)[1]
            if not ok:
                out.append(key)
        return out

    def repair(self, rd=None):
        """07 §L.3 derived repair for §V WARNINGs: only the sections the checks point to."""
        text = self.f.read_text(encoding="utf-8") if self.f.exists() else None
        S = self.sources()
        found = self.integrity(text, S)
        if any(s == "FAIL" for _, s in found):
            return found, "FAIL"
        if not [c for c, _ in found if c not in ("V-15", "V-16", "V-19", "V-22", "V-24")]:
            return found, "NOTHING"
        if text is None:
            self.update([], rd)
            return found, "REBUILT"
        spans = self.spans(text)
        want = [f"HS:{r['record_id']}" for r in self.hs_rows(S)] + [f"KN:{n['node_id']}" for n in self.kn_nodes(S)]
        keys = [k for k in want + ["DEBT"] * self.P.debt_structural + ["JOURNEY"] * self.P.journey_structural if k not in spans]
        for k in want:
            if k in spans:
                cur = self.lines_of(text, spans[k])
                if k.startswith("HS:"):
                    r = next(x for x in S["rows"] if x["record_id"] == k[3:])
                    if spans[k][2].get("v") != r["record_version"] or f"**Status:** {self.P.status_line[r['sync_status']]}\n" not in cur:
                        keys.append(k)
                else:
                    n = next(x for x in S["nodes"] if x["node_id"] == k[3:])
                    if spans[k][2].get("depth") != ";".join(depth_list(n["available_depth"])) or f"### {n['node_id']} — {n['canonical_name']}\n" not in cur + "\n":
                        keys.append(k)
        keys += self.nav_stale(text, spans, S) + self.home_stale(text, spans, S) + self.recall_stale(text, spans, S) + self.grammar_stale(text, spans) + self.disclosure_stale(text, spans)
        keys += self.structure_stale(text, spans, S) + self.broken_link_keys(text, spans) + ["JOURNEY"] * self.journey_stale(text, spans, S)
        self.update(keys + ["MAP", "INDEX"], rd)
        return found, "REPAIRED"


# --- static Mermaid check (GitHub-safe subset used by the view and README) ---------------

NODE = r'[A-Za-z][A-Za-z0-9_]*(?:\["[^"]*"\]|\{"[^"]*"\})?'
EDGE = r'(?:-->(?:\|"[^"|]*"\|)?|-- [A-Z_]+ -->|-\. [A-Z_]+ \.->)'
MERMAID_LINE = re.compile(rf"^    {NODE}(?: {EDGE} {NODE})?$")


def mermaid_blocks(text):
    return re.findall(r"^```mermaid\n(.*?)^```$", text, re.M | re.S)


def mermaid_errors(block):
    """Static check: header, line grammar, every referenced node id defined with a label once."""
    lines = block.rstrip("\n").splitlines()
    errs = [] if lines and re.match(r"^flowchart (LR|TD)$", lines[0]) else ["header"]
    labelled, used = {}, set()
    for line in lines[1:]:
        if not line.strip():
            continue
        if not MERMAID_LINE.match(line):
            errs.append(f"syntax: {line.strip()}")
            continue
        for nid, lab in re.findall(r'([A-Za-z][A-Za-z0-9_]*)(\["[^"]*"\]|\{"[^"]*"\})?', re.sub(r'\|"[^"]*"\||-- [A-Z_]+ -->|-\. [A-Z_]+ \.->|-->', " ", line)):
            used.add(nid)
            if lab:
                if nid in labelled and labelled[nid] != lab:
                    errs.append(f"relabel: {nid}")
                labelled[nid] = lab
    errs += [f"undefined: {u}" for u in sorted(used - set(labelled))]
    return errs
