"""Unified Knowledge View suite (09_KNOWLEDGE_VIEW, 07 §V).

Usage: run_tests.py [<skill_dir>]
Temporary git projects get real Human Sync state from the sync model (08); graph, ULA artifacts and queue §B are fixtures
written in their template formats. The view is built, patched, read and checked by the view model (09).
"""
import atexit
import copy
import hashlib
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from harness import REPO as DEV_REPO, report, skill_dir, use  # noqa: E402

use("sync", "view")
import sync_model as sm  # noqa: E402
import music_fixture as MF  # noqa: E402
import readability as RB  # noqa: E402
import view_model as vm  # noqa: E402
from sync_model import Repo, wu  # noqa: E402
from view_model import GRAPH_F, QUEUE_F, VIEW_F, Reader, View, ViewBlocked  # noqa: E402

SKILL = skill_dir()
SP = sm.Protocol(SKILL)
P = vm.Protocol(SKILL)
TMP = Path(tempfile.mkdtemp(prefix="view_"))
atexit.register(shutil.rmtree, TMP, True)
RESULTS = []
PRJ = "PRJ-7c1d2e3f"
INTERNAL = {"state", "sync", "passes", "maps", "concepts", "experiences", "audits"}


def check(name, actual, expected):
    RESULTS.append((name, actual == expected, actual, expected))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def project(name, prj=PRJ, steps=3):
    repo = Repo(TMP / name)
    repo.write(sm.CONFIG_F, f"# Learning Config\n\n```text\nproject_id: {prj}\nproject_name: {name}\npersonal_library_path: UNCONFIGURED\n"
                            "work_unit_source: phase-doc\n```\n")
    for n in range(1, steps + 1):
        repo.step(n, [f"src/s{n}.py"])
    return repo


def state_rows(root):
    text = (root / sm.STATE_F).read_text(encoding="utf-8") if (root / sm.STATE_F).exists() else None
    return sm.parse_state(SP, text)[1] if text else []


def sync(repo, view, arg="", judge=None, sync_only=True):
    """08 §11 sync-only run, then the 09 §8 view trigger with the pre-run state rows."""
    pre = state_rows(repo.root)
    out = sm.Sync(SP, repo.root).run(arg, judge=judge)
    rd = Reader()
    out["view"] = view.on_sync(pre, rd, sync_only=sync_only)
    out["view_reads"] = rd.log
    return out


def blocks(text):
    """{key: block text} for every marker section."""
    return {k: View.lines_of(text, s) for k, s in View.spans(text).items()}


def vtext(repo):
    return (repo.root / VIEW_F).read_text(encoding="utf-8")


def plain(text):
    """09 §14 fallback: the text with callout markers removed ('> [!KIND]' line dropped, '> ' / '>' prefix removed)."""
    lines = [l for l in text.splitlines() if not re.fullmatch(r"> \[![A-Z]+\]", l)]
    return "\n".join(l[2:] if l.startswith("> ") else "" if l == ">" else l for l in lines)


def hs(n):
    return f"HS:{sm.record_id(wu(n))}"


def node(nid, name, ntype="CONCEPT", parent="-", depth="-", status="ACTIVE", arts="-", events="-", meaning="Kısa anlam cümlesi burada."):
    d = {c: "-" for c in P.node_cols}
    d.update(node_id=nid, canonical_name=name, node_type=ntype, parent_id=parent, short_meaning=meaning, system_role="Rol.",
             home_ref="UNASSIGNED", available_depth=depth, source_event_ids=events, source_artifacts=arts, node_status=status)
    return d


def edge(eid, s, rel, t):
    d = {c: "-" for c in P.edge_cols}
    d.update(edge_id=eid, source_node_id=s, relation_type=rel, target_node_id=t, meaning="m", evidence_status="VERIFIED")
    return d


def write_graph(repo, version, nodes, edges):
    repo.write(GRAPH_F, vm.render_graph(P, version, nodes, edges))


TPL_LIGHT = (SKILL / "templates" / "LIGHT_ULA_TEMPLATE.md").read_text(encoding="utf-8")
TPL_FULL = (SKILL / "ula" / "templates" / "CONTENT_BUILD_TEMPLATE.md").read_text(encoding="utf-8")


def light(repo, rel, topic, filled, status="COMPLETE"):
    """LIGHT_ULA.md from the template: given sections filled, others keep the template body."""
    out, cur = [], None
    for line in TPL_LIGHT.splitlines():
        m = re.match(r"^## (.+)$", line)
        if m:
            cur = m.group(1)
            out += [line, "", filled[cur], ""] if cur in filled else [line]
            continue
        if cur in filled:
            continue
        out.append(line.replace("status: IN_PROGRESS", f"status: {status}").replace("<canonical technical term>", topic))
    repo.write(rel, "\n".join(out) + "\n")


def full(repo, rel, filled, status="COMPLETE"):
    """CONTENT.md from the template with a 04 §9 header: given level-1 sections filled, others 'internal …'."""
    out, cur = [f"```yaml\nevent_id: LE-x\nartifact: CONTENT\nartifact_status: {status}\nupdated_at: 2026-10-28\n```\n"], None
    for line in TPL_FULL.splitlines():
        m = re.match(r"^# (.+)$", line)
        if m:
            cur = m.group(1)
            out += [line, "", filled.get(cur, f"internal {cur} text"), ""]
            continue
        if cur is None:
            out.append(line)
    repo.write(rel, "\n".join(out) + "\n")


L_LIGHT = {"L0 — Local Map": "Data → Split → Model", "L1 — Simple Explanation": "Gelecek bilgisi geçmişe sızar. Skor yanlış iyi görünür.",
           "L2 — Mechanism": "1. Feature gelecek satırı kullanır.\n2. Model bunu ezberler.\n\n```text\nt+1 → feature(t)\n```",
           "Retrieval": "Hangi feature gelecek bilgisini taşır?"}
L_FULL = {"Local Map": "```text\nData → Split → Walk-Forward → Score\n```", "L1 — Simple Explanation": "Zaman sırasını koruyarak test et.",
          "L2 — Mechanism": "## Mechanism Map\n\nPencere ileri kayar. Her adımda yalnız geçmiş eğitilir.",
          "L3 — Theory": "## Core Idea\n\nStationarity varsayımı zayıftır.", "L4 — Math / Formalism": "## Formula / Formal Representation\n\n$$E = \\frac{1}{K}\\sum_k e_k$$",
          "Example": "Aylık veri, 12 pencere.", "Retrieval Check": "Pencere neden ileri kayar?", "R — Reference Links": "GENERAL THEORY: time-series CV."}


def learning_graph(repo, version=1, extra=()):
    """ROOT → Validation (DOMAIN) → Temporal Leakage (Light), Walk-Forward (Full or not yet)."""
    nodes = [node("KN-00000001", "Project Root", "ROOT"),
             node("KN-0000000a", "Validation", "DOMAIN", "KN-00000001"),
             node("KN-0000000b", "Temporal Leakage", "CONCEPT", "KN-0000000a", "L1; L2", events="LE-LP-20261028-01-01",
                  arts=LIGHT_A)]
    return nodes + list(extra)


LIGHT_A = "docs/learning/passes/LP-20261028-01/ula/LE-LP-20261028-01-01/LIGHT_ULA.md"
FULL_A = "docs/learning/passes/LP-20261028-02/ula/LE-LP-20261028-02-01/CONTENT.md"


def human_files(root):
    learn = root / "docs/learning"
    return sorted(f.relative_to(learn).as_posix() for f in learn.rglob("*") if f.is_file() and f.relative_to(learn).parts[0] not in INTERNAL)


# Test A - creation only when content exists (09 §2)
pa = project("pa")
va = View(P, pa.root)
check("A initialized project without content -> no view", (va.update(["INDEX"]), (pa.root / VIEW_F).exists()), ("NO_CONTENT", False))
check("A no content -> no V finding", va.integrity(None), [])
pu = project("pu", prj="UNCONFIGURED")
check("A project_id UNCONFIGURED -> no view", (View(P, pu.root).update(["INDEX"]), (pu.root / VIEW_F).exists()), ("NO_CONTENT", False))
check("A skill install / dev repository has no view", (DEV_REPO / VIEW_F).exists(), False)

# Test B - incremental Human Sync presentation: Stages 1-3, then 4-5 (spec 36)
pb = project("pb")
vb = View(P, pb.root)
r1 = sync(pb, vb)
t1 = vtext(pb)
b1 = blocks(t1)
check("B first sync creates the view", (r1["view"], sorted(k for k in b1 if k.startswith("HS:"))), ("CREATED", sorted(hs(n) for n in (1, 2, 3))))
check("B view == deterministic rebuild", t1, vb.rebuild())
check("B no V finding", vb.integrity(t1), [])
pb.step(4, ["src/s4.py"])
pb.step(5, ["src/s5.py"])
r2 = sync(pb, vb)
t2 = vtext(pb)
b2 = blocks(t2)
check("B Stages 1-3 sections byte-identical", [b2[hs(n)] == b1[hs(n)] for n in (1, 2, 3)], [True, True, True])
check("B Stages 4-5 added", (r2["view"], hs(4) in b2, hs(5) in b2), ("UPDATED", True, True))
idx = re.findall(r"^- \[(Step \d)\]\(#(hs-[0-9a-f]{8})\)", b2["INDEX"], re.M)
check("B index lists 5 units in seq order with stable anchors", idx, [(f"Step {n}", sm.record_id(wu(n)).lower()) for n in range(1, 6)])
check("B HS order in file follows seq", [k for k in View.spans(t2) if k.startswith("HS:")], [hs(n) for n in range(1, 6)])
check("B second update reads only new records, no whole view", (sorted(k for k, _, _ in r2["view_reads"] if k == "RECORD"),
      sorted(u for k, u, _ in r2["view_reads"] if k == "RECORD"), "WHOLE_REBUILD" in [k for k, _, _ in r2["view_reads"]]),
      (["RECORD", "RECORD"], sorted([sm.record_id(wu(4)), sm.record_id(wu(5))]), False))
check("B unrelated sections only touched by index", [k for k in b2 if k in b1 and b1[k] != b2[k]], ["INDEX", "MODEL", "JOURNEY"])
check("B incremental == rebuild after Stage 5", t2, vb.rebuild())
check("B machine metadata only inside Technical Trace", ([x for x in ("checkpoint", "record_version", "git:", "Evidence") if x in b2[hs(4)].split("<details>")[0]],
      "git:" in b2[hs(4)].split("<details>")[1]), ([], True))
check("B empty record parts omitted, one sentence and Record kept", (re.findall(r"^#### (.+)$", b2[hs(1)], re.M), re.findall(r"^\*\*(.+?:)\*\* ", b2[hs(1)], re.M)),
      ([], ["Status:", "Tek cümlede:", "Record:"]))
check("B status line Current", "**Status:** Current\n" in b2[hs(1)], True)
again = sync(pb, vb)
check("B up-to-date sync -> view unchanged", (again["result"], vtext(pb) == t2), ("UP_TO_DATE", True))

# Test C - stale presentation and refresh (spec 37)
pc = project("pc", steps=4)
pc.step(5, ["src/s5.py"], depends=2)
pc.step(6, ["src/s6.py"])
vc = View(P, pc.root)
sync(pc, vc)
c0 = vtext(pc)
pc.write("src/s2.py", "# step 2 changed\nv2 behaviour\n")
pc.commit("change step 2")
judge = {("material", wu(2)): "BEHAVIOUR", ("impact", wu(2), wu(5)): "CONTRACT"}
rc = sync(pc, vc, "latest", judge)
c1 = vtext(pc)
k0, k1 = blocks(c0), blocks(c1)
st = {r["work_unit_id"]: r["sync_status"] for r in state_rows(pc.root)}
check("C material change -> Step 2 + dependent Step 5 STALE (state)", (st[wu(2)], st[wu(5)], st[wu(1)]), ("STALE", "STALE", "SYNCED"))
check("C stale shown as Needs refresh", ["**Status:** Needs refresh\n" in k1[hs(n)] for n in (2, 5)], [True, True])
check("C only status line changed in stale sections", [[a for a, b in zip(k0[hs(n)].splitlines(), k1[hs(n)].splitlines()) if a != b] for n in (2, 5)],
      [[k0[hs(2)].splitlines()[4]], [k0[hs(5)].splitlines()[4]]])
check("C unrelated HS sections byte-identical", [k0[hs(n)] == k1[hs(n)] for n in (1, 3, 4, 6)], [True] * 4)
check("C index marks needs refresh", re.findall(r"\(#(hs-[0-9a-f]{8})\) · needs refresh", k1["INDEX"]),
      [sm.record_id(wu(2)).lower(), sm.record_id(wu(5)).lower()])
check("C no duplicate stale + current versions", (c1.count(f"SITL:{hs(2)}:START"), c1.count("**Tek cümlede:**")), (1, 6))
check("C stale view passes V checks", vc.integrity(c1), [])
check("C sync latest: target empty, staleness persisted only", (rc["synced"], rc["refreshed"]), ([], []))
rc2 = sync(pc, vc, "", judge)
c2 = vtext(pc)
k2 = blocks(c2)
check("C refresh -> v2, Current again", [(View.spans(c2)[hs(n)][2]["v"], "**Status:** Current\n" in k2[hs(n)]) for n in (2, 5)], [("2", True), ("2", True)])
check("C refresh leaves unrelated HS byte-identical", [k1[hs(n)] == k2[hs(n)] for n in (1, 3, 4, 6)], [True] * 4)
check("C refresh content from new record version", "(v2)" in k2[hs(2)], True)
check("C incremental == rebuild", c2, vc.rebuild())

# Test D - Light then Full ULA persist into one concept section (spec 38)
pd = project("pd")
vd = View(P, pd.root)
sync(pd, vd)
d0 = blocks(vtext(pd))
light(pd, LIGHT_A, "Temporal Leakage", L_LIGHT)
before_files = sorted(f.relative_to(pd.root).as_posix() for f in pd.root.rglob("*") if f.is_file() and ".git" not in f.parts)
pre_graph = None
write_graph(pd, 1, learning_graph(pd), [])
rd = Reader()
check("D map sync -> view updated", vd.on_map_sync(pre_graph, rd), "UPDATED")
d1 = vtext(pd)
kb = blocks(d1)["KN:KN-0000000b"]
check("D Light concept in STAY_IN_THE_LOOP.md", ("### KN-0000000b — Temporal Leakage" in kb, "Skor yanlış iyi görünür." in kb), (True, True))
check("D Light levels only L0-L2 open (Retrieval collapsed), after the Concept Home parts", re.findall(r"^#### (.+)$", kb, re.M),
      ["Where am I?", "Semantic Relationships", "Learning Path", "L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism"])
check("D Light: no L3 / L4 fabricated; only Retrieval collapsed", ("L3 —" in kb, "L4 —" in kb, re.findall(r"<summary><strong>(.+)</strong></summary>", kb)),
      (False, False, ["Retrieval"]))
check("D Light: Self-Check / Metadata not shown", ("Self-Check" in kb, "mode: LIGHT" in kb), (False, False))
check("D marker depth = available_depth", View.spans(d1)["KN:KN-0000000b"][2]["depth"], "L1;L2")
after_files = sorted(f.relative_to(pd.root).as_posix() for f in pd.root.rglob("*") if f.is_file() and ".git" not in f.parts)
check("D no new user-facing file (only graph fixture added)", sorted(set(after_files) - set(before_files)), [GRAPH_F])
check("D HS sections untouched by learning", [blocks(d1)[hs(n)] == d0[hs(n)] for n in (1, 2, 3)], [True, True, True])
check("D artifact reads limited to the concept's artifact", sorted({u for k, u, _ in rd.log if k == "ARTIFACT"}), [LIGHT_A])
check("D no record read for a learning update", [u for k, u, _ in rd.log if k == "RECORD"], [])
g1 = (pd.root / GRAPH_F).read_text(encoding="utf-8")
full(pd, FULL_A, L_FULL)
nodes = learning_graph(pd)
nodes[2] = dict(nodes[2], available_depth="L1; L2; L3; L4", source_artifacts=f"{LIGHT_A}; {FULL_A}",
                source_event_ids="LE-LP-20261028-01-01; LE-LP-20261028-02-01")
write_graph(pd, 2, nodes, [])
vd.on_map_sync(g1)
d2 = vtext(pd)
kf = blocks(d2)["KN:KN-0000000b"]
check("D Full: deeper levels in the same section", (d2.count("SITL:KN:KN-0000000b:START"), "<summary><strong>L3 — Theory</strong></summary>" in kf,
      "<summary><strong>L4 — Formalism</strong></summary>" in kf), (1, True, True))
check("D Full: L1 from latest artifact, L0 kept", ("Zaman sırasını koruyarak test et." in kf, "#### L0 — Map" in kf), (True, True))
check("D Full: L0-L2 open, L3 / L4 / Retrieval / Reference collapsed", (kf.count("<details>"), "#### L2 — Mechanism" in kf), (4, True))
check("D Full: internal artifact parts not shown", [x for x in ("internal Oral Version", "internal Content Integrity Check", "internal Transition")
                                                  if x in kf], [])
check("D Full: inner artifact headings demoted", (re.findall(r"^#{1,3} ", kf, re.M), "###### Core Idea" in kf), (["### "], True))
check("D Full: only the concept + index changed", [k for k in blocks(d2) if blocks(d1).get(k) != blocks(d2)[k]], ["INDEX", "KN:KN-0000000b"])
check("D no per-level user-facing file", human_files(pd.root), ["STAY_IN_THE_LOOP.md"])
check("D view == rebuild", d2, vd.rebuild())
check("D view passes V checks", vd.integrity(d2), [])

# Test E - normal workflow reuses Human Sync; learning not duplicated (spec 39)
pe = project("pe")
ve = View(P, pe.root)
hsj = {("hs", wu(2)): {"Purpose": "Validation katmanı eklendi → sızıntı kontrolü → güvenilir skor",
                       "Why It Changed": "Skorlar fazla iyiydi. Kontrol gerekliydi.", "Dependencies": "Yok."}}
sync(pe, ve, judge=hsj)
e0 = vtext(pe)
rd = Reader()
src = sm.Sync(SP, pe.root).full_sources([wu(1), wu(2), wu(3)], reader=rd)
check("E full mode reuses SYNCED records", set(map(tuple, src.values())), {("OWN_RECORD",)})
check("E view HS unchanged by full-mode Human Sync reuse", ve.on_sync(state_rows(pe.root)), "UNCHANGED")
light(pe, LIGHT_A, "Temporal Leakage", L_LIGHT)
write_graph(pe, 1, learning_graph(pe), [])
ve.on_map_sync(None)
e1 = vtext(pe)
eb = blocks(e1)
check("E HS sections byte-identical after learning", [blocks(e0)[hs(n)] == eb[hs(n)] for n in (1, 2, 3)], [True, True, True])
check("E HS parts follow 09 §5.1 order, empty ones omitted", re.findall(r"^(?:#### (.+)|\*\*(.+?:)\*\* )", eb[hs(2)], re.M),
      [("", "Status:"), ("", "Tek cümlede:"), ("Why", ""), ("", "Record:")])
check("E learning added to Learning section", e1.index("## Learning") < e1.index("SITL:KN:KN-0000000b:START") < e1.index("SITL:MAP:START"), True)
hs_lines = {l for k, b in eb.items() if k.startswith("HS:") for l in b.splitlines() if len(l) > 25}
kn_lines = {l for k, b in eb.items() if k.startswith("KN:") for l in b.splitlines() if len(l) > 25}
check("E no prose shared between Human Sync and Learning", sorted(hs_lines & kn_lines), [])
check("E Learning index states Human Sync ≠ learned", "Human Sync ≠ learned" in eb["INDEX"], True)

# Test F - sync-only never writes KN / MAP / DEBT (08 §11, 09 §8, V-13)
check("F 08 §11 sync-only view scope", P.sync_only_kinds, ["HS", "JOURNEY", "MODEL", "INDEX"])
pe.write(QUEUE_F, vm.render_queue(P, [dict(zip(P.debt_cols, ["KD-LP-20261028-01-01", "Regime Persistence", "LE-LP-20261028-01-02",
                                                           wu(3), "Rejim kalıcılığı.", "Model seçimi.", "LATER", "OPEN", "2026-10-28", "UNASSIGNED", "-"]))]))
ve.on_debt()
f0 = blocks(vtext(pe))
check("F debt listed in Open Learning Debt", "`KD-LP-20261028-01-01` — Regime Persistence · LATER" in f0["DEBT"], True)
pe.step(4, ["src/s4.py"])
sync(pe, ve)
f1 = blocks(vtext(pe))
check("F sync-only: KN / MAP / DEBT byte-identical", [f0[k] == f1[k] for k in ("KN:KN-0000000b", "MAP", "DEBT")], [True, True, True])
check("F sync-only: new HS added", hs(4) in f1, True)
rd = Reader()
ve.update(["KN:KN-0000000b", "MAP", "DEBT"], rd, sync_only=True)
check("F sync-only filters KN / MAP / DEBT keys", [u for k, u, _ in rd.log if k == "SECTION"], [])

# Test G - section-level retrieval on a large view (spec 40)
pg = project("pg", steps=40)
vg = View(P, pg.root)
sm.Sync(SP, pg.root).run("")
big = [node("KN-00000001", "Project Root", "ROOT")] + [node(f"KN-a{d:07x}", f"Domain {d}", "DOMAIN", "KN-00000001", "L1", arts=LIGHT_A)
                                                         for d in range(6)]
for i in range(150):
    big.append(node(f"KN-{i + 0x100:08x}", f"Concept {i}", "CONCEPT", f"KN-a{i % 6:07x}", "L1; L2", arts=LIGHT_A, events=f"LE-{i}"))
bedges = [edge(f"KE-{i:04d}", f"KN-{i + 0x100:08x}", "REQUIRES", f"KN-{i + 0x101:08x}") for i in range(0, 149, 7)]
light(pg, LIGHT_A, "Concept", L_LIGHT)
write_graph(pg, 1, big, bedges)
vg.update([])
gt = vtext(pg)
total = len(gt.splitlines())
rd = Reader()
got = vg.retrieve("KN", "KN:KN-00000107", rd=rd)
read_lines = sum(n for k, _, n in rd.log if k in ("SECTION", "WHOLE_VIEW"))
check("G KN plan = markers + index + target", [(k, u) for k, u, _ in rd.log], [("MARKERS", "-"), ("SECTION", "INDEX"), ("SECTION", "KN:KN-00000107")])
check("G whole document not read by default", "WHOLE_VIEW" in rd.kinds(), False)
check("G lines read << document", (read_lines < total / 4, total > 2000), (True, True))
check("G target section returned intact", (got["KN:KN-00000107"].startswith("<!-- SITL:KN:KN-00000107:START"),
                                           got["KN:KN-00000107"].endswith("<!-- SITL:KN:KN-00000107:END -->")), (True, True))
rd = Reader()
vg.retrieve("KN", "KN:KN-00000107", deps=True, rd=rd)
check("G dependencies only on request: REQUIRES target", [u for k, u, _ in rd.log if k == "SECTION"], ["INDEX", "KN:KN-00000107", "KN:KN-00000108"])
rd = Reader()
vg.retrieve("HS", hs(7), rd=rd)
check("G HS plan = markers + index + target", [u for k, u, _ in rd.log if k == "SECTION"], ["INDEX", hs(7)])
check("G 09 §9 never-list keeps WHOLE_VIEW out of HS / KN", all("WHOLE_VIEW" in P.plan[r][1] and "WHOLE_VIEW" not in P.plan[r][0] for r in ("HS", "KN")), True)

# Test H - section write stability (spec 41)
g_pre = (pg.root / GRAPH_F).read_text(encoding="utf-8")
big2 = [dict(n) for n in big]
target = next(n for n in big2 if n["node_id"] == "KN-00000120")
target["available_depth"] = "L1; L2; L3"
light(pg, "docs/learning/passes/LP-x/ula/LE-x/LIGHT_ULA.md", "Concept", dict(L_LIGHT, **{"L3 — Theory": "Neden: varsayım bozulur."}))
target["source_artifacts"] = f"{LIGHT_A}; docs/learning/passes/LP-x/ula/LE-x/LIGHT_ULA.md"
write_graph(pg, 2, big2, bedges)
rd = Reader()
vg.on_map_sync(g_pre, rd)
ht = vtext(pg)
hb0, hb1 = blocks(gt), blocks(ht)
check("H only the modified concept + index changed", sorted(k for k in hb1 if hb0.get(k) != hb1[k]), ["INDEX", "KN:KN-00000120"])
check("H every other section byte-identical", sum(hb0[k] == hb1[k] for k in hb0), len(hb0) - 2)
check("H unchanged prefix / suffix bytes", (ht.split("<!-- SITL:KN:KN-00000120:START")[0].split("<!-- SITL:INDEX:END -->")[1]
                                            == gt.split("<!-- SITL:KN:KN-00000120:START")[0].split("<!-- SITL:INDEX:END -->")[1],
                                            ht.split("<!-- SITL:KN:KN-00000120:END -->")[1] == gt.split("<!-- SITL:KN:KN-00000120:END -->")[1]), (True, True))
check("H write read only the changed concept", (sorted({u for k, u, _ in rd.log if k == "SECTION"}), "WHOLE_REBUILD" in rd.kinds()),
      (["INDEX", "KN:KN-00000120", "MAP"], False))
check("H incremental == rebuild", ht, vg.rebuild())

# Test I - global map derived from the Semantic Graph (spec 42)
gmap = blocks(ht)["MAP"]
mer = vm.mermaid_blocks(gmap + "\n")
check("I one Mermaid flowchart LR", (len(mer), mer[0].splitlines()[0]), (1, "flowchart LR"))
check("I Mermaid static check", vm.mermaid_errors(mer[0]), [])
ids = set(re.findall(r"KN_([0-9a-f]{8})\[", mer[0]))
gnodes = {n["node_id"]: n for n in big2}
check("I map nodes are graph nodes", all(f"KN-{i}" in gnodes for i in ids), True)
pedges = re.findall(r"KN_([0-9a-f]{8}) --> KN_([0-9a-f]{8})$", mer[0], re.M)
check("I map edges = graph parent_id", all(gnodes[f"KN-{c}"]["parent_id"] == f"KN-{p}" for p, c in pedges) and len(pedges) == len(ids) - 1, True)
check("I map has no lesson / meaning text", ("Kısa anlam" in gmap, "Skor yanlış" in gmap, "Rol." in gmap), (False, False, False))
labels = re.findall(r'\["([^"]*)"\]', mer[0])
check("I short labels: name + ID only", all(len(l.split(" (KN-")[0]) <= P.int_rule("map_label_max_chars") and re.search(r"\(KN-[0-9a-f]{8}\)$", l)
                                            for l in labels), True)
pi = project("pi", steps=1)
long_name = "A Very Long Canonical Concept Name That Goes Beyond The Map Limit Easily"
write_graph(pi, 1, [node("KN-00000001", "Root", "ROOT"), node("KN-00000002", long_name, parent="KN-00000001", depth="L1", arts=LIGHT_A),
                    node("KN-00000003", "Next Step", parent="KN-00000001", status="DEBT")],
            [edge("KE-0001", "KN-00000002", "NEXT", "KN-00000003"), edge("KE-0002", "KN-00000002", "USES", "KN-00000003")])
light(pi, LIGHT_A, "x", L_LIGHT)
vi = View(P, pi.root)
vi.update([])
imap = blocks(vtext(pi))["MAP"]
imer = vm.mermaid_blocks(imap + "\n")[0]
check("I long label shortened, DEBT tagged, NEXT edge drawn", ("…" in imer, long_name not in imer, "Next Step (DEBT) (KN-00000003)" in imer,
                                                            "KN_00000002 -. NEXT .-> KN_00000003" in imer), (True, True, True, True))
check("I global map draws the semantic USES edge, NEXT stays dotted (VIS-04)",
      ("KN_00000002 -- USES --> KN_00000003" in imer, "-- NEXT -->" in imer), (True, False))
check("I DEBT node: no Learning section, appears in map", ("SITL:KN:KN-00000003" in vtext(pi), "KN_00000003" in imap), (False, True))

# Test J - recursive zoom: global map + local maps (spec 43)
pj = project("pj", steps=1)
zn = [node("KN-00000001", "Machine Learning", "ROOT"),
      node("KN-00000010", "Sequence Models", "DOMAIN", "KN-00000001", "L1", arts=LIGHT_A),
      node("KN-00000020", "Hidden-State Models", "CONCEPT", "KN-00000010", "L1; L2", arts=LIGHT_A),
      node("KN-00000021", "Attention", "CONCEPT", "KN-00000010", "L1", arts=LIGHT_A),
      node("KN-00000022", "Recurrent Nets", "CONCEPT", "KN-00000010", "L1", arts=LIGHT_A),
      node("KN-00000030", "State Process", "CONCEPT", "KN-00000020", "L1", arts=LIGHT_A),
      node("KN-00000031", "Observation Process", "CONCEPT", "KN-00000020", "L1", arts=LIGHT_A),
      node("KN-00000032", "Duration", "CONCEPT", "KN-00000020", "L1; L2", arts=LIGHT_A),
      node("KN-00000040", "Duration Model", "CONCEPT", "KN-00000032", "L1", arts=LIGHT_A),
      node("KN-00000050", "Probabilistic Models", "DOMAIN", "KN-00000001")]
ze = [edge("KE-0001", "KN-00000020", "PART_OF", "KN-00000050"), edge("KE-0002", "KN-00000020", "USES", "KN-00000040")]
light(pj, LIGHT_A, "x", L_LIGHT)
write_graph(pj, 1, zn, ze)
vj = View(P, pj.root)
vj.update([])
jt = vtext(pj)
jb = blocks(jt)
jmap = vm.mermaid_blocks(jb["MAP"] + "\n")[0]
check("J global map: depth <= 2 only", (("KN_00000020" in jmap), ("KN_00000030" in jmap), ("KN_00000040" in jmap)), (True, False, False))
lm = {k: vm.mermaid_blocks(b + "\n") for k, b in jb.items() if k.startswith("KN:")}
check("J local maps only for 3+ children", sorted(k for k, v in lm.items() if v), ["KN:KN-00000010", "KN:KN-00000020"])
hsm = lm["KN:KN-00000020"][0]
check("J local map: State / Observation / Duration branches", [c in hsm for c in ("KN_00000030", "KN_00000031", "KN_00000032")], [True, True, True])
check("J local map shows node relations", "KN_00000020 -- USES --> KN_00000040" in hsm, True)
check("J local maps valid Mermaid", [vm.mermaid_errors(v[0]) for v in lm.values() if v], [[], []])
check("J breadcrumb from parent_id chain", re.search(r"^.* → \*\*Duration Model\*\*$", jb["KN:KN-00000040"], re.M).group(0),
      "[Project Home](#project-home) → [Knowledge Map](#knowledge-map) → Machine Learning → [Sequence Models](#kn-00000010) → "
      "[Hidden-State Models](#kn-00000020) → [Duration](#kn-00000032) → **Duration Model**")
check("J secondary membership shown separately", "Also part of: Probabilistic Models" in jb["KN:KN-00000020"], True)
check("J maps carry no lesson text", any("Skor yanlış" in b for k, b in jb.items() if k == "MAP") or any("Skor yanlış" in m[0] for m in lm.values() if m), False)
check("J lesson text once per concept section", all(b.count("Skor yanlış iyi görünür.") == 1 for k, b in jb.items() if k.startswith("KN:")), True)
check("J semantic relationships link to sections", "- **Hidden-State Models** — USES → [Duration Model](#kn-00000040)" in jb["KN:KN-00000020"], True)

# Test K - 07 §V integrity, candidate safety, write failure (spec 33, 34)
check("K 27 V checks", sorted(P.checks), [f"V-{i:02d}" for i in range(1, 28)])
check("K structural / misleading checks FAIL", sorted(c for c, s in P.checks.items() if s == "FAIL"),
      ["V-02", "V-03", "V-04", "V-05", "V-09", "V-10", "V-12", "V-13"])
base = vtext(pd)
vf = (pd.root / VIEW_F)


def crafted(fn):
    vf.write_text(fn(base), encoding="utf-8")
    try:
        return [c for c, _ in vd.integrity(vtext(pd))]
    finally:
        vf.write_text(base, encoding="utf-8")


kn_block = blocks(base)["KN:KN-0000000b"]
check("K V-01 index -> missing section", "V-01" in crafted(lambda t: t.replace(kn_block + "\n\n", "")), True)
check("K V-02 duplicate concept section", "V-02" in crafted(lambda t: t.replace(kn_block, kn_block + "\n\n" + kn_block)), True)
check("K V-03 broken marker pairing", "V-03" in crafted(lambda t: t.replace("<!-- SITL:KN:KN-0000000b:END -->\n", "")), True)
check("K V-03 unknown SITL marker", "V-03" in crafted(lambda t: t.replace("## Learning\n", "## Learning\n<!-- SITL:XX:START -->\n")), True)
check("K V-04 concept ID mismatch", "V-04" in crafted(lambda t: t.replace("### KN-0000000b — ", "### KN-0000000c — ")), True)
check("K V-05 header project mismatch", "V-05" in crafted(lambda t: t.replace(f"project_id={PRJ}", "project_id=PRJ-00000000")), True)
other = "HS-deadbeef"
check("K V-05 HS section from another project", "V-05" in crafted(lambda t: t.replace(hs(1)[3:], other)), True)
check("K V-07 stale record version", "V-07" in crafted(lambda t: t.replace(f"SITL:{hs(1)}:START v=1", f"SITL:{hs(1)}:START v=7")), True)
check("K V-06 STALE shown as Current", "V-06" in crafted(lambda t: t.replace(f"{blocks(t)[hs(1)].splitlines()[4]}",
                                                                              blocks(t)[hs(1)].splitlines()[4].replace("Current", "Needs refresh"))), True)
check("K V-09 unclosed fence", "V-09" in crafted(lambda t: t.replace("#### L1 — Simple Mental Model\n", "#### L1 — Simple Mental Model\n```text\n")), True)
check("K V-10 level-2 heading inside a section", "V-10" in crafted(lambda t: t.replace("#### L1 — Simple Mental Model", "## L1 — Simple Mental Model")), True)
check("K V-11 L4 heading on a Light (L1;L2) concept (an open L4 is also outside its DETAILS primitive: V-25; Learning Path still names L2: V-27)",
      [c for c, _ in ve.integrity(vtext(pe).replace("#### L2 — Mechanism", "#### L4 — Formalism"))], ["V-11", "V-25", "V-27"])
check("K V-14 map node not in graph", "V-14" in crafted(lambda t: t.replace("KN_0000000b[", "KN_0000beef[")), True)
check("K clean view -> no finding", vd.integrity(base), [])
# misleading presentation is repaired section by section
st_text = (pd.root / sm.STATE_F).read_text(encoding="utf-8")
(pd.root / sm.STATE_F).write_text(st_text.replace("| SYNCED |", "| STALE |", 1), encoding="utf-8")
found = vd.integrity(vtext(pd))
check("K state STALE, view Current -> V-06 + V-18 WARNING", found, [("V-06", "WARNING"), ("V-18", "WARNING")])
pre = blocks(vtext(pd))
res = vd.repair()
post = blocks(vtext(pd))
check("K repair rewrites only that HS section (+ index, journey)", (res[1], sorted(k for k in post if pre[k] != post[k])), ("REPAIRED", [hs(1), "INDEX", "JOURNEY"]))
check("K after repair: clean", vd.integrity(vtext(pd)), [])
(pd.root / sm.STATE_F).write_text(st_text, encoding="utf-8")
vd.repair()
# structural FAIL blocks writes; file unchanged
good = vtext(pd)
vf.write_text(good.replace("<!-- SITL:MAP:END -->\n", ""), encoding="utf-8")
bad = vtext(pd)
try:
    vd.update(["INDEX", "MAP"])
    blocked = None
except ViewBlocked as e:
    blocked = str(e)
check("K corrupt view -> update BLOCKED, no write", (blocked, vtext(pd) == bad), ("V-03", True))
check("K corrupt view -> repair refuses (FAIL)", vd.repair()[1], "FAIL")
vf.write_text(good, encoding="utf-8")
# candidate FAIL: a record with an unclosed fence never reaches the view; authoritative sync stays
pk = project("pk", steps=2)
vk = View(P, pk.root)
sync(pk, vk)
k_before = vtext(pk)
pk.step(3, ["src/s3.py"])
try:
    sync(pk, vk, judge={("hs", wu(3)): {"How It Works": "```text\nGirdi → Çıktı"}})
    cand = None
except ViewBlocked as e:
    cand = str(e)
check("K candidate V-09 -> view write refused", (cand, vtext(pk) == k_before), ("V-09", True))
check("K authoritative sync not undone by view failure", {r["work_unit_id"]: r["sync_status"] for r in state_rows(pk.root)}[wu(3)], "SYNCED")
# write failure mid-way restores the pre-image (no half section, no lone marker)
pk.write(f"{sm.SYNC}/records/{sm.record_id(wu(3))}.md", (pk.root / f"{sm.SYNC}/records/{sm.record_id(wu(3))}.md").read_text(encoding="utf-8").replace("```text\nGirdi → Çıktı", "Girdi → Çıktı"))
try:
    vk.update([hs(3), "JOURNEY", "MODEL", "INDEX"], fail_on="INDEX")
    wf = None
except ViewBlocked as e:
    wf = str(e)
check("K injected write error -> pre-image restored", (wf, vtext(pk) == k_before, vk.integrity(vtext(pk), structural_only=True)), ("write error", True, []))
vk.update([hs(3), "JOURNEY", "MODEL", "INDEX"])
check("K retry after failure -> consistent", (vk.integrity(vtext(pk)), vtext(pk) == vk.rebuild()), ([], True))
# foreign file is never overwritten
pf = project("pf")
(pf.root / VIEW_F).parent.mkdir(parents=True, exist_ok=True)
(pf.root / VIEW_F).write_text("# My own notes\n", encoding="utf-8")
vfo = View(P, pf.root)
try:
    sync(pf, vfo)
    fo = None
except ViewBlocked as e:
    fo = str(e)
check("K foreign STAY_IN_THE_LOOP.md -> V-12, not overwritten", (fo, (pf.root / VIEW_F).read_text(encoding="utf-8")), ("V-12", "# My own notes\n"))

# Test L - migration of an existing project (spec 31)
pl = project("pl")
sm.Sync(SP, pl.root).run("")
light(pl, LIGHT_A, "Temporal Leakage", L_LIGHT)
full(pl, FULL_A, L_FULL)
mig_nodes = learning_graph(pl, extra=[node("KN-0000000c", "Walk-Forward Validation", "CONCEPT", "KN-0000000a", "L1; L2; L3; L4", arts=FULL_A)])
write_graph(pl, 3, mig_nodes, [edge("KE-0001", "KN-0000000b", "NEXT", "KN-0000000c")])
learn = pl.root / "docs/learning"
snap = {f.relative_to(learn).as_posix(): sha(f.read_bytes()) for f in learn.rglob("*") if f.is_file()}
check("L existing content, no view -> V-08 WARNING", vl_f := View(P, pl.root).integrity(None), [("V-08", "WARNING")])
vl = View(P, pl.root)
check("L derived repair builds the view", vl.repair()[1], "REBUILT")
after = {f.relative_to(learn).as_posix(): sha(f.read_bytes()) for f in learn.rglob("*") if f.is_file()}
check("L authoritative files untouched (no move / delete)", {k: v for k, v in after.items() if k != "STAY_IN_THE_LOOP.md"}, snap)
check("L migrated view: HS + both concepts + provenance path", (len([k for k in blocks(vtext(pl)) if k.startswith("HS:")]),
                                                                  sorted(k for k in blocks(vtext(pl)) if k.startswith("KN:")),
                                                                  f"(`{FULL_A}`)" in blocks(vtext(pl))["KN:KN-0000000c"]),
      (3, ["KN:KN-0000000b", "KN:KN-0000000c"], True))
check("L migrated view clean", vl.integrity(vtext(pl)), [])

# Test M - one human-facing file for a multi-unit, multi-concept, multi-map project (spec 35)
check("M pilot-like projects: only STAY_IN_THE_LOOP.md is human-facing", [human_files(p.root) for p in (pb, pc, pd, pe, pg, pj, pl)],
      [["STAY_IN_THE_LOOP.md"]] * 7)
check("M no HTML anywhere under docs/learning", [f.name for p in (pb, pd, pg, pj, pl) for f in (p.root / "docs/learning").rglob("*.htm*")], [])
check("M no per-level files", [f.name for p in (pd, pg, pj, pl) for f in (p.root / "docs/learning").rglob("*") if re.search(r"L[0-4]\.md$", f.name)], [])

# Test N - README architecture visualization (spec 44)
readme = (DEV_REPO / "README.md").read_text(encoding="utf-8")
check("N README: How Stay in the Loop Works near the top", 0 < readme.find("## How Stay in the Loop Works") < readme.find("## Install") if "## Install" in readme
      else "## How Stay in the Loop Works" in readme, True)
rm = vm.mermaid_blocks(readme)
check("N README: >= 2 Mermaid diagrams, all closed", (len(rm) >= 2, readme.count("```mermaid") == len(rm)), (True, True))
check("N README: Mermaid static check", [vm.mermaid_errors(b) for b in rm], [[] for _ in rm])
arch = next((b for b in rm if "/stay-in-the-loop sync" in b), "")
check("N README: Human Sync vs Learning branches", [x in arch for x in ("Human Sync", "/stay-in-the-loop sync", "STOP", "Light / Full ULA",
                                                                     "Semantic Graph")], [True] * 5)
inc = next((b for b in rm if "Minimum Required Context" in b), "")
check("N README: incremental Human Sync diagram", [x in inc for x in ("Human Sync State", "Rolling Project Context", "Relevant Previous Sync",
                                                                    "Updated Sync State")], [True] * 4)
check("N README: incremental reuse explained", ("Previously synchronized work is reused." in readme,
                                               "Only new, stale, or dependency-affected work is processed by default." in readme), (True, True))
check("N README: mode table", [bool(re.search(p, readme, re.M)) for p in (r"^\| Mode \| Purpose \| Human Sync \| ULA \| Learning Coverage \|$",
                                                                       r"^\| `/stay-in-the-loop sync` \| .* \| Unchanged \|$",
                                                                       r"^\| `/stay-in-the-loop` \| .* \| Normal workflow \|$")], [True] * 3)
check("N README: single knowledge file + internal state explained", ("docs/learning/STAY_IN_THE_LOOP.md" in readme,
      all(w in readme for w in ("incremental sync", "checkpoints", "integrity", "coverage", "resume"))), (True, True))

# Test P - human-first Human Sync rendering on a realistic research project (09 §5, 07 V-15)
pp = project("pp", steps=8)
vp = View(P, pp.root)
sync(pp, vp, judge={("hs", wu(n)): c for n, c in MF.UNITS.items()})
p0 = vtext(pp)
pb_ = blocks(p0)


def human(block):
    return block.split("<details>", 1)[0].split("\n", 5)[-1]


def record(n):
    return vm.parts_of((pp.root / f"{sm.SYNC}/records/{sm.record_id(wu(n))}.md").read_text(encoding="utf-8"), 2)


def parts_seq(block):
    return [h or b for h, b in re.findall(r"^(?:#### (.+)|\*\*(.+?:)\*\* )", block, re.M)]


check("P full layer order (rich unit)", parts_seq(pb_[hs(1)]), ["Status:", "Tek cümlede:", "Anahtar kavramlar:", "Zihinsel Model", "Neden Önemli?",
      "Why", "What Changed", "Key Decisions", "Open Points", "Evidence", "Record:"])
check("P trace is one collapsed block after the human layer", [(b.count("<details>"), b.count("<summary><strong>Technical Trace</strong></summary>"),
      b.index("#### Neden Önemli?") < b.index("<details>") if "#### Neden Önemli?" in b else True) for k, b in pb_.items() if k.startswith("HS:")], [(1, 1, True)] * 8)
check("P one sentence = record Purpose, shown once", [(pb_[hs(n)].count(record(n)["Purpose"]), f"**Tek cümlede:** {record(n)['Purpose']}" in pb_[hs(n)])
      for n in range(1, 9)], [(1, True)] * 8)
check("P key terms: plain meaning first, internal term second", "**Anahtar kavramlar:** haftalık benzersiz dinleyici sayısı (N) · "
      "haftalık toplam dinleme sayısı (C) · veri yok, sıfır değil (empty ≠ zero)" in pb_[hs(1)], True)
kt3 = re.search(r"^\*\*Anahtar kavramlar:\*\* (.+)$", pb_[hs(3)], re.M).group(1).split(" · ")
check("P term that already carries a symbol: no nested parentheses", kt3[:1], ["tahmin anında bilinebilen bilgi sınırı — prediction-time information boundary (S-B)"])
check("P key terms capped at key_terms_max; rest in More Terms (trace)", (len(kt3), "- geçmişe dönük düzeltilmiş veri (revised data)" in pb_[hs(3)].split("<details>")[1]),
      (5, True))
check("P Mental Model only where the record has one", ["#### Zihinsel Model" in human(pb_[hs(n)]) for n in (1, 2, 3, 7)], [True, True, True, False])
check("P Why It Matters = human downstream meaning, before trace",
      human(pb_[hs(3)]).split("#### Neden Önemli?\n\n")[1].strip(), MF.UNITS[3]["Downstream Impact"])
lost, dup = [], []
for n in range(1, 9):
    rec, blk = record(n), pb_[hs(n)]
    for name, body in rec.items():
        if name in ("Header", "Technical Translation"):
            continue
        for line in vm.shift(body, 2).splitlines():
            if line.strip() and line.strip() not in ("Yok.", "```", "```text") and not set(line) <= set("|-"):
                (lost if blk.count(line) == 0 else dup if blk.count(line) > 1 and len(line) > 12 else []).append(f"{n}:{line[:40]}")
    for a, t in vm.TERM.findall(rec.get("Technical Translation", "").replace("```text", "")):
        if blk.count(f"{a} — {t.strip()}" if "(" in t else f"{a} ({t.strip()})") != 1:
            lost.append(f"{n}:term {a}")
check("P every record line appears exactly once (no loss, no duplicate summary)", (lost, dup), ([], []))
head4 = dict(sm.KV.findall(record(4)["Header"]))
check("P provenance kept: Record line has id, version, work unit, checkpoint",
      f"**Record:** `{head4['record_id']}` v{head4['record_version']} · `{head4['work_unit_id']}` · `{head4['checkpoint']}`" in pb_[hs(4)].split("<details>")[1], True)
check("P evidence table in trace, not in human layer", [("VERIFIED (" in pb_[hs(n)].split("<details>")[1], "VERIFIED" in human(pb_[hs(n)])) for n in (1, 2, 3)],
      [(True, False)] * 3)
quality = {}
for n in MF.TYPES:
    h = human(pb_[hs(n)])
    quality[MF.TYPES[n]] = ("**Tek cümlede:**" in h, len(re.search(r"^\*\*Anahtar kavramlar:\*\* (.+)$", h, re.M).group(1).split(" · ")) >= 2,
                            "#### Neden Önemli?" in h, vm.undefined_symbols(h), len([l for l in h.splitlines() if l.strip()]) <= 15,
                            re.search(r"VERIFIED|INFERRED|UNRESOLVED|checkpoint|git:|HS-", h) is None)
check("P quality: research definition / data audit / freeze answer what, remember, next in the human layer only",
      quality, {t: (True, True, True, [], True, True) for t in MF.TYPES.values()})
check("P human-first symbols defined on first use (N, C, S-B, M(W), W, K(t), TF-03)",
      [vm.undefined_symbols(human(pb_[hs(n)])) for n in (1, 2, 3, 5, 6, 8)], [[]] * 6)
check("P old-style record flagged: undefined IDs in the human layer", vm.undefined_symbols(human(pb_[hs(4)])), ["TF-04", "TF-05", "TF-06"])
check("P symbol rule: bare N flagged; meaning (N) / meaning — M(W) / N = meaning / fenced letters / OPTION words not",
      [vm.undefined_symbols(x) for x in ("N arttı.", "benzersiz dinleyici sayısı (N) arttı. N düştü.", "dinleyici değişimi — M(W)",
                                          "N = benzersiz dinleyici sayısı", "```text\nN → C\n```", "PROBLEM ├── OPTION A", "K(t) = N(t+12)",
                                          "```text\nK(t)\n```", " — S-B")],
      [["N"], [], [], [], [], [], ["K(t)"], ["K(t)"], ["S-B"]])
check("P V-15 WARNING on the old-style section only", vp.integrity(p0), [("V-15", "WARNING")])
learn = pp.root / "docs/learning"
auth = lambda: {f.relative_to(learn).as_posix(): sha(f.read_bytes()) for f in sorted(learn.rglob("*")) if f.is_file() and f.name != "STAY_IN_THE_LOOP.md"}  # noqa: E731
a0 = auth()
check("P V-15 is not repaired by view writes (record is the source)", (vp.repair(), vtext(pp) == p0), (([("V-15", "WARNING")], "NOTHING"), True))
(pp.root / VIEW_F).unlink()
rd = Reader()
vp.repair(rd)
check("P migration: rebuild from existing records reproduces the view", vtext(pp), p0)
check("P authoritative records, state and context unchanged by view writes", auth(), a0)
check("P view rebuild reads no ULA artifact; Human Sync never invokes ULA", ("ARTIFACT" in rd.kinds(), (learn / "passes").exists()), (False, False))
pp.write("src/s5.py", "# step 5 changed\nv2 behaviour\n")
pp.commit("change step 5")
sync(pp, vp, "latest", {("material", wu(5)): "BEHAVIOUR", **{("hs", wu(n)): c for n, c in MF.UNITS.items()}})
p1 = blocks(vtext(pp))
check("P stale: only the status line of that section changes", [a for a, b in zip(pb_[hs(5)].splitlines(), p1[hs(5)].splitlines()) if a != b],
      ["**Status:** Current"])
check("P stale: other sections byte-identical", [k for k in pb_ if k != hs(5) and pb_[k] != p1[k]], ["INDEX", "MODEL", "JOURNEY"])
sync(pp, vp, "", {("hs", wu(n)): c for n, c in MF.UNITS.items()})
p2 = blocks(vtext(pp))
check("P refresh: section rebuilt from record v2, others untouched", (View.spans(vtext(pp))[hs(5)][2]["v"], "**Status:** Current\n" in p2[hs(5)],
      [k for k in p1 if k.startswith("HS:") and k != hs(5) and p1[k] != p2[k]]), ("2", True, []))
pp.write(sm.CONTEXT_F, f"# Project Sync Context\n\n## Header\n\n```text\nproject_id: {PRJ}\n```\n\n{MF.CONTEXT}")
before_model = blocks(vtext(pp))
vp.update(["MODEL"])
m = blocks(vtext(pp))
model = m["MODEL"]
check("P Project in 60 Seconds: heading and human-first order", (model.splitlines()[1], parts_seq(model.split("<details>")[0])),
      ("## Project in 60 Seconds", ["What are we building?", "Where are we now?", "How does it work at the highest level?", "Five things to remember",
                                    "What is still unresolved?"]))
five = model.split("#### Five things to remember\n\n")[1].split("\n\n")[0].splitlines()
check("P five things = invariants first, then active decisions, in one IMPORTANT callout (09 §14)", five, ["> [!IMPORTANT]", "> - Eksik hafta sıfır değil, boştur.",
      "> - Model yalnız tahmin haftasından önce yayımlanmış veriyi görür.", "> - Her özellik aynı activity tanımını kullanır.",
      "> - Ana ölçü benzersiz dinleyici sayısı, toplam dinleme yardımcı.", "> - Hedef 12 haftalık dinleyici artışı."])
check("P technical snapshot collapsed, keeps the rest", (model.count("<summary><strong>Technical Project Snapshot</strong></summary>"),
      parts_seq(model.split("<details>")[1])), (1, ["Architecture", "Components", "Active Decisions", "Dependencies"]))
ctx_lines = [l for l in MF.CONTEXT.splitlines() if l.strip() and not l.startswith(("## ", "```"))]
check("P every context line appears exactly once in the model", [l for l in ctx_lines if model.count(l) != 1], [])
check("P model update touches only MODEL + Project Home (09 §3.1)", [k for k in m if m[k] != before_model[k]], ["INDEX", "MODEL"])
check("P view == rebuild; only V-15 (old-style record) remains", (vtext(pp) == vp.rebuild(), vp.integrity(vtext(pp))), (True, [("V-15", "WARNING")]))

# Test O - protocol vocabulary
check("O authority rules", {k: P.rules[k] for k in ("authority", "read_mode", "write_mode", "on_write_error", "failure_effect")},
      {"authority": "DERIVED", "read_mode": "MARKERS_THEN_SECTION", "write_mode": "SECTION_PATCH", "on_write_error": "RESTORE_PRE_IMAGE",
       "failure_effect": "WARNING"})
check("O structure order", P.order, ["VIEW", "INDEX", "MODEL", "JOURNEY", "HS", "KN", "MAP", "DEBT"])
check("O status lines", P.status_line, {"SYNCED": "Current", "STALE": "Needs refresh"})
check("O HS template parts = 09 §5.1 mapping", P.hs_sections, [v for v, _, _ in P.hs_map])
check("O MODEL template = 09 §3 heading + §5.3 parts", (P.model_template_heading, P.model_sections), (P.model_heading, [v for v, _, _ in P.model_map]))
check("O Light has no L4 source", P.artifact_map["L4 — Formalism"]["LIGHT"], None)
check("O collapsed parts (Boundary is a WARNING callout, 09 §14; Retrieval is practice, 09 §15)", P.collapsed, ["L3", "L4", "Retrieval", "Reference"])
s07 = (SKILL / "references" / "07_INTEGRITY_CHECKS.md").read_text(encoding="utf-8")
check("O 07 §L.1 KNOWLEDGE_VIEW is DERIVED", bool(re.search(r"^\| `KNOWLEDGE_VIEW` \| DERIVED \|", s07, re.M)), True)
check("O 07 §L.3 runs §V", "+ §V + §L checks" in s07, True)
check("O view template has no per-level or HTML file target", re.findall(r"(?:L[0-4]\.md|\.html\b)", (SKILL / "templates" / "KNOWLEDGE_VIEW_TEMPLATE.md").read_text(encoding="utf-8")), [])

# Test Q - readability baseline and rendering contract (09 §13)
pq = project("pq")
vq = View(P, pq.root)
sync(pq, vq)
light(pq, LIGHT_A, "Temporal Leakage", L_LIGHT)
B2_MAP = "## LOCAL MAP — B2 Üretim Döngüsü\n\n```text\nB2.1 Başlangıç\n   ↓\nB2.2 Süre ve emission\n   ↓\nB2.3 Geçiş\n```\n\nDöngüde üç seçim vardır."
B4_MAP = "## LOCAL MAP — B4 Süre Aileleri\n\n```text\nSüre PMF'i\n├── B4.1 Geometric\n└── B4.2 L2 PMF\n```\n\nİki aile aynı yüzeyi doldurur."
full(pq, FULL_A, dict(L_FULL, **{"Local Map": f"{L_FULL['Local Map']}\n\nPencere ileri kayar.\n\n{B2_MAP}\n\n{B4_MAP}"}))
write_graph(pq, 1, learning_graph(pq, extra=[node("KN-0000000c", "Walk-Forward", "CONCEPT", "KN-0000000a", "L1; L2; L3; L4",
                                                  events="LE-LP-20261028-02-01", arts=FULL_A)]),
            [edge("KE-0001", "KN-0000000b", "NEXT", "KN-0000000c"), edge("KE-0002", "KN-0000000c", "USES", "KN-0000000b")])
vq.on_map_sync(None)
q_files = lambda: {f.relative_to(pq.root).as_posix(): sha(f.read_bytes()) for f in sorted(pq.root.rglob("*")) if f.is_file() and ".git" not in f.parts}  # noqa: E731
q0, qt, qg = q_files(), vtext(pq), (pq.root / GRAPH_F).read_text(encoding="utf-8")
qm = RB.metrics(qt, qg, SKILL)
check("Q baseline tool reports exactly the 09 §13.2 metrics", list(qm), P.metrics)
check("Q baseline fixture structure", qm, {
    "lines_total": 308, "lines_visible": 131, "lines_collapsed": 14, "details_blocks": 9, "details_max_depth": 1, "primary_expansions": 0, "hs_units": 3, "kn_concepts": 2,
    "graph_nodes": 4, "graph_edges": 2, "graph_edges_by_relation": "NEXT=1; USES=1", "links_internal": 34, "links_broken": 0,
    "links_from_index": 10, "links_from_hs": 3, "links_from_kn": 9, "kn_without_outgoing_link": 0, "maps_global": 1,
    "maps_local_structured": 4, "maps_local_by_source": "BLOCK=2; CONCEPT_L0=2; GRAPH=0", "maps_local_mermaid": 0,
    "global_map_edges_by_kind": "HIERARCHY=3; NEXT=1; RELATION=1"})
check("Q local map sources = 09 §13.2 source table", [x.split("=")[0] for x in qm["maps_local_by_source"].split("; ")], sorted(P.local_sources))
check("Q existing ASCII LOCAL MAP blocks (HSMM shape) are local maps", re.findall(r"^##### (LOCAL MAP — .+)$", qt, re.M),
      ["LOCAL MAP — B2 Üretim Döngüsü", "LOCAL MAP — B4 Süre Aileleri"])
as_mermaid = qt.replace("##### LOCAL MAP — B2 Üretim Döngüsü\n\n```text", "##### LOCAL MAP — B2 Üretim Döngüsü\n\n```mermaid", 1)
qc = RB.metrics(as_mermaid, qg, SKILL)
check("Q text -> Mermaid conversion is no local map gain", (qc["maps_local_structured"], qc["maps_local_by_source"], qc["maps_local_mermaid"]),
      (4, "BLOCK=2; CONCEPT_L0=2; GRAPH=0", 1))
without_b4 = re.sub(r"^##### LOCAL MAP — B4.*?İki aile aynı yüzeyi doldurur\.\n", "", qt, count=1, flags=re.M | re.S)
check("Q removing a real local map lowers the count", (RB.metrics(without_b4, qg, SKILL)["maps_local_structured"],
      RB.metrics(without_b4, qg, SKILL)["maps_local_by_source"]), (3, "BLOCK=1; CONCEPT_L0=2; GRAPH=0"))
jm = RB.metrics(jt, (pj.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)
check("Q graph Mermaid local maps counted as GRAPH (Test J view)", (jm["maps_local_by_source"], jm["maps_local_mermaid"], jm["maps_local_structured"]),
      (f"BLOCK=0; CONCEPT_L0={jm['kn_concepts']}; GRAPH=2", 2, jm["kn_concepts"] + 2))
check("Q baseline deterministic", RB.metrics(qt, qg, SKILL), qm)
check("Q baseline is read-only", q_files(), q0)
check("Q visible + collapsed + blank + markup lines = total", qm["lines_visible"] + qm["lines_collapsed"] + sum(
      not l.strip() or bool(RB.HIDDEN.match(l)) for l in qt.splitlines()), qm["lines_total"])
broken = qt.replace("](#kn-0000000c)", "](#kn-0000000d)", 1)
check("Q broken link counted", RB.metrics(broken, qg, SKILL)["links_broken"], 1)
check("Q contract: seven reader questions", P.reader_questions, ["Where am I?", "What is this?", "Why does it matter?", "What came before?",
      "What does this depend on?", "Where is this used?", "Where do I go next?"])
content_kinds = [k for k in P.order if k not in ("VIEW", "INDEX")]
check("Q contract: Human Sync and Learning are separate navigation domains",
      (P.domains["HUMAN_SYNC"], P.domains["LEARNING"], sorted(P.domains["HUMAN_SYNC"] + P.domains["LEARNING"]) == sorted(content_kinds)),
      (["MODEL", "JOURNEY", "HS"], ["KN", "MAP", "DEBT"], True))
classes = [r for rs in P.edge_classes.values() for r in rs]
check("Q contract: every graph relation has exactly one class", (sorted(classes), len(classes) == len(set(classes))), (sorted(P.relation_types), True))
check("Q contract: NEXT is navigation only, never dependency", (P.edge_classes["NAVIGATION"], "NEXT" in P.edge_classes["SEMANTIC"]), (["NEXT"], False))
check("Q contract: Markdown view is the only DERIVED layer", {k: v[0] for k, v in P.layers.items() if v[0] != "AUTHORITATIVE"},
      {"Markdown view": "DERIVED"})
check("Q contract: DERIVED layer is the 09 §1 view", P.layers["Markdown view"][1], [Path(P.path).name])
check("Q view == rebuild (rendering unchanged by the contract)", qt, vq.rebuild())

# Test R - Project Home and navigation architecture (09 §3.1, §3.2, §6.3; 07 V-01, V-16, V-17)
pr = project("pr", steps=2)
vr = View(P, pr.root)
sync(pr, vr)
light(pr, LIGHT_A, "x", L_LIGHT)
rn = [node("KN-00000001", "Project Root", "ROOT"),
      node("KN-000000a1", "Estimation", "DOMAIN", "KN-00000001", "L1", arts=LIGHT_A),
      node("KN-000000b1", "Forward Pass", "CONCEPT", "KN-000000a1", "L1; L2", arts=LIGHT_A),
      node("KN-000000b2", "Backward Pass", "CONCEPT", "KN-000000a1", "L1", arts=LIGHT_A),
      node("KN-000000b3", "Smoothing", "CONCEPT", "KN-000000a1", "L1", arts=LIGHT_A)]
r_edges = [edge("KE-0001", "KN-000000b1", "NEXT", "KN-000000b2"), edge("KE-0002", "KN-000000b2", "NEXT", "KN-000000b3"),
           edge("KE-0003", "KN-000000b3", "USES", "KN-000000b1")]
write_graph(pr, 1, rn, r_edges)
vr.on_map_sync(None)
rt = vtext(pr)
rb = blocks(rt)
where = lambda b: b.split("#### Where am I?\n\n", 1)[1].split("\nLearning depth:", 1)[0]  # noqa: E731
r_kn = [k for k in rb if k.startswith("KN:")]
tpl = (SKILL / "templates" / "KNOWLEDGE_VIEW_TEMPLATE.md").read_text(encoding="utf-8")
bold = lambda b: re.findall(r"^\*\*(.+?)\*\*", b, re.M)  # noqa: E731
check("R Project Home is the INDEX entry point", (P.heading["INDEX"], rb["INDEX"].splitlines()[1], vm.slug("Project Home")),
      ("## Project Home", "## Project Home", "project-home"))
check("R Project Home order = template = 09 §3.1", (bold(rb["INDEX"]), bold(tpl.split("<!-- SITL:INDEX:START -->")[1].split("<!-- SITL:INDEX:END -->")[0])),
      (["Start here:", "Human Sync", "Learning", "Knowledge Architecture:", "Open Questions / Learning Debt:"],) * 2)
check("R Project Home links every top-level destination", sorted(set(vm.link_targets(rb["INDEX"])) & set(P.anchor.values())),
      sorted({"project-in-60-seconds", "project-journey", "knowledge-map", "open-learning-debt"} | {vm.slug(v) for v in vr.model_layers(Reader())["HUMAN_VIEWS"]
                                                                                if vm.slug(v) in P.anchor.values()}))
check("R 09 §3.2 heading anchors are the GitHub slugs of their headings", [(a, t) for a, t, s in P.anchor_rows if s == "heading" and vm.slug(t.lstrip("# ")) != a], [])
check("R every Learning Concept exposes Project Home, Knowledge Map and parent in the breadcrumb, no separate Parent line", [k for k in r_kn if not (
      where(rb[k]).startswith("[Project Home](#project-home) → [Knowledge Map](#knowledge-map) → ") and "Parent:" not in where(rb[k]))], [])
check("R conceptual parent = primary parent_id = breadcrumb crumb before the node",
      [re.search(r"^\[Project Home\].* → (.+?) → \*\*[^*]+\*\*$", rb[k], re.M).group(1) for k in r_kn],
      ["Project Root", "[Estimation](#kn-000000a1)", "[Estimation](#kn-000000a1)", "[Estimation](#kn-000000a1)"])
nav_labels = lambda t: [l.split(" — ")[0].split(":")[0][:20] for l in t.splitlines() if l.strip()]  # noqa: E731
check("R Where am I? lines = template = 09 §6.3 (breadcrumb, reading order, also part of, one sentence, depth)",
      (nav_labels(sm.section((SKILL / "references" / "09_KNOWLEDGE_VIEW.md").read_text(encoding="utf-8"), "### 6.3 Breadcrumb and navigation")
                  .split("```text\n", 1)[1].split("```", 1)[0]),
       nav_labels(tpl.split("#### Where am I?\n", 1)[1].split("\n<Local Map", 1)[0])),
      (["[Project Home](#proj", "Reading order", "Also part of", "**In one sentence", "Learning depth"],) * 2)
check("R previous / next from NEXT only, where applicable", [re.findall(r"^Reading order — (.+)$", rb[k], re.M) for k in r_kn],
      [[], ["Next: [Backward Pass](#kn-000000b2)"], ["Previous: [Forward Pass](#kn-000000b1) · Next: [Smoothing](#kn-000000b3)"],
       ["Previous: [Backward Pass](#kn-000000b2)"]])
check("R navigation order is not dependency: USES not in reading order, NEXT not a dependency target",
      ("Smoothing" in where(rb["KN:KN-000000b1"]), vr.dep_keys(vr.sources(), "KN:KN-000000b2"),
       [w for k in r_kn for w in ("REQUIRES", "DEPENDS_ON", "USES", "requires", "depends") if w in where(rb[k])]), (False, [], []))
check("R HS, MAP and DEBT end with the Project Home back link", [k for k in rb if k.split(":")[0] in ("HS", "MAP", "DEBT")
      and rb[k].splitlines()[-2] != "[↑ Project Home](#project-home)"], [])
nav_anchors = {a for a in set(P.anchor.values()) | {k[3:].lower() for k in rb if ":" in k} if a in vm.anchors_of(rt)}
check("R conditional anchor absent -> not linked", ("what-is-still-unresolved" in vm.anchors_of(rt), "#what-is-still-unresolved" in rt), (False, False))
check("R every navigation anchor at most once; linked ones exactly once",
      ([a for a in sorted(set(P.anchor.values()) | nav_anchors) if vm.anchors_of(rt).count(a) > 1],
       [a for a in sorted(set(vm.link_targets(rt))) if vm.anchors_of(rt).count(a) != 1]), ([], []))
check("R no broken internal link; clean view", (RB.metrics(rt, (pr.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["links_broken"], vr.integrity(rt)), (0, []))
check("R anchors deterministic: view == rebuild == rebuild", (rt == vr.rebuild(), vr.rebuild() == vr.rebuild()), (True, True))
# rename: identity unchanged -> anchors unchanged; neighbours re-rendered incrementally
pre_graph = (pr.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pr, 2, [dict(n, canonical_name="Backward Recursion") if n["node_id"] == "KN-000000b2" else n for n in rn], r_edges)
vr.on_map_sync(pre_graph)
r1 = blocks(vtext(pr))
check("R rename keeps every anchor", sorted(set(vm.anchors_of(vtext(pr))) & nav_anchors), sorted(nav_anchors))
check("R rename updates neighbours' reading order", ("Next: [Backward Recursion](#kn-000000b2)" in r1["KN:KN-000000b1"],
      "Previous: [Backward Recursion](#kn-000000b2)" in r1["KN:KN-000000b3"]), (True, True))
check("R rename incremental == rebuild", vtext(pr), vr.rebuild())
# concept added: only the new section, its NEXT neighbour, its parent (local map), MAP and INDEX change
rn2 = [dict(n, canonical_name="Backward Recursion") if n["node_id"] == "KN-000000b2" else n for n in rn] + \
      [node("KN-000000b4", "Posterior Decoding", "CONCEPT", "KN-000000a1", "L1", arts=LIGHT_A)]
pre_graph = (pr.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pr, 3, rn2, r_edges + [edge("KE-0004", "KN-000000b3", "NEXT", "KN-000000b4")])
vr.on_map_sync(pre_graph)
r2 = blocks(vtext(pr))
check("R concept added: changed sections", sorted(k for k in r2 if r1.get(k) != r2[k]), ["INDEX", "KN:KN-000000a1", "KN:KN-000000b3", "KN:KN-000000b4", "MAP"])
check("R concept added: previous / next linked both ways", (re.findall(r"^Reading order — (.+)$", r2["KN:KN-000000b4"], re.M),
      "Next: [Posterior Decoding](#kn-000000b4)" in r2["KN:KN-000000b3"]), (["Previous: [Smoothing](#kn-000000b3)"], True))
check("R concept added incremental == rebuild; clean", (vtext(pr) == vr.rebuild(), vr.integrity(vtext(pr))), (True, []))
# concept removed (SUPERSEDED): neighbours drop it, no navigation link breaks
pre_graph = (pr.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pr, 4, [dict(n, node_status="SUPERSEDED", superseded_by="KN-000000b3") if n["node_id"] == "KN-000000b2" else n for n in rn2],
            r_edges + [edge("KE-0004", "KN-000000b3", "NEXT", "KN-000000b4")])
vr.on_map_sync(pre_graph)
r3 = blocks(vtext(pr))
check("R concept removed: neighbours drop it from reading order", (re.findall(r"^Reading order — (.+)$", r3["KN:KN-000000b1"], re.M),
      re.findall(r"^Reading order — (.+)$", r3["KN:KN-000000b3"], re.M)), ([], ["Next: [Posterior Decoding](#kn-000000b4)"]))
check("R concept removed: Project Home drops it, no broken link", ("#kn-000000b2" in r3["INDEX"], vr.broken_link_keys(vtext(pr), View.spans(vtext(pr)))),
      (False, []))
# integrity: broken, duplicate, wrong parent, invalid previous / next, missing back link
pre_graph = (pr.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pr, 5, rn2, r_edges + [edge("KE-0004", "KN-000000b3", "NEXT", "KN-000000b4")])
vr.on_map_sync(pre_graph)
base_r = vtext(pr)
check("R fixture restored before integrity checks", (base_r == vr.rebuild(), vr.integrity(base_r)), (True, []))
rf = pr.root / VIEW_F


def r_crafted(fn):
    rf.write_text(fn(base_r), encoding="utf-8")
    try:
        return [c for c, _ in vr.integrity(vtext(pr))]
    finally:
        rf.write_text(base_r, encoding="utf-8")


check("R broken anchor in a concept -> V-01", "V-01" in r_crafted(lambda t: t.replace("Next: [Backward Recursion](#kn-000000b2)", "Next: [Backward Recursion](#kn-0000beef)")),
      True)
check("R Project Home anchor gone -> V-01", "V-01" in r_crafted(lambda t: t.replace("## Project Home", "## Home")), True)
R_DUP = ("#### L1 — Simple Mental Model\n\n", "#### L1 — Simple Mental Model\n\n##### Knowledge Map\n\n")  # source heading collides with a navigation anchor
check("R duplicate navigation anchor -> V-16 only", r_crafted(lambda t: t.replace(*R_DUP, 1)), ["V-16"])
check("R wrong parent link -> V-17", r_crafted(lambda t: t.replace("[Estimation](#kn-000000a1) → **Forward Pass**", "[Smoothing](#kn-000000b3) → **Forward Pass**", 1)), ["V-17"])
check("R invalid previous / next -> V-17", r_crafted(lambda t: t.replace("Next: [Backward Recursion](#kn-000000b2)", "Next: [Smoothing](#kn-000000b3)")), ["V-17"])
check("R missing Project Home back link -> V-17", r_crafted(lambda t: t.replace("\n\n[↑ Project Home](#project-home)\n<!-- SITL:DEBT:END", "\n<!-- SITL:DEBT:END")),
      ["V-17"])
rf.write_text(base_r.replace("[Estimation](#kn-000000a1) → **Forward Pass**", "[Smoothing](#kn-000000b3) → **Forward Pass**", 1), encoding="utf-8")
wrong = blocks(vtext(pr))
found, res = vr.repair()
check("R V-17 repair rewrites only the wrong section", (found, res, vtext(pr) == base_r, [k for k in wrong if wrong[k] != blocks(base_r)[k]]),
      ([("V-17", "WARNING")], "REPAIRED", True, ["KN:KN-000000b1"]))
rf.write_text(base_r.replace(*R_DUP, 1), encoding="utf-8")
check("R V-16 not repaired by the view", vr.repair()[1], "NOTHING")
old = base_r.replace("[Project Home](#project-home) → [Knowledge Map](#knowledge-map) → ", "").replace("\n\n[↑ Project Home](#project-home)", "")
old = re.sub(r"\n\n(?:Parent|Reading order) .*(?=\n)|\n\nParent: .*(?=\n)", "", old)
old = re.sub(r"\n\n<!-- SITL:JOURNEY:START -->.*<!-- SITL:JOURNEY:END -->", "", old, flags=re.S)
rf.write_text(old, encoding="utf-8")
old_found = vr.integrity(vtext(pr))
check("R pre-VIS-02 view (no JOURNEY) -> V-01, V-08, V-17, V-20; repair == rebuild", (old_found, vr.repair()[1], vtext(pr) == base_r),
      ([("V-01", "WARNING"), ("V-08", "WARNING"), ("V-17", "WARNING"), ("V-20", "WARNING")], "REPAIRED", True))
# legacy view without DEBT (HSMM shape): zero OPEN debt, repair inserts the structural DEBT destination
legacy = re.sub(r"\n\n<!-- SITL:DEBT:START -->.*<!-- SITL:DEBT:END -->", "", old, flags=re.S)
rf.write_text(legacy, encoding="utf-8")
lg_found, lg_broken = vr.integrity(vtext(pr)), RB.metrics(vtext(pr), (pr.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["links_broken"]
lg_res = vr.repair()[1]
lg = vtext(pr)
check("R legacy view without DEBT / JOURNEY, zero OPEN debt -> V-01, V-08, V-17, V-20; 2 broken links",
      ("SITL:DEBT" in legacy, [d for d in vr.sources()["debts"] if d["debt_status"] == "OPEN"], lg_found, lg_broken),
      (False, [], [("V-01", "WARNING"), ("V-08", "WARNING"), ("V-17", "WARNING"), ("V-20", "WARNING")], 2))
check("R legacy repair inserts DEBT (Yok. + back link); links_broken 0; clean; == rebuild",
      (lg_res, blocks(lg)["DEBT"].splitlines()[1:-1], RB.metrics(lg, (pr.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["links_broken"],
       vr.integrity(lg), lg == base_r),
      ("REPAIRED", ["## Open Learning Debt", "", "Yok.", "", "[↑ Project Home](#project-home)"], 0, [], True))
rf.write_text(base_r, encoding="utf-8")
# empty Learning state
pr0 = project("pr0", steps=1)
vr0 = View(P, pr0.root)
sync(pr0, vr0)
r0 = blocks(vtext(pr0))
check("R empty Learning: Project Home lists Yok., no KN section", ("**Learning** — technical learning. Human Sync ≠ learned.\n\n- Yok." in r0["INDEX"],
      [k for k in r0 if k.startswith("KN:")]), (True, []))
check("R empty Learning: map and debt still navigable; clean", (r0["MAP"].splitlines()[-2], vr0.broken_link_keys(vtext(pr0), View.spans(vtext(pr0))),
      vr0.integrity(vtext(pr0))), ("[↑ Project Home](#project-home)", [], []))

# Test S - block-structured Full ULA CONTENT.md (09 §6.2, HSMM shape) survives VIS-02 migration
BLOCK_A = "docs/learning/passes/LP-20261031-01/ula/LE-LP-20261031-01-01/CONTENT.md"
BLOCK_CONTENT = """```yaml
event_id: LE-LP-20261031-01-01
artifact: CONTENT
artifact_status: COMPLETE
updated_at: 2026-10-31
```

# ULA Learning Content — Explicit-Duration HSMM

<!-- builder note -->

# L0 — Harita

```text
B1 Neden → B2 Döngü
```

# B1 — Neden Gerekli

**Orientation.** Parent: L0. Next: B2.

## L1 — Simple Explanation

HMM süreyi geometrik kabul eder.

## L2 — Mechanism

### Mechanism Map

Kalma kararı ayrı bir dağılımdan gelir.

## L3 — Theory

Geometrik süre hafızasızdır.

## L4 — Math / Formalism

$$P(d) = p(1-p)^{d-1}$$

**Transition.** Şimdi döngüye bakalım.

---

# LOCAL MAP — B2 Üretim Döngüsü

```text
B2.1 Başlangıç
   ↓
B2.2 Süre
```

# B2 — Üretim Döngüsü

**Orientation.** Parent: L0. Previous: B1.

## L1 — Simple Explanation

Model önce rejim, sonra süre seçer.

## L2 — Mechanism

1. Rejim seç.
2. Süre çek.

## L3 — Theory

`A`'nın köşegeni sıfırdır.

## L4 — NO L4 REQUIRED

Bu blok bir döngü tarifidir.

**Transition.** Event 02 çıkarımı sorar.

---

# Retrieval Check

1. Kalma kararı nerede?

# R — Reference

- GENERAL THEORY: explicit-duration HSMM.

# Learning Integrity Check

internal audit text
"""
ps = project("ps", steps=1)
vs = View(P, ps.root)
sync(ps, vs)
light(ps, LIGHT_A, "x", L_LIGHT)
ps.write(BLOCK_A, BLOCK_CONTENT)
write_graph(ps, 1, [node("KN-00000001", "HSMM Study", "ROOT"),
                    node("KN-000000c1", "Explicit-Duration HSMM", "CONCEPT", "KN-00000001", "L1; L2; L3; L4", arts=BLOCK_A, events="LE-LP-20261031-01-01"),
                    node("KN-000000c2", "Duration Lattice", "CONCEPT", "KN-00000001", "L1", arts=LIGHT_A)],
            [edge("KE-0001", "KN-000000c1", "NEXT", "KN-000000c2")])
vs.on_map_sync(None)
st = vtext(ps)
sb = blocks(st)["KN:KN-000000c1"]
part = lambda b, name: b.split(name, 1)[1].split("\n\n#### ", 1)[0].split("\n</details>", 1)[0]  # noqa: E731
check("S block-structured Full: parts in 09 §6.1 order", re.findall(r"^(?:#### |<summary><strong>)(.+?)(?:</strong></summary>)?$", sb, re.M),
      ["Where am I?", "Semantic Relationships", "Learning Path", "L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism", "L3 — Theory", "L4 — Formalism",
       "Retrieval", "Reference"])
check("S L0 = L0 body + LOCAL MAP blocks", part(sb, "#### L0 — Map\n\n"),
      "```text\nB1 Neden → B2 Döngü\n```\n\n##### LOCAL MAP — B2 Üretim Döngüsü\n\n```text\nB2.1 Başlangıç\n   ↓\nB2.2 Süre\n```")
check("S level part gathers every block under ##### <block>", part(sb, "#### L1 — Simple Mental Model\n\n"),
      "##### B1 — Neden Gerekli\n\nHMM süreyi geometrik kabul eder.\n\n##### B2 — Üretim Döngüsü\n\nModel önce rejim, sonra süre seçer.")
check("S nested level sub-heading shifted under the block", "##### B1 — Neden Gerekli\n\n###### Mechanism Map\n\nKalma kararı" in sb, True)
check("S NO L4 REQUIRED kept as first body line", part(sb, "<summary><strong>L4 — Formalism</strong></summary>\n\n"),
      "###### B1 — Neden Gerekli\n\n$$P(d) = p(1-p)^{d-1}$$\n\n###### B2 — Üretim Döngüsü\n\nNO L4 REQUIRED.\n\nBu blok bir döngü tarifidir.\n")
check("S Retrieval Check and R — Reference projected", ("1. Kalma kararı nerede?" in sb, "- GENERAL THEORY: explicit-duration HSMM." in sb), (True, True))
check("S title, comments, Orientation, Transition, Integrity Check not shown",
      [w for w in ("ULA Learning Content", "builder note", "**Orientation.**", "**Transition.**", "internal audit text") if w in st], [])
src_lines = [l for blk in re.split(r"^# ", BLOCK_CONTENT, flags=re.M) if re.match(r"(B\d|L0|LOCAL MAP|Retrieval|R —)", blk)
             for l in blk.splitlines()[1:] if l.strip() and l != "---" and not l.startswith(("#", "**Orientation.**", "**Transition.**"))]
check("S every learning line of the artifact is in the KN section", [l for l in src_lines if l not in sb.splitlines()], [])
check("S block view clean; == rebuild", (vs.integrity(st), st == vs.rebuild()), ([], True))
# pre-VIS-02 view of the same project, also without DEBT: repair adds navigation, keeps the learning body
learn_body = lambda t: blocks(t)["KN:KN-000000c1"].split("\nLearning depth:", 1)[1]  # noqa: E731
s_old = st.replace("[Project Home](#project-home) → [Knowledge Map](#knowledge-map) → ", "").replace("\n\n[↑ Project Home](#project-home)", "")
s_old = re.sub(r"\n\n(?:Parent|Reading order) .*(?=\n)", "", s_old)
s_old = re.sub(r"\n\n<!-- SITL:JOURNEY:START -->.*<!-- SITL:JOURNEY:END -->", "", s_old, flags=re.S)
s_old = re.sub(r"\n\n<!-- SITL:DEBT:START -->.*<!-- SITL:DEBT:END -->", "", s_old, flags=re.S)
(ps.root / VIEW_F).write_text(s_old, encoding="utf-8")
s_found = [c for c, _ in vs.integrity(vtext(ps))]
s_res = vs.repair()[1]
s_new = vtext(ps)
check("S pre-VIS-02 Full ULA view -> V-01, V-08, V-17, V-20", s_found, ["V-01", "V-08", "V-17", "V-20"])
check("S migration keeps the learning body, adds navigation; clean; == rebuild",
      (s_res, learn_body(s_new) == learn_body(s_old), "\nReading order — Next: [Duration Lattice](#kn-000000c2)\n" in s_new,
       RB.metrics(s_new, (ps.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["links_broken"], vs.integrity(s_new), s_new == st),
      ("REPAIRED", True, True, 0, [], True))

# Test T - Project Journey (09 §5.4; 07 V-08, V-18): Human Sync authority fixtures written with the sync model's own writers
CP = "git:000000000000"


def hs_authority(repo, units):
    """Human Sync state + records. units: (step id, label, sync_status, Purpose). Downstream Impact carries a claim the journey must not use."""
    rows = []
    for seq, (step, label, status, purpose) in enumerate(units, 1):
        wid = f"phase-doc:docs/{step.lower()}_report.md#{step}"
        rid = "-" if status == "UNSYNCED" else sm.record_id(wid)
        rows.append({c: "-" for c in SP.state_cols} | {"work_unit_id": wid, "seq": seq, "label": label, "sync_status": status, "record_id": rid,
                                                        "record_version": "-" if rid == "-" else 1, "checkpoint": CP, "synced_at": "2026-11-05"})
        if rid != "-":
            head = {"record_id": rid, "project_id": PRJ, "work_unit_id": wid, "record_version": 1, "checkpoint": CP, "updated_at": "2026-11-05"}
            repo.write(f"{sm.SYNC}/records/{rid}.md", sm.render_record(SP, head, {"Purpose": purpose, "Downstream Impact": f"{label} bu yüzden sonrakini başlattı."}))
    repo.write(sm.STATE_F, sm.render_state(SP, PRJ, rows))
    return rows


def journey(units, name):
    repo = project(name, steps=0)
    rows = hs_authority(repo, units)
    v = View(P, repo.root)
    text = v.rebuild()
    return repo, v, rows, blocks(text)["JOURNEY"], text


def purpose(label):
    return f"{label} problemi vardı → {label} işlemi yapıldı → {label} sonucu oluştu"


def nodes_of(block):
    return re.findall(r"^(  - Revision: |- )\[([^\]]+)\]\((#[^)]+)\) — (.+)$", block, re.M)


MARKS = re.compile(r" · (?:Needs refresh|\*\*Current position\*\*|revision of \S+)")
unbold = lambda s: s.replace("**", "")  # noqa: E731

seq_units = [(f"S{i}", f"Adım {i}", "SYNCED", purpose(f"S{i}")) for i in range(1, 4)]
pt, vt, rows_t, jt, tt = journey(seq_units, "pt")
check("T sequential: one top-level node per unit, seq order, no revision", [(p, l) for p, l, _, _ in nodes_of(jt)],
      [("- ", "Adım 1"), ("- ", "Adım 2"), ("- ", "Adım 3")])
check("T node = Problem → Action → **Result** from the record Purpose", nodes_of(jt)[0][3], "S1 problemi vardı → S1 işlemi yapıldı → **S1 sonucu oluştu**")
check("T every node links its own HS section; anchors exist", ([h for _, _, h, _ in nodes_of(jt)], [h[1:] in vm.anchors_of(tt) for _, _, h, _ in nodes_of(jt)]),
      ([f"#{r['record_id'].lower()}" for r in rows_t], [True] * 3))
check("T current position = 08 §3.2 position (exactly one, last seq)", [l for _, l, _, t in nodes_of(jt) if t.endswith("· **Current position**")], ["Adım 3"])
check("T Project Home links the journey; journey returns home; clean", ("[Project Journey](#project-journey)" in blocks(tt)["INDEX"],
      jt.splitlines()[-2], vt.integrity(tt), RB.metrics(tt, "", SKILL)["links_broken"]), (True, "[↑ Project Home](#project-home)", [], 0))
spec_fmt = (SKILL / "references" / "09_KNOWLEDGE_VIEW.md").read_text(encoding="utf-8").split("### 5.4 Project Journey", 1)[1].split("```text\n", 1)[1].split("```", 1)[0]
tpl_j = tpl.split("<!-- SITL:JOURNEY:START -->\n", 1)[1].split("<!-- SITL:JOURNEY:END -->", 1)[0]
check("T template JOURNEY block = 09 §5.4 format", tpl_j, spec_fmt)
check("T journey sits between MODEL and Human Sync (09 §3 order)", tt.index("SITL:MODEL:END") < tt.index("SITL:JOURNEY:START") < tt.index("## Human Sync"), True)

rev_units = [("Q1", "Kurulum (Q1)", "SYNCED", purpose("Q1")), ("Q2", "Test (Q2)", "SYNCED", purpose("Q2")),
             ("Q2-R1", "Test düzeltmesi (Q2-R1)", "SYNCED", purpose("Q2-R1")), ("Q3", "Ayırma (Q3)", "SYNCED", purpose("Q3"))]
_, _, _, jr_, _ = journey(rev_units, "ptr")
check("T revisions: R unit nested under its parent, visually distinct", [(p, l) for p, l, _, _ in nodes_of(jr_)],
      [("- ", "Kurulum (Q1)"), ("- ", "Test (Q2)"), ("  - Revision: ", "Test düzeltmesi (Q2-R1)"), ("- ", "Ayırma (Q3)")])

stale_units = [rev_units[0], ("Q2", "Test (Q2)", "STALE", purpose("Q2")), rev_units[2]]
_, _, _, js, _ = journey(stale_units, "pts")
check("T stale unit: Needs refresh marker, still once; current on last seq", [(l, t.split("** · ", 1)[1]) for _, l, _, t in nodes_of(js)
      if "** · " in t], [("Test (Q2)", "Needs refresh"), ("Test düzeltmesi (Q2-R1)", "**Current position**")])

gap_units = [("Q1", "Kurulum (Q1)", "SYNCED", purpose("Q1")), ("Q2-R1", "Test düzeltmesi (Q2-R1)", "SYNCED", purpose("Q2-R1")),
             ("Q3", "Ayırma (Q3)", "SYNCED", purpose("Q3"))]
_, _, _, jg, _ = journey(gap_units, "ptg")
check("T missing intermediate phase: no Q2 invented; orphan revision top-level, marked", ([(p, l) for p, l, _, _ in nodes_of(jg)],
      "Q2)" in jg.replace("Q2-R1)", ""), "· revision of Q2" in jg), ([("- ", "Kurulum (Q1)"), ("- ", "Test düzeltmesi (Q2-R1)"), ("- ", "Ayırma (Q3)")], False, True))
uns_units = [gap_units[0], ("Q2", "Test (Q2)", "UNSYNCED", "-"), gap_units[1], gap_units[2]]
_, _, _, ju, _ = journey(uns_units, "ptu")
check("T UNSYNCED parent: not a node, listed once as not yet synced; revision stays top-level",
      ([l for _, l, _, _ in nodes_of(ju)], re.findall(r"^Not yet synced: .*$", ju, re.M), "· revision of Q2" in ju),
      (["Kurulum (Q1)", "Test düzeltmesi (Q2-R1)", "Ayırma (Q3)"], ["Not yet synced: Test (Q2)"], True))

multi_units = [("Q4", "Pipeline (Q4)", "SYNCED", purpose("Q4")), ("Q5", "Rapor (Q5)", "SYNCED", purpose("Q5")),
               ("Q4-R1", "Komutlar (Q4-R1)", "SYNCED", purpose("Q4-R1")), ("Q4-R2", "Çıktılar (Q4-R2)", "SYNCED", purpose("Q4-R2")),
               ("Q4-R3", "Metrikler (Q4-R3)", "SYNCED", purpose("Q4-R3"))]
pm, vm_, rows_m, jm, tm = journey(multi_units, "ptm")
check("T multiple revisions share one parent (even after a later phase); seq order inside the group",
      [(p, l) for p, l, _, _ in nodes_of(jm)],
      [("- ", "Pipeline (Q4)"), ("  - Revision: ", "Komutlar (Q4-R1)"), ("  - Revision: ", "Çıktılar (Q4-R2)"), ("  - Revision: ", "Metrikler (Q4-R3)"),
       ("- ", "Rapor (Q5)")])
_, _, _, jrr, _ = journey([("Q4", "Pipeline (Q4)", "SYNCED", purpose("Q4")), ("Q4-R1-R1", "Ek düzeltme (Q4-R1-R1)", "SYNCED", purpose("Q4-R1-R1")),
                           ("Q4-R2", "Çıktılar (Q4-R2)", "SYNCED", purpose("Q4-R2")), ("Q4-R2-R1", "Çıktı düzeltmesi (Q4-R2-R1)", "SYNCED", purpose("Q4-R2-R1"))], "ptrr")
check("T revision of a revision groups under the root node, also when the middle unit is absent", [(p, l, "revision of" in t) for p, l, _, t in nodes_of(jrr)],
      [("- ", "Pipeline (Q4)", False), ("  - Revision: ", "Ek düzeltme (Q4-R1-R1)", False), ("  - Revision: ", "Çıktılar (Q4-R2)", False),
       ("  - Revision: ", "Çıktı düzeltmesi (Q4-R2-R1)", False)])
check("T current position may be a revision (highest seq)", [l for _, l, _, t in nodes_of(jm) if "**Current position**" in t], ["Metrikler (Q4-R3)"])
check("T every synced unit exactly once", sorted(l for _, l, _, _ in nodes_of(jm)), sorted(r["label"] for r in rows_m))
records = {f"#{r['record_id'].lower()}": (r["label"], purpose(r["work_unit_id"].split("#")[1])) for r in rows_m}
check("T no unsupported claim: each node = label + record Purpose + fixed markers only",
      [l for _, l, h, t in nodes_of(jm) if (l, unbold(MARKS.sub("", t))) != records[h]], [])
check("T Downstream Impact claim never enters the journey", "bu yüzden" in jm, False)
odd = [("X1", "Serbest (X1)", "SYNCED", "Tek cümlelik amaç, ok yok"), ("X2", "İki ok (X2)", "SYNCED", "a → b → c → d")]
_, _, _, jo, _ = journey(odd, "pto")
check("T Purpose not Problem → Action → Result: written as is, nothing bolded or split", [t.split(" · ")[0] for _, _, _, t in nodes_of(jo)],
      ["Tek cümlelik amaç, ok yok", "a → b → c → d"])
_, _, _, j0, t0 = journey([("Q1", "Kurulum (Q1)", "UNSYNCED", "-")], "pt0")
check("T no synced unit: Yok., Not yet synced, back link; clean", (j0.splitlines()[3:8], vm_.integrity(tm)),
      (["Yok.", "", "Not yet synced: Kurulum (Q1)", "", "[↑ Project Home](#project-home)"], []))
check("T 02 §4 step ID per source", [vm.step_id(w) for w in ("phase-doc:docs/a.md#18Q-4-R1", "jira:ABC-44", "user:cache-redesign")],
      ["18Q-4-R1", "ABC-44", "cache-redesign"])
# derived only from Human Sync: graph, queue and context changes leave the journey unchanged
vm_.f.write_text(tm, encoding="utf-8")
write_graph(pm, 1, [node("KN-00000001", "Root", "ROOT")], [])
pm.write(sm.CONTEXT_F, "# Project Sync Context\n\n## Current Position\n\n- Başka bir konum\n\n## Active Decisions\n\n- Uydurma karar\n")
t_ind = vm_.rebuild()
check("T journey independent of graph and context (MODEL changes, JOURNEY does not)",
      (blocks(t_ind)["JOURNEY"] == jm, blocks(t_ind)["MODEL"] != blocks(tm)["MODEL"], "Uydurma karar" in blocks(t_ind)["JOURNEY"]), (True, True, False))
# integrity: V-18 for wrong order / missing link / missing current; repair rewrites only JOURNEY
tm = vm_.rebuild()
vm_.f.write_text(tm, encoding="utf-8")


def t_crafted(fn):
    vm_.f.write_text(fn(tm), encoding="utf-8")
    try:
        return [c for c, _ in vm_.integrity(vm_.f.read_text(encoding="utf-8"))]
    finally:
        vm_.f.write_text(tm, encoding="utf-8")


lines_m = jm.splitlines()
swap = "\n".join(lines_m[:3] + [lines_m[7], lines_m[4], lines_m[5], lines_m[6], lines_m[3]] + lines_m[8:])
check("T wrong order -> V-18", t_crafted(lambda t: t.replace(jm, swap)), ["V-18"])
check("T revision ungrouped -> V-18", t_crafted(lambda t: t.replace("  - Revision: [Komutlar", "- [Komutlar")), ["V-18"])
check("T current position lost -> V-18", t_crafted(lambda t: t.replace(" · **Current position**", "")), ["V-18"])
check("T broken HS link in the journey -> V-01 + V-18", t_crafted(lambda t: t.replace(jm, jm.replace(f"]({nodes_of(jm)[0][2]})", "](#hs-0000beef)", 1))),
      ["V-01", "V-18"])
check("T invented journey line -> V-18", t_crafted(lambda t: t.replace("\n\n[↑ Project Home](#project-home)\n<!-- SITL:JOURNEY:END",
      "\n- [Pipeline (Q4)](#" + rows_m[0]["record_id"].lower() + ") — karar alındı\n\n[↑ Project Home](#project-home)\n<!-- SITL:JOURNEY:END")), ["V-18"])
vm_.f.write_text(tm.replace(jm, swap), encoding="utf-8")
pre_b = blocks(vm_.f.read_text(encoding="utf-8"))
t_res = vm_.repair()
post_b = blocks(vm_.f.read_text(encoding="utf-8"))
check("T V-18 repair rewrites only JOURNEY; == rebuild", (t_res, sorted(k for k in post_b if pre_b[k] != post_b[k]), vm_.f.read_text(encoding="utf-8") == tm),
      (([("V-18", "WARNING")], "REPAIRED"), ["JOURNEY"], True))
# legacy view (no JOURNEY): V-08, repair inserts it after MODEL
vm_.f.write_text(re.sub(r"\n\n<!-- SITL:JOURNEY:START -->.*<!-- SITL:JOURNEY:END -->", "", tm, flags=re.S), encoding="utf-8")
t_leg = [c for c, _ in vm_.integrity(vm_.f.read_text(encoding="utf-8"))]
check("T legacy view without JOURNEY -> V-01, V-08; repair inserts it; == rebuild", (t_leg, vm_.repair()[1], vm_.f.read_text(encoding="utf-8") == tm),
      (["V-01", "V-08"], "REPAIRED", True))
# journey failure never touches Human Sync authority; view pre-image restored
auth_t = {f.relative_to(pm.root).as_posix(): sha(f.read_bytes()) for f in sorted((pm.root / sm.SYNC).rglob("*")) if f.is_file()}
vm_.f.write_text(tm.replace(jm, swap), encoding="utf-8")
before_fail = vm_.f.read_bytes()
try:
    vm_.update(["JOURNEY", "INDEX"], fail_on="JOURNEY")
    t_err = None
except ViewBlocked as e:
    t_err = str(e)
check("T journey write failure: view pre-image restored, Human Sync state + records unchanged",
      (t_err, vm_.f.read_bytes() == before_fail, {f.relative_to(pm.root).as_posix(): sha(f.read_bytes()) for f in sorted((pm.root / sm.SYNC).rglob("*")) if f.is_file()} == auth_t),
      ("write error", True, True))
# real sync run: the 09 §8 trigger keeps the journey current incrementally
pj_ = project("ptj", steps=3)
vj_ = View(P, pj_.root)
sync(pj_, vj_)
jj = blocks(vtext(pj_))["JOURNEY"]
check("T real sync: journey written by the sync trigger; incremental == rebuild", ([l for _, l, _, _ in nodes_of(jj)], "**Current position**" in jj.splitlines()[5],
      vtext(pj_) == vj_.rebuild()), (["Step 1", "Step 2", "Step 3"], True, True))

# Test U - semantic Knowledge Map (09 §7.1, §7.3, §13.4; 07 V-19, V-20; CLS-5 / VIS-04)
ROOT_U = "KN-00000001"


def cnode(nid, name, parent=ROOT_U, depth="L1", **kw):
    return node(nid, name, parent=parent, depth=depth, arts=LIGHT_A if depth != "-" else "-", **kw)


def u_view(name, nodes, edges):
    pu = project(name, steps=1)
    light(pu, LIGHT_A, "x", L_LIGHT)
    write_graph(pu, 1, [node(ROOT_U, "Project Root", "ROOT")] + nodes, edges)
    v = View(P, pu.root)
    v.update([])
    return pu, v, blocks(vtext(pu))["MAP"]


def mer(block):
    return vm.mermaid_blocks(block + "\n")[0]


def drawn(block):
    """Labelled Mermaid edges as (source, style, relation, target) node-ID tuples."""
    return [(f"KN-{s}", st, r, f"KN-{t}") for s, st, r, t in re.findall(r"^    KN_([0-9a-f]{8}) (--|-\.) ([A-Z_]+) (?:-->|\.->) KN_([0-9a-f]{8})$", mer(block), re.M)]


def line(block, head):
    return next((l for l in block.splitlines() if l.startswith(head)), None)


def items(block, head):
    """'- ...' lines under a bold list header."""
    part = block.split(head, 1)[1] if head in block else ""
    return [l for l in part.split("\n\n", 2)[1].splitlines() if l.startswith("- ")] if part else []


A, B, C, D, E = "KN-000000a1", "KN-000000a2", "KN-000000a3", "KN-000000a4", "KN-000000a5"
# simple chain
pu1, vu1, m1 = u_view("pu1", [cnode(A, "Alpha"), cnode(B, "Beta"), cnode(C, "Gamma")],
                      [edge("KE-0001", A, "USES", B), edge("KE-0002", B, "USES", C), edge("KE-0003", A, "NEXT", B), edge("KE-0004", B, "NEXT", C)])
check("U chain: semantic edges drawn solid + labelled, source → target, edge_id order",
      [d for d in drawn(m1) if d[1] == "--"], [(A, "--", "USES", B), (B, "--", "USES", C)])
check("U chain: NEXT drawn dotted only, never as a dependency", ([d for d in drawn(m1) if d[2] == "NEXT"], "-- NEXT -->" in m1),
      ([(A, "-.", "NEXT", B), (B, "-.", "NEXT", C)], False))
check("U chain: hierarchy = primary parent_id, unlabelled", re.findall(r"^    KN_(\w+) --> KN_(\w+)$", mer(m1), re.M),
      [("00000001", "000000a1"), ("00000001", "000000a2"), ("00000001", "000000a3")])
check("U chain: Mermaid static check", vm.mermaid_errors(mer(m1)), [])
check("U chain: Relationships list = semantic edges with section links",
      items(m1, "**Relationships:**"), ["- [Alpha](#kn-000000a1) — USES → [Beta](#kn-000000a2)", "- [Beta](#kn-000000a2) — USES → [Gamma](#kn-000000a3)"])
check("U chain: Reading order is one chain, marked navigation only",
      (items(m1, "**Reading order**"), "**Reading order** (navigation only, not a dependency):" in m1),
      (["- [Alpha](#kn-000000a1) → [Beta](#kn-000000a2) → [Gamma](#kn-000000a3)"], True))
check("U chain: NEXT never listed as a relationship", any("NEXT" in l for l in items(m1, "**Relationships:**")), False)
check("U legend = drawn edge kinds from 09 §7.1, in table order", line(m1, "**Legend:**"),
      "**Legend:** `-->` primary parent · `-- <RELATION> -->` semantic relation, source → target · `-. <RELATION> .->` reading order only, not a dependency")
check("U lines in 09 §7.1 order", [h for h in P.map_lines if h in m1], ["**Legend:**", "**Concepts:**", "**Relationships:**", "**Reading order**"])
check("U chain: view clean; incremental == rebuild; render deterministic", (vu1.integrity(vtext(pu1)), vtext(pu1) == vu1.rebuild(),
      vu1.render_map(vu1.sources()) == vu1.render_map(vu1.sources())), ([], True, True))
check("U map carries no lesson / meaning text", ("Kısa anlam" in m1, "Rol." in m1, "Skor yanlış" in m1), (False, False, False))
# shared dependency
_, _, m2 = u_view("pu2", [cnode(A, "Alpha"), cnode(B, "Beta"), cnode(C, "Core")],
                  [edge("KE-0001", A, "DEPENDS_ON", C), edge("KE-0002", B, "DEPENDS_ON", C)])
check("U shared dependency: both edges into the shared target", drawn(m2), [(A, "--", "DEPENDS_ON", C), (B, "--", "DEPENDS_ON", C)])
check("U no navigation edges: no Reading order line, legend without NEXT", ("**Reading order**" in m2, "reading order only" in m2), (False, False))
# multiple parents: primary parent_id + secondary PART_OF
pu3, vu3, m3 = u_view("pu3", [cnode(A, "Alpha"), cnode(B, "Beta"), cnode(D, "Delta", parent=A)], [edge("KE-0001", D, "PART_OF", B)])
check("U multiple parents: primary --> from parent_id, secondary -- PART_OF -->",
      ("    KN_000000a1 --> KN_000000a4" in m3, drawn(m3), "    KN_000000a2 --> KN_000000a4" in m3), (True, [(D, "--", "PART_OF", B)], False))
check("U multiple parents: legend shows also part of; Relationships lists PART_OF",
      ("`-- PART_OF -->` also part of" in m3, items(m3, "**Relationships:**")), (True, ["- [Delta](#kn-000000a4) — PART_OF → [Beta](#kn-000000a2)"]))
check("U multiple parents: breadcrumb unchanged (primary only), Also part of kept",
      ("→ [Alpha](#kn-000000a1) → **Delta**" in blocks(vtext(pu3))["KN:KN-000000a4"], "Also part of: [Beta](#kn-000000a2)" in blocks(vtext(pu3))["KN:KN-000000a4"]),
      (True, True))
# evidence + comparison (stored token COMPARED_WITH)
_, _, m4 = u_view("pu4", [cnode(A, "Model"), cnode(B, "Test"), cnode(C, "Rival")],
                  [edge("KE-0001", B, "EVIDENCE_FOR", A), edge("KE-0002", A, "COMPARED_WITH", C)])
check("U evidence: direction source (evidence) → target (claim)", drawn(m4)[0], (B, "--", "EVIDENCE_FOR", A))
check("U comparison: stored COMPARED_WITH drawn; no COMPARES_WITH / EVALUATED_BY anywhere",
      (drawn(m4)[1], "COMPARES_WITH" in m4, "EVALUATED_BY" in m4), ((A, "--", "COMPARED_WITH", C), False, False))
check("U vocabulary unchanged: 12 tokens, COMPARED_WITH in, COMPARES_WITH / EVALUATED_BY out",
      (len(P.relation_types), "COMPARED_WITH" in P.relation_types, "COMPARES_WITH" in P.relation_types, "EVALUATED_BY" in P.relation_types), (12, True, False, False))
check("U every SEMANTIC relation of 09 §13.4 has the semantic style; NAVIGATION the dotted style",
      (sorted(P.edge_classes["SEMANTIC"] + P.edge_classes["NAVIGATION"] + ["PART_OF"]) == sorted(P.relation_types),
       [m for r, _, m, _ in P.map_edges]), (True, ["-->", "-- PART_OF -->", "-- <RELATION> -->", "-. <RELATION> .->"]))
# allowed DEPENDS_ON cycle
pu5, vu5, m5 = u_view("pu5", [cnode(A, "Alpha"), cnode(B, "Beta")], [edge("KE-0001", A, "DEPENDS_ON", B), edge("KE-0002", B, "DEPENDS_ON", A)])
check("U DEPENDS_ON cycle allowed: both edges drawn, no orphan, view clean",
      (drawn(m5), "**Orphan concepts:**" in m5, vu5.integrity(vtext(pu5))), ([(A, "--", "DEPENDS_ON", B), (B, "--", "DEPENDS_ON", A)], False, []))
# orphans vs depth-omitted nodes
S_, X, Y, Z, W, G1, G2, G3 = "KN-000000b0", "KN-000000b1", "KN-000000b2", "KN-000000b3", "KN-000000b4", "KN-000000c1", "KN-000000c2", "KN-000000c3"
pu6, vu6, m6 = u_view("pu6", [cnode(G1, "Level One"), cnode(G2, "Level Two", parent=G1), cnode(G3, "Level Three", parent=G2),
                              cnode(S_, "Old Parent", status="SUPERSEDED"), cnode(X, "Unplaced", parent="-"), cnode(Y, "Lost", parent="KN-0000dead"),
                              cnode(Z, "Stranded", parent=S_), cnode(W, "Under Unplaced", parent=X)], [])
check("U orphans: unplaced, missing parent, superseded parent, orphan ancestor; deep valid node not orphan", line(m6, "**Orphan concepts:**"),
      "**Orphan concepts:** [Unplaced](#kn-000000b1) (unplaced) · [Lost](#kn-000000b2) (missing parent) · [Stranded](#kn-000000b3) (superseded parent) · "
      "[Under Unplaced](#kn-000000b4) (orphan ancestor)")
check("U depth-omitted node is a deeper concept, not an orphan", ("Level Three" in line(m6, "**Orphan concepts:**"), "KN_000000c3" in m6,
      line(m6, "**Deeper concepts:**"), items(m6, "**Deeper concepts:**")),
      (False, False, "**Deeper concepts:** 1 not drawn (map depth 2, at most 30 nodes), by primary parent:", ["- [Level Two](#kn-000000c2) → [Level Three](#kn-000000c3)"]))
check("U orphans -> V-19 (report only); repair leaves the view unchanged", ([c for c, _ in vu6.integrity(vtext(pu6))], vu6.repair()[1]), (["V-19"], "NOTHING"))
_, vu7, m7 = u_view("pu7", [cnode(A, "Alpha", parent=B), cnode(B, "Beta", parent=A)], [])
check("U prohibited hierarchy cycle: detected, both marked hierarchy cycle", line(m7, "**Orphan concepts:**"),
      "**Orphan concepts:** [Alpha](#kn-000000a1) (hierarchy cycle) · [Beta](#kn-000000a2) (hierarchy cycle)")
check("U orphan state table = 09 §7.3", sorted(P.orphan), sorted(["UNPLACED", "MISSING_PARENT", "SUPERSEDED_PARENT", "CYCLE", "ORPHAN_ANCESTOR"]))
# nodes without a concept section; SUPERSEDED and missing endpoints; duplicate edge
pu8, vu8, m8 = u_view("pu8", [cnode(A, "Alpha"), cnode(B, "Owed", depth="-", status="DEBT"), cnode(C, "Not Yet", depth="-"),
                              cnode(D, "Gone", status="SUPERSEDED")],
                      [edge("KE-0001", A, "USES", C), edge("KE-0002", A, "USES", C), edge("KE-0003", A, "USES", D), edge("KE-0004", A, "REQUIRES", "KN-0000dead"),
                       edge("KE-0005", C, "REQUIRES", B)])
check("U Concepts: link only where a KN section exists; root / DEBT / no section marked, no invented anchor", line(m8, "**Concepts:**"),
      "**Concepts:** Project Root (root) · [Alpha](#kn-000000a1) · Owed (DEBT) · Not Yet (no section)")
check("U no link to a node without a section; links resolve", (re.findall(r"\(#(kn-[0-9a-f]+)\)", m8), vu8.broken_link_keys(vtext(pu8), View.spans(vtext(pu8)))),
      (["kn-000000a1", "kn-000000a1"], []))
check("U duplicate edge once; SUPERSEDED / missing endpoint never drawn or listed",
      (drawn(m8), items(m8, "**Relationships:**")),
      ([(A, "--", "USES", C), (C, "--", "REQUIRES", B)], ["- [Alpha](#kn-000000a1) — USES → Not Yet", "- Not Yet — REQUIRES → Owed (DEBT)"]))
# large graph: depth reduced, nothing lost
big = [cnode(f"KN-000001{d:02x}", f"Domain {d}") for d in range(5)]
big += [cnode(f"KN-00000{d + 2:x}{k:02x}", f"Topic {d + 2}.{k}", parent=f"KN-000001{d:02x}") for d in range(5) for k in range(7)]
big_e = [edge("KE-0001", "KN-00000200", "USES", "KN-00000301"), edge("KE-0002", "KN-00000100", "NEXT", "KN-00000101"),
         edge("KE-0003", "KN-00000201", "NEXT", "KN-00000202")]
pu9, vu9, m9 = u_view("pu9", big, big_e)
shown9 = re.findall(r'^    KN_([0-9a-f]{8})\["', mer(m9), re.M)
check("U large graph (41 nodes > global_map_max_nodes): depth reduced to 1", (len(big) + 1 > P.int_rule("global_map_max_nodes"), len(shown9),
      line(m9, "**Deeper concepts:**")), (True, 6, "**Deeper concepts:** 35 not drawn (map depth 1, at most 30 nodes), by primary parent:"))
check("U large graph: every hidden concept listed once, under its primary parent, parents in map order",
      [(l.split(" → ")[0], l.count("](#kn-")) for l in items(m9, "**Deeper concepts:**")], [(f"- [Domain {d}](#kn-000001{d:02x})", 8) for d in range(5)])
check("U large graph: edges between hidden nodes not drawn but kept in Relationships / Reading order",
      (drawn(m9), items(m9, "**Relationships:**"), items(m9, "**Reading order**")),
      ([(f"KN-00000100", "-.", "NEXT", "KN-00000101")], ["- [Topic 2.0](#kn-00000200) — USES → [Topic 3.1](#kn-00000301)"],
       ["- [Domain 0](#kn-00000100) → [Domain 1](#kn-00000101)", "- [Topic 2.1](#kn-00000201) → [Topic 2.2](#kn-00000202)"]))
lm9 = vm.mermaid_blocks(blocks(vtext(pu9))["KN:KN-00000100"] + "\n")
check("U large graph: hidden level reachable through the domain section's local map", (len(lm9), "KN_00000206" in lm9[0]), (1, True))
check("U large graph: valid Mermaid; view clean", (vm.mermaid_errors(mer(m9)), vu9.integrity(vtext(pu9))), ([], []))
_, _, m10 = u_view("pu10", [cnode(f"KN-000002{k:02x}", f"C{k}") for k in range(29)], [])
check("U boundary: exactly global_map_max_nodes nodes keeps depth 2", (len(re.findall(r'^    KN_\w+\["', mer(m10), re.M)), "**Deeper concepts:**" in m10), (30, False))
_, _, m11 = u_view("pu11", [cnode(f"KN-000002{k:02x}", f"C{k}") for k in range(31)], [])
check("U depth 1 still too wide (R1): first global_map_max_nodes in map order drawn, the rest listed under the root",
      (len(re.findall(r'^    KN_\w+\["', mer(m11), re.M)), "KN_0000021c" in mer(m11), "KN_0000021d" in mer(m11), items(m11, "**Deeper concepts:**")),
      (30, True, False, ["- Project Root (root) → [C29](#kn-0000021d) · [C30](#kn-0000021e)"]))
# R1: the drawn node count is bounded for any width; nothing is lost
r1 = {}
for w in (29, 30, 31, 35, 60):
    _, vr, mr = u_view(f"pr1_{w}", [cnode(f"KN-00000{k:03x}", f"W{k}") for k in range(0x100, 0x100 + w)], [])
    r1[w] = (len(re.findall(r'^    KN_\w+\["', mer(mr), re.M)), sum(l.count("](#kn-") for l in items(mr, "**Deeper concepts:**")))
check("U R1 bounded: drawn <= global_map_max_nodes for every root width; drawn + listed = all live nodes",
      {w: (d <= P.int_rule("global_map_max_nodes"), d + h) for w, (d, h) in r1.items()}, {w: (True, w + 1) for w in r1})
# R1 with edges and orphans: truncated endpoints keep their edges in the lists; unplaced orphans stay orphans
X1, X2 = "KN-000000e1", "KN-000000e2"
wide = [cnode(X1, "Loose One", parent="-"), cnode(X2, "Loose Two", parent="-")] + [cnode(f"KN-00000{k:03x}", f"W{k}") for k in range(0x100, 0x100 + 35)]
pu12, vu12, m12 = u_view("pu12", wide, [edge("KE-0001", "KN-00000100", "USES", "KN-00000122"), edge("KE-0002", "KN-00000121", "NEXT", "KN-00000122")])
check("U R1 truncation: edge to a truncated node not drawn, kept in Relationships / Reading order; orphans listed, not deeper",
      (drawn(m12), items(m12, "**Relationships:**"), items(m12, "**Reading order**"), line(m12, "**Orphan concepts:**"),
       [l.split(" → ")[0] for l in items(m12, "**Deeper concepts:**")], sum(l.count("](#kn-") for l in items(m12, "**Deeper concepts:**"))),
      ([], ["- [W256](#kn-00000100) — USES → [W290](#kn-00000122)"], ["- [W289](#kn-00000121) → [W290](#kn-00000122)"],
       "**Orphan concepts:** [Loose One](#kn-000000e1) (unplaced) · [Loose Two](#kn-000000e2) (unplaced)", ["- Project Root (root)"], 8))
check("U R1 truncation: valid Mermaid; only V-19 (the two unplaced orphans); incremental == rebuild", (vm.mermaid_errors(mer(m12)), [c for c, _ in vu12.integrity(vtext(pu12))], vtext(pu12) == vu12.rebuild()),
      ([], ["V-19"], True))
# R2: mixed fan-out; parents with 1-2 hidden children have no local map; hidden children carry no edges
dom = [cnode(f"KN-000001{d:02x}", f"Domain {d}") for d in range(6)]
fan = {0: 12, 1: 12, 2: 2, 3: 1, 4: 0, 5: 3}
leaf = [cnode(f"KN-0000{d + 2:x}0{k:02x}", f"Topic {d}.{k}", parent=f"KN-000001{d:02x}") for d, n in fan.items() for k in range(n)]
deep = [cnode("KN-00000900", "Deep Under 2.0", parent="KN-00004000"), cnode("KN-00000901", "No Section Under 3.0", parent="KN-00005000", depth="-")]
pu13, vu13, m13 = u_view("pu13", dom + leaf + deep, [edge("KE-0001", "KN-00002000", "NEXT", "KN-00002001")])
t13, S13 = vtext(pu13), vu13.sources()
hidden13 = [n["node_id"] for n in S13["nodes"] if f'{vm.mermaid_id(n["node_id"])}["' not in mer(m13)]
local13 = sorted(k for k, b in blocks(t13).items() if k.startswith("KN:") and vm.mermaid_blocks(b + "\n"))
check("U R2 fixture: depth reduced to 1; local maps only where >= local_map_min_children (unchanged rule)",
      (len(hidden13), local13), (32, ["KN:KN-00000100", "KN:KN-00000101", "KN:KN-00000105"]))
listed13 = [x for l in items(m13, "**Deeper concepts:**") for x in l.split(" → ", 1)[1].split(" · ")]
check("U R2: every hidden concept listed exactly once in Deeper concepts",
      (len(listed13), len(set(listed13)), all(vu13.map_name(S13, n) in listed13 for n in S13["nodes"] if n["node_id"] in hidden13)), (32, 32, True))
check("U R2: parents without a local map reach their hidden children from the Knowledge Map",
      [l for l in items(m13, "**Deeper concepts:**") if "Domain 2" in l.split(" → ")[0] or "Domain 3" in l.split(" → ")[0] or "Topic" in l.split(" → ")[0]],
      ["- [Domain 2](#kn-00000102) → [Topic 2.0](#kn-00004000) · [Topic 2.1](#kn-00004001)", "- [Domain 3](#kn-00000103) → [Topic 3.0](#kn-00005000)",
       "- [Topic 2.0](#kn-00004000) → [Deep Under 2.0](#kn-00000900)", "- [Topic 3.0](#kn-00005000) → No Section Under 3.0 (no section)"])
check("U R2: no fabricated anchor; every map link resolves; view clean; incremental == rebuild",
      ("kn-00000901" in m13, vu13.broken_link_keys(t13, View.spans(t13)), vu13.integrity(t13), t13 == vu13.rebuild()), (False, [], [], True))
check("U R2: dropped Deeper concepts entry -> V-20",
      [c for c, _ in vu13.integrity(t13.replace("- [Domain 3](#kn-00000103) → [Topic 3.0](#kn-00005000)\n", ""))], ["V-20"])
# provenance: every drawn edge is a graph edge with the same relation and direction
triples = lambda v: {(e["source_node_id"], e["relation_type"], e["target_node_id"]) for e in v.sources()["edges"]}  # noqa: E731
check("U provenance: no drawn relation outside the graph", [all((s, r, t) in triples(v) for s, _, r, t in drawn(m)) for v, m in ((vu1, m1), (vu9, m9), (vu8, m8))],
      [True, True, True])
# V-20: map disagrees with the graph render
base_u = vtext(pu1)


def u_crafted(fn):
    vu1.f.write_text(fn(base_u), encoding="utf-8")
    try:
        return [c for c, _ in vu1.integrity(vtext(pu1))]
    finally:
        vu1.f.write_text(base_u, encoding="utf-8")


check("U swapped edge type -> V-20", u_crafted(lambda t: t.replace("KN_000000a1 -- USES --> KN_000000a2", "KN_000000a1 -- DEPENDS_ON --> KN_000000a2")), ["V-20"])
check("U NEXT rendered as dependency -> V-20", u_crafted(lambda t: t.replace("KN_000000a1 -. NEXT .-> KN_000000a2", "KN_000000a1 -- DEPENDS_ON --> KN_000000a2")), ["V-20"])
check("U duplicate edge line -> V-20", u_crafted(lambda t: t.replace("    KN_000000a1 -- USES --> KN_000000a2\n", "    KN_000000a1 -- USES --> KN_000000a2\n" * 2)), ["V-20"])
check("U reversed direction -> V-20", u_crafted(lambda t: t.replace("KN_000000a1 -- USES --> KN_000000a2", "KN_000000a2 -- USES --> KN_000000a1")), ["V-20"])
check("U map edge to a node not in the graph -> V-20", u_crafted(lambda t: t.replace("    KN_000000a1 -. NEXT", "    KN_000000a2 -- USES --> KN_0000dead\n    KN_000000a1 -. NEXT", 1)),
      ["V-20"])
check("U invented relationship line -> V-20", u_crafted(lambda t: t.replace("**Relationships:**\n\n", "**Relationships:**\n\n- [Gamma](#kn-000000a3) — CAUSES → [Alpha](#kn-000000a1)\n")),
      ["V-20"])
# edge target removed (SUPERSEDED, 05 rows are never deleted): the map is stale until the map sync redraws it
g_pre = (pu1.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pu1, 2, [node(ROOT_U, "Project Root", "ROOT"), cnode(A, "Alpha"), cnode(B, "Beta"), cnode(C, "Gamma", status="SUPERSEDED")],
            [edge("KE-0001", A, "USES", B), edge("KE-0002", B, "USES", C), edge("KE-0003", A, "NEXT", B), edge("KE-0004", B, "NEXT", C)])
rm_found = [c for c, _ in vu1.integrity(vtext(pu1))]
pre_u = blocks(vtext(pu1))
rd_u = Reader()
vu1.on_map_sync(g_pre, rd_u)
post_u = blocks(vtext(pu1))
check("U edge target superseded -> V-20; map sync redraws without its edges; MAP == rebuild MAP",
      ("V-20" in rm_found, "KN_000000a3" in post_u["MAP"], "Gamma" in post_u["MAP"], post_u["MAP"] == blocks(vu1.rebuild())["MAP"]), (True, False, False, True))
check("U edge target superseded: no Human Sync section touched", sorted(k for k in post_u if pre_u.get(k) != post_u[k] and k.startswith("HS:")), [])
check("U template MAP block lists the 09 §7.1 lines in order",
      [h for h in P.map_lines if h in (SKILL / "templates" / "KNOWLEDGE_VIEW_TEMPLATE.md").read_text(encoding="utf-8").split("SITL:MAP:START", 1)[1]], P.map_lines)

# Test V - Concept Home View (09 §6, §6.3–§6.5, §7.2; 07 V-21, V-22; CLS-6 / VIS-05)
LIGHT_BR = "docs/learning/passes/LP-20261110-01/ula/LE-LP-20261110-01-03/LIGHT_ULA.md"
L_BR = dict(L_LIGHT, **{"L3 — Theory": "Birim kök testi sıfır hipotezini sınar.", "Boundary / Confusion Check": "Durağanlık ≠ bağımsızlık.",
                        "Reference": "- GENERAL THEORY: ADF / KPSS."})
H, VA, VB, VC, VD, VE, VF = "KN-000000f0", "KN-000000f1", "KN-000000f2", "KN-000000f3", "KN-000000f4", "KN-000000f5", "KN-000000f6"
VG, VX = "KN-000000f7", "KN-000000f8"
MEAN = {H: "Gizli durumları sorgulayan algoritmalar.", VA: "Geçmiş gözlemlerle *şimdiki* durumu tahmin eder; `t` anına kadar.",
        VB: "Rejim süresini ayrı dağılımla modelleyen gizli durum modeli.", VC: "Girdi serisi için karşıt sıfır hipotezli iki test.",
        VD: "Bağımsız bir not kavramı.", VE: "Birinci alt kavram.", VF: "İkinci alt kavram."}


def v_nodes(meaning=MEAN):
    return [node(ROOT_U, "Project Root", "ROOT"),
            node(H, "Inference", "DOMAIN", ROOT_U, "L1", arts=LIGHT_A, meaning=meaning[H]),
            node(VA, "Forward Filter", "CONCEPT", H, "L1; L2", arts=LIGHT_A, meaning=meaning[VA]),
            node(VB, "Explicit Duration", "CONCEPT", H, "L1; L2; L3; L4", arts=FULL_A, meaning=meaning[VB]),
            node(VC, "Stationarity Check", "CONCEPT", H, "L1; L2; L3", arts=LIGHT_BR, meaning=meaning[VC]),
            node(VD, "Isolated Note", "CONCEPT", ROOT_U, "L1; L2", arts=LIGHT_A, meaning=meaning[VD]),
            node(VE, "Child One", "CONCEPT", VD, "L1", arts=LIGHT_A, meaning=meaning[VE]),
            node(VF, "Child Two", "CONCEPT", VD, "L1", arts=LIGHT_A, meaning=meaning[VF]),
            node(VG, "Owed Concept", "CONCEPT", ROOT_U, status="DEBT", meaning="Borç."),
            node(VX, "Old Concept", "CONCEPT", ROOT_U, "L1", status="SUPERSEDED", arts=LIGHT_A, meaning="Eski.")]


V_EDGES = [edge("KE-0001", VA, "NEXT", VB), edge("KE-0002", VB, "NEXT", VC), edge("KE-0003", VC, "NEXT", VD),
           edge("KE-0004", VA, "USES", VB), edge("KE-0005", VA, "DEPENDS_ON", VC), edge("KE-0006", VB, "COMPARED_WITH", VA),
           edge("KE-0007", VC, "EVIDENCE_FOR", VA), edge("KE-0008", VA, "REQUIRES", VG), edge("KE-0009", VA, "USES", VX),
           edge("KE-0010", VA, "USES", VB), edge("KE-0011", VD, "PART_OF", H), edge("KE-0012", VA, "PRODUCES", "KN-0000dead"),
           edge("KE-0013", VB, "IMPLEMENTED_BY", VE)]
pv = project("pv", steps=1)
vv = View(P, pv.root)
sync(pv, vv)
light(pv, LIGHT_A, "x", L_LIGHT)
full(pv, FULL_A, L_FULL)
light(pv, LIGHT_BR, "Stationarity", L_BR)
write_graph(pv, 1, v_nodes(), V_EDGES)
v_auth = lambda: {f.relative_to(pv.root).as_posix(): sha(f.read_bytes()) for f in sorted((pv.root / "docs/learning").rglob("*"))  # noqa: E731
                  if f.is_file() and f.name != "STAY_IN_THE_LOOP.md"}
v_auth0, hs_v0 = v_auth(), blocks(vtext(pv))[hs(1)]
vv.on_map_sync(None)
vt = vtext(pv)
vb = blocks(vt)
kn = lambda i: vb[f"KN:{i}"]  # noqa: E731
heads = lambda b: re.findall(r"^(?:#### |<summary><strong>)(.+?)(?:</strong></summary>)?$", b, re.M)  # noqa: E731
path_line = lambda b: b.split("#### Learning Path\n\n", 1)[1].split("\n", 1)[0]  # noqa: E731
summaries = lambda b: re.findall(r"^<summary><strong>(.+)</strong></summary>$", b, re.M)  # noqa: E731
group = lambda b: b.split("#### Semantic Relationships\n\n", 1)[1].split("\n\n#### ", 1)[0]  # noqa: E731
# the six CLS-6 concept shapes
check("V shape L1/L2 only: Concept Home parts, then L0-L2 open, only Retrieval collapsed",
      (heads(kn(VA)), path_line(kn(VA)), summaries(kn(VA))),
      (["Where am I?", "Semantic Relationships", "Learning Path", "L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism", "Retrieval"],
       "L0 → L1 → L2 → Retrieval (collapsed)", ["Retrieval"]))
check("V shape L1-L4: L0-L2, Example open; L3, L4, Retrieval, Reference collapsed",
      (heads(kn(VB)), path_line(kn(VB)), summaries(kn(VB))),
      (["Where am I?", "Semantic Relationships", "Learning Path", "L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism", "L3 — Theory",
        "L4 — Formalism", "Example", "Retrieval", "Reference"],
       "L0 → L1 → L2 → L3 (collapsed) → L4 (collapsed) → Example → Retrieval (collapsed) → Reference (collapsed)",
       ["L3 — Theory", "L4 — Formalism", "Retrieval", "Reference"]))
check("V shape no local map: 2 primary children (< local_map_min_children) -> no graph map; ULA L0 kept",
      (len(vv.children(vv.sources(), next(n for n in vv.sources()["nodes"] if n["node_id"] == VD))), vm.mermaid_blocks(kn(VD) + "\n"),
       "#### L0 — Map" in kn(VD)), (2, [], True))
check("V shape multiple relationships: outgoing / incoming groups, stored tokens, graph direction, edge_id order", group(kn(VA)),
      "**Outgoing** (this concept → other concepts):\n\n- **Forward Filter** — USES → [Explicit Duration](#kn-000000f2)\n"
      "- **Forward Filter** — DEPENDS_ON → [Stationarity Check](#kn-000000f3)\n- **Forward Filter** — REQUIRES → Owed Concept (DEBT)\n\n"
      "**Incoming** (other concepts → this concept):\n\n- [Explicit Duration](#kn-000000f2) — COMPARED_WITH → **Forward Filter**\n"
      "- [Stationarity Check](#kn-000000f3) — EVIDENCE_FOR → **Forward Filter**")
check("V shape no semantic relationships: explicit empty state, NEXT / PART_OF not promoted", (group(kn(VD)), "Also part of: [Inference](#kn-000000f0)" in kn(VD),
      re.findall(r"^Reading order — (.+)$", kn(VD), re.M)), ("Yok.", True, ["Previous: [Stationarity Check](#kn-000000f3)"]))
check("V shape Boundary + Reference: Boundary open as WARNING callout, L3 + Retrieval + Reference collapsed, L0-L2 open",
      (heads(kn(VC)), path_line(kn(VC)), summaries(kn(VC)), "#### Boundary\n\n> [!WARNING]\n" in kn(VC)),
      (["Where am I?", "Semantic Relationships", "Learning Path", "L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism", "L3 — Theory", "Boundary",
        "Retrieval", "Reference"],
       "L0 → L1 → L2 → L3 (collapsed) → Boundary → Retrieval (collapsed) → Reference (collapsed)", ["L3 — Theory", "Retrieval", "Reference"], True))
# identity, anchors, navigation
kn_ids = [n["node_id"] for n in vv.kn_nodes(vv.sources())]
check("V identity: marker, anchor and heading per section from node_id / canonical_name", [kn(i).splitlines()[1:3] for i in kn_ids],
      [[f'<a id="{n["node_id"].lower()}"></a>', f"### {n['node_id']} — {n['canonical_name']}"] for n in vv.kn_nodes(vv.sources())])
check("V anchors: each KN anchor once, every link resolves", ([a for a in (i.lower() for i in kn_ids) if vm.anchors_of(vt).count(a) != 1],
      vv.broken_link_keys(vt, View.spans(vt))), ([], []))
check("V breadcrumb / parent / reading order unchanged (09 §6.3)", [f"#### Where am I?\n\n{vv.navigation(vv.sources(), n)}\n\n" in kn(n["node_id"])
      for n in vv.kn_nodes(vv.sources())], [True] * len(kn_ids))
check("V reading order from NEXT only", [re.findall(r"^Reading order — (.+)$", kn(i), re.M) for i in (VA, VB, VC)],
      [["Next: [Explicit Duration](#kn-000000f2)"], ["Previous: [Forward Filter](#kn-000000f1) · Next: [Stationarity Check](#kn-000000f3)"],
       ["Previous: [Explicit Duration](#kn-000000f2) · Next: [Isolated Note](#kn-000000f4)"]])
# orientation
orient = lambda b: re.findall(r"^\*\*In one sentence:\*\* (.*)$", b, re.M)  # noqa: E731
check("V orientation = graph short_meaning, verbatim (markdown characters kept)", [orient(kn(i)) for i in kn_ids], [[MEAN[i]] for i in kn_ids])
check("V orientation written once in the whole view (no copy in MAP, INDEX or elsewhere)", [vt.count(MEAN[i]) for i in kn_ids], [1] * len(kn_ids))
check("V orientation not derived from system_role, lesson text or name", ("Rol." in "".join(orient(vt)), "Skor yanlış" in "".join(orient(vt))), (False, False))
order = lambda b, *ms: [b.index(m) for m in ms]  # noqa: E731
pos_h = order(kn(H), "[Project Home](#project-home)", "**In one sentence:**", "```mermaid", "#### Semantic Relationships", "#### Learning Path", "#### L0 — Map")
check("V order: breadcrumb -> orientation -> local map -> relationships -> learning path -> L0", pos_h == sorted(pos_h), True)
# graph local map vs ULA L0
lm_h = vm.mermaid_blocks(kn(H) + "\n")
check("V graph local map: >= 3 primary children qualifies (synthetic; HSMM has none)", (len(lm_h), sorted(re.findall(r"KN_(\w+)\[", lm_h[0]))),
      (1, ["000000f0", "000000f1", "000000f2", "000000f3"]))
check("V graph local map draws only graph nodes and the primary children",
      (re.findall(r"^    KN_000000f0 --> KN_(\w+)\[", lm_h[0], re.M), [x for x in re.findall(r"KN_(\w+)", lm_h[0]) if f"KN-{x}" not in {n["node_id"] for n in vv.sources()["nodes"]}]),
      (["000000f1", "000000f2", "000000f3"], []))
check("V local map counted as GRAPH, ULA L0 kept separately in every section", (RB.metrics(vt, (pv.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["maps_local_by_source"],
      [("#### L0 — Map" in kn(i)) for i in kn_ids]), (f"BLOCK=0; CONCEPT_L0={len(kn_ids)}; GRAPH=1", [True] * len(kn_ids)))
check("V threshold unchanged", P.int_rule("local_map_min_children"), 3)
# relationships: direction, tokens, NEXT separation, provenance
rel_lines = {i: [l for l in group(kn(i)).splitlines() if l.startswith("- ")] for i in kn_ids}
ids_of = lambda l: re.findall(r"#(kn-[0-9a-f]{8})", l)  # noqa: E731
triples = {(e["source_node_id"], e["relation_type"], e["target_node_id"]) for e in V_EDGES}
parsed = []
for i, lines in rel_lines.items():
    name = next(n["canonical_name"] for n in vv.kn_nodes(vv.sources()) if n["node_id"] == i)
    for l in lines:
        m = re.match(r"^- (.+?) — ([A-Z_]+) → (.+)$", l)
        other = "KN-" + ids_of(l)[0][3:] if ids_of(l) else {"Owed Concept (DEBT)": VG}.get(m.group(3), "?")
        parsed.append((m.group(1), m.group(2), m.group(3), i, other, name))
check("V every listed relation is a stored graph edge in its stored direction",
      [(s == f"**{nm}**" and (i, r, o) in triples) or (t == f"**{nm}**" and (o, r, i) in triples) for s, r, t, i, o, nm in parsed], [True] * len(parsed))
check("V relation tokens: SEMANTIC class only; COMPARED_WITH kept; no COMPARES_WITH / EVALUATED_BY",
      ({r for _, r, _, _, _, _ in parsed} <= set(P.edge_classes["SEMANTIC"]), "COMPARED_WITH" in vt, "COMPARES_WITH" in vt, "EVALUATED_BY" in vt), (True, True, False, False))
check("V NEXT never in a semantic group; the token appears only inside Mermaid maps", ([i for i, ls in rel_lines.items() if any("NEXT" in l for l in ls)],
      sorted({l.split(" — ")[0] for b in vb.values() for l in b.splitlines() if "NEXT" in l and not l.startswith("    ")})), ([], []))
check("V PART_OF, SUPERSEDED, missing and duplicate edges not listed",
      ([l for ls in rel_lines.values() for l in ls if "PART_OF" in l or "Old Concept" in l or "dead" in l], rel_lines[VA].count(
          "- **Forward Filter** — USES → [Explicit Duration](#kn-000000f2)")), ([], 1))
check("V incoming relation shown at the target too", rel_lines[VE], ["- [Explicit Duration](#kn-000000f2) — IMPLEMENTED_BY → **Child One**"])
check("V relationships before learning content in every section", [kn(i).index("#### Semantic Relationships") < kn(i).index("#### Learning Path") <
      min(kn(i).index(x) for x in ("#### L0 — Map", "#### L1 — Simple Mental Model") if x in kn(i)) for i in kn_ids], [True] * len(kn_ids))
check("V no Related Concepts part left", ("Related Concepts" in vt, "Related Concepts" in P.parts), (False, False))
# ULA preservation and authority
src_lines = lambda filled, keys: [l for k in keys for l in filled[k].splitlines() if l.strip() and not l.startswith("```")]  # noqa: E731
miss = lambda b, lines: [l for l in lines if l not in plain(b).splitlines() and not re.search(rf"^#+ {re.escape(l.lstrip('# '))}$", b, re.M)]  # noqa: E731
check("V every learning line of each artifact is in its Concept Home View",
      (miss(kn(VA), src_lines(L_LIGHT, L_LIGHT)), miss(kn(VB), src_lines(L_FULL, L_FULL)), miss(kn(VC), src_lines(L_BR, L_BR))), ([], [], []))
inside = lambda b, part: (b.split(f"<summary><strong>{part}</strong></summary>", 1) + [""])[1].split("</details>")[0]  # noqa: E731
check("V collapsed and callout bodies keep their full text",("Birim kök testi sıfır hipotezini sınar." in inside(kn(VC), "L3 — Theory"),
      "> Durağanlık ≠ bağımsızlık." in kn(VC), "$$E = \\frac{1}{K}\\sum_k e_k$$" in inside(kn(VB), "L4 — Formalism")), (True, True, True))
check("V Example stays open; Retrieval collapsed with its full text", ("#### Example\n\nAylık veri, 12 pencere." in kn(VB),
      inside(kn(VB), "Retrieval").strip(), inside(kn(VA), "Retrieval").strip()), (True, "Pencere neden ileri kayar?", "Hangi feature gelecek bilgisini taşır?"))
check("V authoritative files byte-identical (graph, artifacts, sync state, records)", v_auth(), v_auth0)
check("V no second store: only STAY_IN_THE_LOOP.md is human-facing; no Concept Home (06) file or link",
      (human_files(pv.root), "CH-" in vt, [p for p in (pv.root / "docs/learning").rglob("*") if p.is_file() and "concepts" in p.parts]), (["STAY_IN_THE_LOOP.md"], False, []))
check("V Human Sync section untouched by the Concept Home write", vb[hs(1)], hs_v0)
check("V view clean; incremental == rebuild; deterministic", (vv.integrity(vt), vt == vv.rebuild(), vv.rebuild() == vv.rebuild()), ([], True, True))
# incremental: short_meaning change and a new relation re-render only the affected sections
g_v1 = (pv.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pv, 2, v_nodes(dict(MEAN, **{VD: "Yeni kısa anlam."})), V_EDGES + [edge("KE-0014", VD, "CAUSES", VE)])
vv.on_map_sync(g_v1)
vb2 = blocks(vtext(pv))
check("V graph change: only the touched KN sections, MAP and INDEX rewritten; == rebuild",
      (sorted(k for k in vb2 if vb2[k] != vb[k]), orient(vb2[f"KN:{VD}"]), vtext(pv) == vv.rebuild()),
      ([f"KN:{VD}", f"KN:{VE}", "MAP"], ["Yeni kısa anlam."], True))
g_v2 = (pv.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pv, 3, v_nodes(), V_EDGES)
vv.on_map_sync(g_v2)
base_v = vtext(pv)
check("V graph restored: view == first render", base_v, vt)


def v_crafted(fn):
    vv.f.write_text(fn(base_v), encoding="utf-8")
    try:
        return [c for c, _ in vv.integrity(vtext(pv))]
    finally:
        vv.f.write_text(base_v, encoding="utf-8")


check("V paraphrased orientation -> V-21", v_crafted(lambda t: t.replace(MEAN[VB], "Süre modelleyen bir model.")), ["V-21"])
check("V orientation removed -> V-21", v_crafted(lambda t: t.replace(f"**In one sentence:** {MEAN[VB]}\n\n", "")), ["V-21"])
check("V relation direction reversed -> V-21", v_crafted(lambda t: t.replace("- **Forward Filter** — USES → [Explicit Duration](#kn-000000f2)",
      "- [Explicit Duration](#kn-000000f2) — USES → **Forward Filter**")), ["V-21"])
check("V relation token swapped -> V-21", v_crafted(lambda t: t.replace("— EVIDENCE_FOR → **Forward Filter**", "— DEPENDS_ON → **Forward Filter**")), ["V-21"])
check("V NEXT added to a semantic group -> V-21", v_crafted(lambda t: t.replace("- **Forward Filter** — USES → [Explicit Duration](#kn-000000f2)\n",
      "- **Forward Filter** — USES → [Explicit Duration](#kn-000000f2)\n- **Forward Filter** — NEXT → [Explicit Duration](#kn-000000f2)\n")), ["V-21"])
check("V invented relation in the empty state -> V-21", v_crafted(lambda t: t.replace("#### Semantic Relationships\n\nYok.",
      "#### Semantic Relationships\n\n**Outgoing** (this concept → other concepts):\n\n- **Isolated Note** — USES → [Inference](#kn-000000f0)")), ["V-21"])
# VIS-04 format section (flat Related Concepts, no orientation / path) -> V-21; repair == rebuild; ULA body unchanged
old_a = kn(VA).replace(f"\n\n**In one sentence:** {MEAN[VA]}", "")
old_a = re.sub(r"\n\n#### Semantic Relationships\n\n.*?\n\n(?=#### L0)", "\n\n", old_a, flags=re.S)
old_a = old_a.replace(f"\n<!-- SITL:KN:{VA}:END -->", f"\n\n#### Related Concepts\n\n- NEXT → [Explicit Duration](#kn-000000f2)\n"
                      f"- USES → [Explicit Duration](#kn-000000f2)\n<!-- SITL:KN:{VA}:END -->")
legacy = base_v.replace(kn(VA), old_a)
vv.f.write_text(legacy, encoding="utf-8")
lg_found = [c for c, _ in vv.integrity(vtext(pv))]
lg_res = vv.repair()[1]
check("V VIS-04 format concept -> V-21 + V-27 (no Learning Path); repair rewrites that section; == rebuild; ULA body kept",
      (lg_found, lg_res, vtext(pv) == base_v, old_a.split("#### L0 — Map", 1)[1].split("\n\n#### Related Concepts")[0]
       == kn(VA).split("#### L0 — Map", 1)[1].split(f"\n<!-- SITL:KN:{VA}:END")[0]), (["V-21", "V-27"], "REPAIRED", True, True))
# missing / empty short_meaning: no line, nothing invented, V-22 reported, not repaired
pm5 = project("pv_missing", steps=1)
vm5 = View(P, pm5.root)
light(pm5, LIGHT_A, "x", L_LIGHT)
write_graph(pm5, 1, [node(ROOT_U, "Project Root", "ROOT"), node(VA, "Dash Meaning", "CONCEPT", ROOT_U, "L1", arts=LIGHT_A, meaning="-"),
                     node(VB, "Empty Meaning", "CONCEPT", ROOT_U, "L1", arts=LIGHT_A, meaning=""),
                     node(VC, "Has Meaning", "CONCEPT", ROOT_U, "L1", arts=LIGHT_A, meaning="Var.")], [])
vm5.update([])
m5 = blocks(vtext(pm5))
check("V missing short_meaning ('-' / empty): no orientation line, no substitute text",
      [(orient(m5[f"KN:{i}"]), "Rol." in m5[f"KN:{i}"].split("#### Semantic")[0], f"Learning depth: L1" in m5[f"KN:{i}"]) for i in (VA, VB, VC)],
      [([], False, True), ([], False, True), (["Var."], False, True)])
check("V missing short_meaning -> V-22 only (report); repair writes nothing",
      (vm5.integrity(vtext(pm5)), vm5.repair(), vtext(pm5) == vm5.rebuild()), ([("V-22", "WARNING")], ([("V-22", "WARNING")], "NOTHING"), True))
check("V template KN parts in 09 §6.1 order (non-artifact rows as headings / lines)",
      [h for h in heads(tpl.split("<!-- SITL:KN:", 1)[1].split("<!-- SITL:KN:", 1)[0])],
      ["Where am I?", "Semantic Relationships", "Recall", "Learning Path"] + [p for p in P.parts if p in P.artifact_map])
check("V template carries the orientation line and both relationship groups", ("**In one sentence:**" in tpl, [g for g, _, _, _ in P.rel_groups if g in tpl]),
      (True, [g for g, _, _, _ in P.rel_groups]))

# Test W - Recall Capsules (09 §6.6; 07 V-23, V-24; CLS-7 / VIS-06)
LIGHT_W = "docs/learning/passes/LP-20261111-01/ula/LE-LP-20261111-01-04/LIGHT_ULA.md"
W0, W1, W2, W3, W4, W5 = (f"KN-0000e00{i}" for i in range(6))
W6, W7, W8, W9, WA, WB = "KN-0000e006", "KN-0000e007", "KN-0000e008", "KN-0000e009", "KN-0000e00a", "KN-0000e00b"
WMEAN = {W1: "Süre kafesi üzerinde `forward` ve *backward*.", W2: "Rejim süresini ayrı dağılımla modelleyen model.", W3: "Parametreleri öğrenen döngü.",
         W4: "Seçim düzeni.", W5: "Pozisyon kuralı.", W9: "Döngü A.", WA: "Döngü B.", WB: "Döngü C."}


def w_nodes(meaning=WMEAN):
    names = {W1: "Lattice Inference", W2: "Model Base", W3: "EM Loop", W4: "Selection", W5: "Positions", W9: "Cycle A", WA: "Cycle B", WB: "Cycle C"}
    return ([node(W0, "Project Root", "ROOT")] + [node(i, names[i], "CONCEPT", W0, "L1; L2", arts=LIGHT_W if i == W4 else LIGHT_A, meaning=meaning[i])
                                                  for i in (W1, W2, W3, W4, W5)]
            + [node(W6, "Owed", "CONCEPT", W0, status="DEBT", meaning="Borç."), node(W7, "Old", "CONCEPT", W0, "L1", status="SUPERSEDED", arts=LIGHT_A, meaning="Eski."),
               node(W8, "Pointer Only", "CONCEPT", W0, meaning="Yalnız işaret.")]
            + [node(i, names[i], "CONCEPT", W0, "L1; L2", arts=LIGHT_A, meaning=meaning[i]) for i in (W9, WA, WB)])


def wedge(eid, s, rel, t, meaning, ev="VERIFIED (code:src/w.py)"):
    e = edge(eid, s, rel, t)
    e.update(meaning=meaning, evidence_status=ev)
    return e


W_EDGES = [wedge("KE-0001", W3, "REQUIRES", W1, "EM kafes çıktılarını ister."), wedge("KE-0002", W3, "DEPENDS_ON", W2, "EM davranışı modele bağlıdır."),
           wedge("KE-0003", W3, "USES", W1, "EM `eta` sayılarını kullanır."), wedge("KE-0004", W3, "USES", W1, "EM `eta` sayılarını kullanır."),
           wedge("KE-0005", W3, "COMPARED_WITH", W2, "EM modelle karşılaştırılır."), wedge("KE-0006", W4, "USES", W1, "Seçim kafesi kullanır.", "INFERRED"),
           wedge("KE-0007", W4, "EVIDENCE_FOR", W1, "Seçim kafesi destekler."), wedge("KE-0008", W4, "USES", W5, "Seçim pozisyonu kullanır."),
           wedge("KE-0009", W4, "REQUIRES", W6, "Seçim borcu ister."), wedge("KE-0010", W4, "USES", W7, "Seçim eskiyi kullanır."),
           wedge("KE-0011", W4, "USES", "KN-0000dead", "Seçim olmayanı kullanır."), wedge("KE-0012", W4, "DEPENDS_ON", W8, "Seçim işarete bağlıdır."),
           wedge("KE-0013", W5, "USES", W1, "Pozisyonlar causal filter kullanır."), wedge("KE-0014", W5, "NEXT", W2, "Pozisyon sonra modele döner."),
           wedge("KE-0015", W5, "USES", W2, "Pozisyon modeli kullanır.", "GENERAL THEORY"), wedge("KE-0016", W9, "USES", WA, "A, B'yi kullanır."),
           wedge("KE-0017", WA, "USES", W9, "B, A'yı kullanır."), wedge("KE-0018", WA, "USES", WB, "B, C'yi kullanır."),
           wedge("KE-0019", WB, "USES", W9, "C, A'yı kullanır.")]
pw = project("pw", steps=1)
vw = View(P, pw.root)
sync(pw, vw)
light(pw, LIGHT_A, "x", L_LIGHT)
light(pw, LIGHT_W, "Selection", dict(L_LIGHT, **{"L1 — Simple Explanation": "Seçim Lattice Inference adını anar ama ona dayanmaz."}))
write_graph(pw, 1, w_nodes(), W_EDGES)
w_auth = lambda: {f.relative_to(pw.root).as_posix(): sha(f.read_bytes()) for f in sorted((pw.root / "docs/learning").rglob("*"))  # noqa: E731
                  if f.is_file() and f.name != "STAY_IN_THE_LOOP.md"}
w_auth0 = w_auth()
vw.on_map_sync(None)
wt = vtext(pw)
wb = blocks(wt)
wk = lambda i: wb[f"KN:{i}"]  # noqa: E731
rblock = lambda b: (re.findall(r"^#### Recall\n.*?(?=\n\n#### )", b, re.M | re.S) or [""])[0]  # noqa: E731
caps = lambda b: re.findall(r"^> - \[(.+?)\]\(#(kn-[0-9a-f]{8})\) — (.*)$", rblock(b), re.M)  # noqa: E731
used = lambda b: re.findall(r"^>   - \*\*Used here:\*\* (.*) \(([A-Z_]+)\)$", rblock(b), re.M)  # noqa: E731
wS = vw.sources()
w_order = [n["node_id"] for n in vw.kn_nodes(wS)]
check("W rules from 09 §6.6: REQUIRES / USES / DEPENDS_ON, VERIFIED, source side, earlier targets, one capsule per target, edge_id order",
      (P.recall_rule["relations"], P.recall_rule["evidence"], P.recall_rule["side"], P.recall_rule["earlier"], P.recall_rule["one_per_target"],
       P.recall_rule["edge_id_order"]), (["REQUIRES", "USES", "DEPENDS_ON"], "VERIFIED", "source", True, True, True))
check("W direct prerequisite + repeated concept: one capsule per target, edges merged in edge_id order, duplicate triple once", rblock(wk(W3)),
      "#### Recall\n\n> [!NOTE]\n> - [Lattice Inference](#kn-0000e001) — Süre kafesi üzerinde `forward` ve *backward*.\n"
      ">   - **Used here:** EM kafes çıktılarını ister. (REQUIRES)\n>   - **Used here:** EM `eta` sayılarını kullanır. (USES)\n"
      "> - [Model Base](#kn-0000e002) — Rejim süresini ayrı dağılımla modelleyen model.\n>   - **Used here:** EM davranışı modele bağlıdır. (DEPENDS_ON)")
check("W reused output: USES edge -> capsule with the stored meaning", (caps(wk(W5)), used(wk(W5))),
      ([("Lattice Inference", "kn-0000e001", WMEAN[W1])], [("Pozisyonlar causal filter kullanır.", "USES")]))
check("W concept mentioned but recall unnecessary: name in ULA text, EVIDENCE_FOR / INFERRED edge only -> no Recall part",
      ("Lattice Inference adını anar" in wk(W4), "#### Recall" in wk(W4)), (True, False))
check("W missing target concepts (forward, DEBT, SUPERSEDED, missing, section-less) -> no capsule, no broken link",
      ("#### Recall" in wk(W4), vw.broken_link_keys(wt, View.spans(wt))), (False, []))
check("W circular graph: only the later section of each pair recalls; capsule targets always earlier",
      ([(i, [c[1] for c in caps(wk(i))]) for i in (W9, WA, WB)],
       [w_order.index(i) > w_order.index("KN-" + c[1][3:]) for i in w_order for c in caps(wk(i))]),
      ([(W9, []), (WA, ["kn-0000e009"]), (WB, ["kn-0000e009"])], [True] * 5))
pairs = {(i.lower(), c[1]) for i in w_order for c in caps(wk(i))}
check("W no circular recall chain: no capsule pair points both ways, no self-recall", ([p for p in pairs if (p[1], p[0]) in pairs], [p for p in pairs if p[0] == p[1]]), ([], []))
check("W forward edge never recalls (Cycle A USES Cycle B, Selection USES Positions)", ("#### Recall" in wk(W9), "Positions" in rblock(wk(W4))), (False, False))
check("W NEXT never triggers recall; no NEXT / COMPARED_WITH / EVIDENCE_FOR used line anywhere",
      sorted({r for i in w_order for _, r in used(wk(i))}), ["DEPENDS_ON", "REQUIRES", "USES"])
check("W INFERRED and GENERAL THEORY edges do not trigger recall; their meanings are written nowhere",
      ([c for c in caps(wk(W5)) if c[0] == "Model Base"], wt.count("Seçim kafesi kullanır."), wt.count("Pozisyon modeli kullanır.")), ([], 0, 0))
check("W only KN sections with qualifying earlier targets carry Recall", sorted(k for k, b in wb.items() if "#### Recall" in b),
      sorted(f"KN:{i}" for i in (W3, W5, WA, WB)))
check("W capsule text = target short_meaning verbatim (markdown kept); written once per capsule plus the orientation",
      ([c[2] == WMEAN["KN-" + c[1][3:]] for i in w_order for c in caps(wk(i))], wt.count(WMEAN[W1]), wt.count(WMEAN[W9])), ([True] * 5, 3, 3))
check("W used text = edge meaning verbatim; each recalled meaning written once (not in relationships or MAP)",
      [wt.count(m) for m in ("EM kafes çıktılarını ister.", "EM `eta` sayılarını kullanır.", "EM davranışı modele bağlıdır.", "Pozisyonlar causal filter kullanır.")],
      [1, 1, 1, 1])
check("W backlinks: every capsule links to its target's KN anchor, anchors once", ([c[1] for i in w_order for c in caps(wk(i)) if f'<a id="{c[1]}"></a>' not in wt],
      [a for a in (i.lower() for i in w_order) if vm.anchors_of(wt).count(a) != 1]), ([], []))
in_order = lambda b, *ms: -1 not in [b.find(m) for m in ms] and [b.find(m) for m in ms] == sorted(b.find(m) for m in ms)  # noqa: E731
check("W placement: Semantic Relationships -> Recall -> Learning Path -> L0, visible (no <details>)",
      [in_order(wk(i), "#### Semantic Relationships", "#### Recall", "#### Learning Path", "#### L0 — Map") and "<details>" not in rblock(wk(i))
       for i in (W3, W5, WA, WB)], [True] * 4)
check("W Recall outside ULA content: learning path and ULA lines unchanged", (path_line(wk(W3)), miss(wk(W3), src_lines(L_LIGHT, L_LIGHT))), ("L0 → L1 → L2 → Retrieval (collapsed)", []))
check("W no Human Sync capsule; Recall only in KN sections", [k for k, b in wb.items() if "#### Recall" in b and not k.startswith("KN:")], [])
check("W authoritative files byte-identical; only STAY_IN_THE_LOOP.md human-facing", (w_auth(), human_files(pw.root)), (w_auth0, ["STAY_IN_THE_LOOP.md"]))
check("W view clean; incremental == rebuild; deterministic", (vw.integrity(wt), wt == vw.rebuild(), vw.rebuild() == vw.rebuild()), ([], True, True))
reorder = dict(wS, nodes=[n for n in wS["nodes"] if n["node_id"] != W1][:4] + [next(n for n in wS["nodes"] if n["node_id"] == W1)] +
               [n for n in wS["nodes"] if n["node_id"] != W1][4:])
check("W section order decides 'earlier': Lattice moved after EM Loop -> EM Loop keeps only Model Base",
      re.findall(r"^> - \[(.+?)\]", vw.recall(reorder, next(n for n in reorder["nodes"] if n["node_id"] == W3)) or "", re.M), ["Model Base"])


def w_step(version, nodes, edges):
    pre = (pw.root / GRAPH_F).read_text(encoding="utf-8")
    write_graph(pw, version, nodes, edges)
    vw.on_map_sync(pre)
    after = blocks(vtext(pw))
    return sorted(k for k in after if after[k] != wb.get(k)), vtext(pw) == vw.rebuild()


check("W incremental: target short_meaning change re-renders the target and every section recalling it; == rebuild",
      w_step(2, w_nodes(dict(WMEAN, **{W1: "Yeni kafes anlamı."})), W_EDGES), ([f"KN:{W1}", f"KN:{W3}", f"KN:{W5}"], True))
w_step(3, w_nodes(), W_EDGES)
check("W incremental: edge meaning change re-renders only the recalling section; == rebuild",
      w_step(4, w_nodes(), [wedge("KE-0013", W5, "USES", W1, "Pozisyonlar filter olasılığını kullanır.") if e["edge_id"] == "KE-0013" else e for e in W_EDGES]),
      ([f"KN:{W5}"], True))
w_step(5, w_nodes(), W_EDGES)
check("W incremental: evidence VERIFIED -> INFERRED removes the capsule; only that section; == rebuild",
      (w_step(6, w_nodes(), [wedge("KE-0013", W5, "USES", W1, "Pozisyonlar causal filter kullanır.", "INFERRED") if e["edge_id"] == "KE-0013" else e
                             for e in W_EDGES]), "#### Recall" in blocks(vtext(pw))[f"KN:{W5}"]), (([f"KN:{W5}"], True), False))
w_step(7, w_nodes(), W_EDGES)
base_w = vtext(pw)
check("W graph restored: view == first render", base_w, wt)


def w_crafted(fn):
    vw.f.write_text(fn(base_w), encoding="utf-8")
    try:
        return [c for c, _ in vw.integrity(vtext(pw))]
    finally:
        vw.f.write_text(base_w, encoding="utf-8")


CAP1 = f"> - [Lattice Inference](#kn-0000e001) — {WMEAN[W1]}"
check("W unsupported recall fact (paraphrased reminder) -> V-23", w_crafted(lambda t: t.replace(CAP1, "> - [Lattice Inference](#kn-0000e001) — Kafes teorisi.", 1)), ["V-23"])
check("W unsupported recall fact (changed used line) -> V-23", w_crafted(lambda t: t.replace("EM kafes çıktılarını ister.", "EM kafes çıktılarını ve teorisini ister.")),
      ["V-23"])
check("W incorrect target -> V-23", w_crafted(lambda t: t.replace(CAP1, CAP1.replace("#kn-0000e001", "#kn-0000e002"), 1)), ["V-23"])
check("W duplicated capsule -> V-23", w_crafted(lambda t: t.replace(f"{CAP1}\n>   - **Used here:** Pozisyonlar causal filter kullanır. (USES)",
      f"{CAP1}\n>   - **Used here:** Pozisyonlar causal filter kullanır. (USES)\n{CAP1}\n>   - **Used here:** Pozisyonlar causal filter kullanır. (USES)")), ["V-23"])
check("W missing backlink -> V-23", w_crafted(lambda t: t.replace(CAP1, f"> - Lattice Inference — {WMEAN[W1]}", 1)), ["V-23"])
check("W capsule removed -> V-23", w_crafted(lambda t: t.replace(rblock(wk(WA)) + "\n\n", "")), ["V-23"])
check("W invented capsule in a section without recall -> V-23", w_crafted(lambda t: t.replace(wk(W9), wk(W9).replace("#### Learning Path",
      "#### Recall\n\n> [!NOTE]\n> - [Cycle B](#kn-0000e00a) — Döngü B.\n>   - **Used here:** A, B'yi kullanır. (USES)\n\n#### Learning Path"))), ["V-23"])
check("W Recall moved after Learning Path -> V-23", w_crafted(lambda t: t.replace(wk(WA), wk(WA).replace(rblock(wk(WA)) + "\n\n", "").replace(
      "#### L0 — Map", rblock(wk(WA)) + "\n\n#### L0 — Map"))), ["V-23"])
check("W NEXT used line added -> V-23", w_crafted(lambda t: t.replace(">   - **Used here:** Pozisyonlar causal filter kullanır. (USES)",
      ">   - **Used here:** Pozisyonlar causal filter kullanır. (USES)\n>   - **Used here:** Pozisyon sonra modele döner. (NEXT)")), ["V-23"])
legacy_w = re.sub(r"#### Recall\n.*?\n\n(?=#### Learning Path)", "", base_w, flags=re.S)
vw.f.write_text(legacy_w, encoding="utf-8")
lw_found = [c for c, _ in vw.integrity(vtext(pw))]
lw_res = vw.repair()[1]
lw_after = blocks(vtext(pw))
check("W VIS-05 view (no Recall) -> V-23 only; repair writes exactly the capsule sections; == rebuild",
      (lw_found, lw_res, sorted(k for k in lw_after if lw_after[k] != blocks(legacy_w).get(k)), vtext(pw) == base_w),
      (["V-23"], "REPAIRED", sorted(f"KN:{i}" for i in (W3, W5, WA, WB)), True))
# edge_id order (09 §6.6) does not depend on graph row order (05 §4 / 07 M-checks do not require sorted rows)
W_SHUF = [W_EDGES[i] for i in (18, 3, 12, 1, 9, 16, 4, 0, 14, 7, 2, 17, 10, 5, 15, 8, 13, 6, 11)]
pws = project("pw_shuffled", steps=1)
vws = View(P, pws.root)
light(pws, LIGHT_A, "x", L_LIGHT)
light(pws, LIGHT_W, "Selection", dict(L_LIGHT, **{"L1 — Simple Explanation": "Seçim Lattice Inference adını anar ama ona dayanmaz."}))
write_graph(pws, 1, w_nodes(), W_SHUF)
vws.update([])
ws = blocks(vtext(pws))
check("W shuffled fixture: same edges as the ordered fixture, graph rows not in edge_id order",
      (sorted(e["edge_id"] for e in W_SHUF) == [e["edge_id"] for e in W_EDGES], [e["edge_id"] for e in vws.sources()["edges"]][:4]),
      (True, ["KE-0019", "KE-0004", "KE-0013", "KE-0002"]))
check("W shuffled graph rows: every Recall part identical to the ordered fixture (Used here lines in edge_id order); view clean",
      ([i for i in w_order if rblock(ws[f"KN:{i}"]) != rblock(wk(i))], used(ws[f"KN:{W3}"]), vws.integrity(vtext(pws)), vtext(pws) == vws.rebuild()),
      ([], [("EM kafes çıktılarını ister.", "REQUIRES"), ("EM `eta` sayılarını kullanır.", "USES"), ("EM davranışı modele bağlıdır.", "DEPENDS_ON")], [], True))
O_EDGES = [wedge("KE-0001", W3, "DEPENDS_ON", W2, "Önce model."), wedge("KE-0002", W3, "USES", W1, "Sonra kafes kullanımı."),
           wedge("KE-0003", W3, "REQUIRES", W1, "Sonra kafes ön koşulu.")]
O_BLOCK = ("#### Recall\n\n> [!NOTE]\n> - [Model Base](#kn-0000e002) — Rejim süresini ayrı dağılımla modelleyen model.\n>   - **Used here:** Önce model. (DEPENDS_ON)\n"
           "> - [Lattice Inference](#kn-0000e001) — Süre kafesi üzerinde `forward` ve *backward*.\n"
           ">   - **Used here:** Sonra kafes kullanımı. (USES)\n>   - **Used here:** Sonra kafes ön koşulu. (REQUIRES)")
o_pre = (pws.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pws, 2, w_nodes(), [O_EDGES[2], O_EDGES[0], O_EDGES[1]])
vws.on_map_sync(o_pre)
o_shuf = vtext(pws)
check("W capsules in first-edge edge_id order, not section order or row order; Used here lines in edge_id order (rows KE-0003, KE-0001, KE-0002)",
      (w_order.index(W1) < w_order.index(W2), rblock(blocks(o_shuf)[f"KN:{W3}"]), vws.integrity(o_shuf), o_shuf == vws.rebuild()), (True, O_BLOCK, [], True))
o_pre = (pws.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pws, 3, w_nodes(), O_EDGES)
vws.on_map_sync(o_pre)
check("W same edges in sorted rows: identical Recall part", rblock(blocks(vtext(pws))[f"KN:{W3}"]), O_BLOCK)
# missing text (D-9): no capsule, no substitute, V-24 (+ V-22 for the target), report only
pwm = project("pw_missing", steps=1)
vwm = View(P, pwm.root)
light(pwm, LIGHT_A, "x", L_LIGHT)
m_nodes = lambda m1: [node(W0, "Project Root", "ROOT"), node(W1, "Blank Target", "CONCEPT", W0, "L1", arts=LIGHT_A, meaning=m1),  # noqa: E731
                      node(W2, "Model Base", "CONCEPT", W0, "L1", arts=LIGHT_A, meaning="Var."), node(W3, "User", "CONCEPT", W0, "L1", arts=LIGHT_A, meaning="Kullanıcı.")]
M_EDGES = [wedge("KE-0001", W3, "USES", W1, "Kullanır."), wedge("KE-0002", W3, "REQUIRES", W2, "İster."), wedge("KE-0003", W3, "USES", W2, "-")]
write_graph(pwm, 1, m_nodes("Hedef."), M_EDGES)
vwm.update([])
mt = blocks(vtext(pwm))
check("W empty edge meaning ('-'): that target's capsule omitted, the other capsule kept, no substitute text; V-24 only; repair writes nothing",
      (caps(mt[f"KN:{W3}"]), "İster." in vtext(pwm), vwm.integrity(vtext(pwm)), vwm.repair()[1]),
      ([("Blank Target", "kn-0000e001", "Hedef.")], False, [("V-24", "WARNING")], "NOTHING"))
m_pre = (pwm.root / GRAPH_F).read_text(encoding="utf-8")
write_graph(pwm, 2, m_nodes("-"), M_EDGES)
vwm.on_map_sync(m_pre)
check("W empty target short_meaning: no capsule at all, no Recall part; V-22 + V-24 reported; repair writes nothing; == rebuild",
      ("#### Recall" in blocks(vtext(pwm))[f"KN:{W3}"], "Used here" in vtext(pwm), vwm.integrity(vtext(pwm)), vwm.repair()[1], vtext(pwm) == vwm.rebuild()),
      (False, False, [("V-22", "WARNING"), ("V-24", "WARNING")], "NOTHING", True))
w_tpl = tpl.split("<!-- SITL:KN:", 1)[1]
check("W template: Recall between Semantic Relationships and Learning Path, with the Used here line",
      (in_order(w_tpl, "#### Semantic Relationships", "#### Recall", "#### Learning Path"), "**Used here:**" in w_tpl), (True, True))

# Test X - Markdown visual grammar (09 §14; 07 V-25; CLS-8 / VIS-07)
LIGHT_X = "docs/learning/passes/LP-20261112-01/ula/LE-LP-20261112-01-01/LIGHT_ULA.md"
X0, X1, X2, X3, X4, X5 = (f"KN-0000f10{i}" for i in range(6))
X_PIPE = "```text\nRaw → Clean → Feature → Model → Score\n```"
X_TABLE = "| Yöntem | Veri | Risk |\n|---|---|---|\n| Random split | Karışık | Sızıntı |\n| Walk-forward | Sıralı | Düşük |"
X_LIGHT = {"L0 — Local Map": "Data → Split → Model", "L1 — Simple Explanation": "Veri sırayla akar.", "L2 — Mechanism": f"{X_PIPE}\n\n{X_TABLE}",
           "L3 — Theory": "Durağanlık varsayımı zayıftır.",
           "Boundary / Confusion Check": "```text\nvalidation ≠ holdout\n```\n\nCOMMON MISTAKE: Holdout seçime girer.\n\nCORRECT MODEL: Holdout yalnız son ölçümdür.",
           "Retrieval": "Holdout neden seçime girmez?", "Reference": "GENERAL THEORY: time-series CV."}
X_NODES = [node(X0, "Project Root", "ROOT"), node(X1, "Data Pipeline", "CONCEPT", X0, "L1; L2; L3", arts=LIGHT_X, meaning="Ham veriyi skora taşıyan sıra."),
           node(X2, "Model Family", "CONCEPT", X0, "L1; L2", arts=LIGHT_A, meaning="Aday modeller.")] + \
          [node(i, n, "CONCEPT", X2, "L1", arts=LIGHT_A, meaning=f"{n} anlamı.") for i, n in ((X3, "Child A"), (X4, "Child B"), (X5, "Child C"))]
X_EDGES = [wedge("KE-0001", X2, "USES", X1, "Model ailesi pipeline çıktısını kullanır.")]
px = project("px", steps=1)
vx = View(P, px.root)
sync(px, vx)
light(px, LIGHT_A, "x", L_LIGHT)
light(px, LIGHT_X, "Pipeline", X_LIGHT)
write_graph(px, 1, X_NODES, X_EDGES)
x_auth = lambda: {f.relative_to(px.root).as_posix(): sha(f.read_bytes()) for f in sorted((px.root / "docs/learning").rglob("*"))  # noqa: E731
                  if f.is_file() and f.name != "STAY_IN_THE_LOOP.md"}
x_auth0 = x_auth()
vx.on_map_sync(None)
xt = vtext(px)
xb = blocks(xt)
xk = lambda i: xb[f"KN:{i}"]  # noqa: E731
x_part = lambda b, head: (b.split(f"\n{head}\n", 1) + [""])[1].split("\n\n#### ", 1)[0].split("\n\n<details>", 1)[0].split("\n<!-- SITL:", 1)[0].strip("\n")  # noqa: E731
check("X grammar from 09 §14: seven primitives, each with a semantic purpose; callout uses Recall / Five things / Boundary",
      (list(P.grammar), [k for k, r in P.grammar.items() if not r[2].strip()], P.callout),
      (["DIAGRAM", "PATH", "NOTE", "IMPORTANT", "WARNING", "DETAILS", "TABLE"], [],
       {"Recall": "NOTE", "Five things to remember": "IMPORTANT", "Boundary": "WARNING"}))
check("X snapshot pipeline: Learning Path stays a PATH line; copied text pipeline verbatim, not redrawn as Mermaid",
      (path_line(xk(X1)), x_part(xk(X1), "#### L2 — Mechanism").startswith(X_PIPE), "```mermaid" in xk(X1)),
      ("L0 → L1 → L2 → L3 (collapsed) → Boundary → Retrieval (collapsed) → Reference (collapsed)", True, False))
check("X snapshot hierarchy: local map is the DIAGRAM primitive (primary children + relation)", re.search(r"```mermaid\n.*?```", xk(X2), re.S).group(0),
      "```mermaid\nflowchart LR\n    KN_0000f102[\"Model Family (KN-0000f102)\"]\n    KN_0000f102 --> KN_0000f103[\"Child A (KN-0000f103)\"]\n"
      "    KN_0000f102 --> KN_0000f104[\"Child B (KN-0000f104)\"]\n    KN_0000f102 --> KN_0000f105[\"Child C (KN-0000f105)\"]\n"
      "    KN_0000f102 -- USES --> KN_0000f101[\"Data Pipeline (KN-0000f101)\"]\n```")
check("X snapshot comparison: copied table verbatim (TABLE not generated, not reformatted)", x_part(xk(X1), "#### L2 — Mechanism"), f"{X_PIPE}\n\n{X_TABLE}")
check("X snapshot warning: Boundary is a WARNING callout, every line quoted, blank lines '>'", x_part(xk(X1), "#### Boundary"),
      "> [!WARNING]\n> ```text\n> validation ≠ holdout\n> ```\n>\n> COMMON MISTAKE: Holdout seçime girer.\n>\n> CORRECT MODEL: Holdout yalnız son ölçümdür.")
check("X snapshot recall: Recall part is one NOTE callout", rblock(xk(X2)),
      "#### Recall\n\n> [!NOTE]\n> - [Data Pipeline](#kn-0000f101) — Ham veriyi skora taşıyan sıra.\n>   - **Used here:** Model ailesi pipeline çıktısını kullanır. (USES)")
check("X snapshot collapsed theory: L3 is the DETAILS primitive", re.search(r"<details>\n<summary><strong>L3 — Theory</strong></summary>\n.*?</details>", xk(X1), re.S).group(0),
      "<details>\n<summary><strong>L3 — Theory</strong></summary>\n\nDurağanlık varsayımı zayıftır.\n\n</details>")
check("X snapshot renderer fallback: without callouts every source line is present; Mermaid nodes also listed as linked text",
      (miss(xk(X1), src_lines(X_LIGHT, X_LIGHT)), [i for i in (X1, X2, X3, X4, X5) if f"](#{i.lower()})" not in line(xb["MAP"], "**Concepts:**")],
       "- [Model Family](#kn-0000f102) — USES → [Data Pipeline](#kn-0000f101)" in xb["MAP"]), ([], [], True))
x_old = vm.Protocol(SKILL)
x_old.collapsed, x_old.callout = x_old.collapsed + ["Boundary"], {}
x_legacy = View(x_old, px.root).rebuild()


def x_content(text):
    """Text a reader gets with every primitive marker removed (09 §14 fallback); collapse markers in the Learning Path ignored."""
    out = []
    for l in plain(text).splitlines():
        s = re.fullmatch(r"<summary><strong>(.+)</strong></summary>", l)
        if l not in ("<details>", "</details>") and l.strip():
            out.append((f"#### {s.group(1)}" if s else l).replace(" (collapsed)", ""))
    return out


check("X formatting does not change meaning: pre-grammar render and grammar render carry the same text, links and order",
      (x_legacy != xt, x_content(x_legacy) == x_content(xt), vm.link_targets(x_legacy) == vm.link_targets(xt)), (True, True, True))
x_kinds = sorted({(h, k) for h, k in re.findall(r"^#### (.+)\n\n> \[!([A-Z]+)\]$", xt, re.M)})
check("X same information type -> same primitive: callouts only for their grammar use; summaries only for DETAILS uses",
      (x_kinds, sorted(set(summaries(xt)))), ([("Boundary", "WARNING"), ("Recall", "NOTE")], ["L3 — Theory", "Reference", "Retrieval", "Technical Project Snapshot", "Technical Trace"]))
check("X no decorative diagram: Mermaid only for the global map and the one local map; every diagram draws edges",
      (len(vm.mermaid_blocks(xt)), [k for k, b in xb.items() if "```mermaid" in b], all("-->" in b for b in vm.mermaid_blocks(xt))), (2, [f"KN:{X2}", "MAP"], True))
check("X nesting bounded: details depth 1, no callout or Mermaid inside a callout or <details>, V-25 clean",
      (RB.visibility(xt)[3], re.findall(r"^> (?:\[!|```mermaid)", xt.replace("> [!WARNING]", "").replace("> [!NOTE]", ""), re.M), vx.grammar_stale(xt, View.spans(xt))),
      (1, [], []))
check("X authoritative files byte-identical; view clean; incremental == rebuild; deterministic", (x_auth(), vx.integrity(xt), xt == vx.rebuild(), vx.rebuild() == vx.rebuild()),
      (x_auth0, [], True, True))
X_BOUND = x_part(xk(X1), "#### Boundary")
x_crafted = lambda fn: [c for c, _ in vx.integrity(fn(xt))]  # noqa: E731
check("X V-25: Boundary collapsed again", x_crafted(lambda t: t.replace(f"#### Boundary\n\n{X_BOUND}",
      "<details>\n<summary><strong>Boundary</strong></summary>\n\n" + plain(X_BOUND).strip() + "\n\n</details>")), ["V-25"])
check("X V-25: Boundary with the wrong callout kind", x_crafted(lambda t: t.replace("> [!WARNING]", "> [!NOTE]")), ["V-25"])
check("X V-25: Boundary as plain text (no callout)", x_crafted(lambda t: t.replace(f"#### Boundary\n\n{X_BOUND}", "#### Boundary\n\n" + plain(X_BOUND).strip())), ["V-25"])
check("X V-25: collapsed L3 opened", x_crafted(lambda t: t.replace("<details>\n<summary><strong>L3 — Theory</strong></summary>\n\nDurağanlık varsayımı zayıftır.\n\n</details>",
      "#### L3 — Theory\n\nDurağanlık varsayımı zayıftır.")), ["V-25"])
check("X V-25: callout inside <details>", x_crafted(lambda t: t.replace("\n\nDurağanlık varsayımı zayıftır.\n\n</details>",
      "\n\n> [!NOTE]\n> Durağanlık varsayımı zayıftır.\n\n</details>")), ["V-25"])
check("X V-23 + V-25: Recall as a plain list (VIS-06 format)", x_crafted(lambda t: t.replace(rblock(xk(X2)), "#### Recall\n\n" + plain(rblock(xk(X2)).split("\n\n", 1)[1]))),
      ["V-23", "V-25"])
p_now = vtext(pp)
check("X MODEL: Five things to remember is an IMPORTANT callout; removing it -> V-25 only",
      ("#### Five things to remember\n\n> [!IMPORTANT]\n" in blocks(p_now)["MODEL"], [c for c, _ in vp.integrity(p_now)],
       [c for c, _ in vp.integrity(p_now.replace("#### Five things to remember\n\n> [!IMPORTANT]\n", "#### Five things to remember\n\n"))]),
      (True, ["V-15"], ["V-15", "V-25"]))
vx.f.write_text(x_legacy, encoding="utf-8")
xl_found = [c for c, _ in vx.integrity(vtext(px))]
xl_res = vx.repair()[1]
xl_after = blocks(vtext(px))
check("X VIS-06 format view -> V-23 + V-25 + V-27 (Boundary (collapsed) path); repair rewrites exactly the Boundary and Recall sections; == rebuild",
      (xl_found, xl_res, sorted(k for k in xl_after if xl_after[k] != blocks(x_legacy).get(k)), vtext(px) == xt),
      (["V-23", "V-25", "V-27"], "REPAIRED", [f"KN:{X1}", f"KN:{X2}"], True))
check("X template: IMPORTANT / NOTE / WARNING callouts at their parts; Boundary no longer collapsed",
      ("#### Five things to remember\n\n> [!IMPORTANT]\n" in tpl, "#### Recall\n\n> [!NOTE]\n" in tpl, "#### Boundary\n\n> [!WARNING]\n" in tpl,
       "<summary><strong>Boundary</strong></summary>" in tpl), (True, True, True, False))

# Test Y - progressive disclosure and density control (09 §15, §13.2; 07 V-26; CLS-9 / VIS-08)
y_old = vm.Protocol(SKILL)
y_old.collapsed = [c for c in y_old.collapsed if c != "Retrieval"]
y_legacy = View(y_old, pv.root).rebuild()
y_graph = (pv.root / GRAPH_F).read_text(encoding="utf-8")
ym_old, ym_new = RB.metrics(y_legacy, y_graph, SKILL), RB.metrics(vt, y_graph, SKILL)
check("Y contract: primary = orientation + prerequisite recall + L0-L2; disjoint from collapsed; nesting bound 1",
      (P.primary, set(P.primary) & set(P.collapsed), P.int_rule("details_max_depth")),
      (["Where am I?", "Semantic Relationships", "Recall", "L0", "L1", "L2"], set(), 1))
check("Y primary parts are 09 §6.1 parts (short names)", [p for p in P.primary if p not in [vm.short_part(x) for x in P.parts]], [])
check("Y required expansions to complete L1/L2 = 0 (Q, V, X views)", [RB.metrics(t, g, SKILL)["primary_expansions"] for t, g in
      ((qt, qg), (vt, y_graph), (xt, (px.root / GRAPH_F).read_text(encoding="utf-8")))], [0, 0, 0])
y_open = lambda b: [h for h in re.findall(r"^#### (.+)$", b.split("<details>")[0] + "".join(x.split("</details>", 1)[-1] for x in b.split("<details>")[1:]), re.M)]  # noqa: E731
check("Y every primary part of each concept is a visible #### heading, outside <details>",
      [[p for p in P.parts if vm.short_part(p) in P.primary and (f"#### {p}\n" in kn(i) or f"<strong>{p}</strong>" in kn(i)) and p not in y_open(kn(i))]
       for i in kn_ids], [[]] * len(kn_ids))
check("Y advanced material progressively disclosed: L3 / L4 / Retrieval / Reference only as <summary> lines",
      sorted({s for i in kn_ids for s in summaries(kn(i))}), ["L3 — Theory", "L4 — Formalism", "Reference", "Retrieval"])
check("Y Learning Path names every part, collapsed ones marked (theory findable without search)", path_line(kn(VB)),
      "L0 → L1 → L2 → L3 (collapsed) → L4 (collapsed) → Example → Retrieval (collapsed) → Reference (collapsed)")
check("Y visible lines decrease vs VIS-07 rule; nesting stays 1; nothing primary collapsed",
      (ym_new["lines_visible"] < ym_old["lines_visible"], ym_new["details_max_depth"], ym_old["primary_expansions"], ym_new["primary_expansions"]),
      (True, 1, 0, 0))
check("Y full raw knowledge present: same reader text, links and order as the VIS-07 render (markers removed)",
      (y_legacy != vt, x_content(y_legacy) == x_content(vt), vm.link_targets(y_legacy) == vm.link_targets(vt)), (True, True, True))
y_nav = lambda t: [a for a in vm.anchors_of(t) if a in set(P.anchor.values()) or re.fullmatch(r"(kn|hs)-[0-9a-f]{8}", a)]  # noqa: E731
check("Y navigation anchors unchanged; no link points to a removed part-heading slug",
      (y_nav(y_legacy) == y_nav(vt), [t for t in vm.link_targets(vt) if t not in vm.anchors_of(vt)]), (True, []))
check("Y Human Sync sections byte-identical (HS HUMAN layer stays open, 09 §15)",
      [k for k, b in blocks(vt).items() if k.startswith(("HS:", "MODEL", "JOURNEY", "INDEX")) and blocks(y_legacy).get(k) != b], [])
check("Y Markdown without JavaScript: only details / summary / strong / a-id HTML in the view",
      sorted(set(re.findall(r"</?([a-z]+)", re.sub(r"```.*?```", "", vt, flags=re.S)))), ["a", "details", "strong", "summary"])
X_L2 = x_part(xk(X1), "#### L2 — Mechanism")
check("Y V-26: primary mechanism (L2) moved into <details>",
      x_crafted(lambda t: t.replace(f"#### L2 — Mechanism\n\n{X_L2}", f"<details>\n<summary><strong>L2 — Mechanism</strong></summary>\n\n{X_L2}\n\n</details>")), ["V-26"])
check("Y V-26: prerequisite Recall hidden in <details> (also V-21 / V-23 / V-25: drifted Concept Home)",
      x_crafted(lambda t: t.replace(rblock(xk(X2)), f"<details>\n<summary><strong>Recall</strong></summary>\n\n{rblock(xk(X2))}\n\n</details>")),
      ["V-21", "V-23", "V-25", "V-26"])
y_nest = lambda t: t.replace("<details>\n<summary><strong>L3 — Theory</strong></summary>\n\nDurağanlık varsayımı zayıftır.\n\n</details>",  # noqa: E731
                             "<details>\n<summary><strong>L3 — Theory</strong></summary>\n\n<details>\n<summary><strong>More</strong></summary>\n\n"
                             "Durağanlık varsayımı zayıftır.\n\n</details>\n\n</details>")
check("Y V-26: nested <details> beyond details_max_depth", (x_crafted(y_nest), RB.metrics(y_nest(xt), (px.root / GRAPH_F).read_text(encoding="utf-8"), SKILL)["details_max_depth"]),
      (["V-26"], 2))
check("Y V-25: Retrieval left open (VIS-07 shape)", x_crafted(lambda t: t.replace(
      "<details>\n<summary><strong>Retrieval</strong></summary>\n\nHoldout neden seçime girmez?\n\n</details>", "#### Retrieval\n\nHoldout neden seçime girmez?")), ["V-25"])
vx.f.write_text(y_nest(xt), encoding="utf-8")
check("Y repair: nested section rewritten from state; == rebuild", (vx.repair()[1], vtext(px) == xt), ("REPAIRED", True))
vv.f.write_text(y_legacy, encoding="utf-8")
yl_found, yl_res = [c for c, _ in vv.integrity(y_legacy)], vv.repair()[1]
yl_after = blocks(vtext(pv))
check("Y VIS-07 view -> V-25 added; repair rewrites exactly the KN sections with Retrieval; == rebuild",
      ("V-25" in yl_found and "V-25" not in [c for c, _ in vv.integrity(vt)], yl_res,
       sorted(k for k in yl_after if yl_after[k] != blocks(y_legacy).get(k)), vtext(pv) == vt),
      (True, "REPAIRED", sorted(k for k in blocks(vt) if "<summary><strong>Retrieval</strong></summary>" in blocks(vt)[k]), True))
check("Y template: Retrieval collapsed and marked; L0-L2 open headings",
      ("<summary><strong>Retrieval</strong></summary>" in tpl, "#### Retrieval" in tpl, "Retrieval (collapsed)" in tpl,
       all(f"#### {p}\n" in tpl for p in ("L0 — Map", "L1 — Simple Mental Model", "L2 — Mechanism", "Where am I?", "Semantic Relationships", "Recall"))),
      (True, False, True, True))

# Test Z - readability and navigation integrity: card corruptions caught with their location (07 §V, V-27; CLS-10 / VIS-09)
Z0, Z1, Z2, Z3, Z4, Z5 = (f"KN-0000a90{i}" for i in range(6))
Z_NODES = [node(Z0, "Project Root", "ROOT"),
           node(Z1, "Data Pipeline", "CONCEPT", Z0, "L1; L2; L3", arts=LIGHT_X, events="LE-LP-20261112-01-01", meaning="Ham veriyi skora taşıyan sıra."),
           node(Z2, "Model Family", "CONCEPT", Z0, "L1; L2", arts=LIGHT_A, events="LE-LP-20261028-01-01", meaning="Aday modeller.")] + \
          [node(i, n, "CONCEPT", Z2, "L1", arts=LIGHT_A, events="LE-LP-20261028-01-01", meaning=f"{n} anlamı.") for i, n in ((Z3, "Child A"), (Z4, "Child B"), (Z5, "Child C"))]
Z_EDGES = [wedge("KE-0001", Z2, "USES", Z1, "Model ailesi pipeline çıktısını kullanır."), wedge("KE-0002", Z3, "PART_OF", Z1, "A pipeline'ın da parçasıdır."),
           wedge("KE-0003", Z1, "NEXT", Z2, "Sonra modeller.")]
pz = project("pz", steps=2)
vz = View(P, pz.root)
sync(pz, vz)
light(pz, LIGHT_A, "x", L_LIGHT)
light(pz, LIGHT_X, "Pipeline", X_LIGHT)
write_graph(pz, 1, Z_NODES, Z_EDGES)
vz.on_map_sync(None)
zt = vtext(pz)
zb = blocks(zt)
zS = vz.sources()
k1, k2, k3 = f"KN:{Z1}", f"KN:{Z2}", f"KN:{Z3}"
Z_RUNS = []


def zd(fn, S=None):
    """07 §V findings of a corrupted copy of the Z view: [(check_id, where)]; the file on disk is never changed."""
    out = [(c, w) for c, _, w in vz.diagnose(fn(zt), S)]
    Z_RUNS.append(out)
    return out


def z_graph(**parents):
    """Sources with changed parent_id values (graph corruption without writing the graph)."""
    return dict(zS, nodes=[dict(n, parent_id=parents.get(n["node_id"], n["parent_id"])) for n in zS["nodes"]])


z_path = lambda k: re.search(r"^#### Learning Path\n\n(.+)$", zb[k], re.M).group(1)  # noqa: E731
z_used = ">   - **Used here:** Model ailesi pipeline çıktısını kullanır. (USES)"
z_rel = "- **Model Family** — USES → [Data Pipeline](#kn-0000a901)"
z_l2 = x_part(zb[k1], "#### L2 — Mechanism")
z_jline = [l for l in zb["JOURNEY"].splitlines() if l.startswith("- [")][0]
check("Z fixture: local map, Also part of, Recall, reading order and a two-unit journey; view clean; == rebuild",
      ("```mermaid" in zb[k2], "Also part of:" in zb[k3], "#### Recall" in zb[k2], "Reading order" in zb[k1], len(re.findall(r"^- \[", zb["JOURNEY"], re.M)),
       vz.diagnose(zt), zt == vz.rebuild()), (True, True, True, True, 2, [], True))
# card test plan: every listed corruption caught, located at the broken concept / link / section
z_del = zd(lambda t: t.replace(f'<a id="{Z1.lower()}"></a>\n', ""))
check("Z delete anchor: V-04 FAIL at the concept, V-01 at every section linking to it",
      (z_del[0], sorted({w.split(" -> ")[0] for c, w in z_del if c == "V-01"}), {w.split(" -> ")[1] for c, w in z_del if c == "V-01"}),
      (("V-01", f"INDEX -> #{Z1.lower()}"), ["INDEX", k2, k3, "MAP"], {f"#{Z1.lower()}"}))
check("Z delete anchor: V-04 located", ("V-04", k1) in z_del, True)
check("Z break breadcrumb -> V-17 at that concept",
      zd(lambda t: t.replace("→ [Model Family](#kn-0000a902) → **Child A**", "→ [Child B](#kn-0000a904) → **Child A**")), [("V-17", k3)])
check("Z swap dependency type -> V-21 at that concept", zd(lambda t: t.replace(z_rel, z_rel.replace("USES", "DEPENDS_ON"))), [("V-21", k2)])
check("Z duplicate edge (Concept Home) -> V-21 at that concept", zd(lambda t: t.replace(z_rel, f"{z_rel}\n{z_rel}")), [("V-21", k2)])
z_mrel = "- [Model Family](#kn-0000a902) — USES → [Data Pipeline](#kn-0000a901)\n"
check("Z duplicate edge (Knowledge Map) -> V-20 at MAP", zd(lambda t: t.replace(z_mrel, z_mrel * 2)), [("V-20", "MAP")])
check("Z Recall Capsule points to the wrong concept -> V-23 at that concept",
      zd(lambda t: t.replace("> - [Data Pipeline](#kn-0000a901) — Ham", "> - [Child A](#kn-0000a903) — Ham")), [("V-23", k2)])
check("Z unsupported recall statement -> V-23 at that concept",
      zd(lambda t: t.replace(z_used, f"{z_used}\n>   - **Used here:** Model ailesi pipeline'ı yeniden yazar. (USES)")), [("V-23", k2)])
check("Z required L2 hidden in <details> -> V-26 at that concept",
      zd(lambda t: t.replace(f"#### L2 — Mechanism\n\n{z_l2}", f"<details>\n<summary><strong>L2 — Mechanism</strong></summary>\n\n{z_l2}\n\n</details>")), [("V-26", k1)])
check("Z orphan concept (parent missing in the graph) -> V-19 names the node and its state",
      [x for x in zd(lambda t: t, z_graph(**{Z4: "KN-0000dead"})) if x[0] == "V-19"], [("V-19", f"{Z4} (MISSING_PARENT)")])
check("Z Human Sync unit removed from the Journey -> V-18 at JOURNEY", zd(lambda t: t.replace(z_jline + "\n", "")), [("V-18", "JOURNEY")])
check("Z navigation cycle rule: hierarchy cycle -> V-19 names the cycle nodes and the children whose chain enters it",
      [x for x in zd(lambda t: t, z_graph(**{Z2: Z3})) if x[0] == "V-19"],
      [("V-19", f"{Z2} (CYCLE)"), ("V-19", f"{Z3} (CYCLE)"), ("V-19", f"{Z4} (CYCLE)"), ("V-19", f"{Z5} (CYCLE)")])
# V-27: graph-derived Concept Home structure and Learning Path
check("Z V-27 local map child removed", zd(lambda t: t.replace(f'    KN_0000a902 --> KN_0000a904["Child B ({Z4})"]\n', "")), [("V-27", k2)])
check("Z V-27 local map relation swapped", zd(lambda t: t.replace("KN_0000a902 -- USES --> KN_0000a901[", "KN_0000a902 -- DEPENDS_ON --> KN_0000a901[")),
      [("V-27", k2)])
check("Z V-27 Also part of removed", zd(lambda t: t.replace("Also part of: [Data Pipeline](#kn-0000a901)\n\n", "")), [("V-27", k3)])
check("Z V-27 Learning depth level dropped", zd(lambda t: t.replace("Learning depth: L1 · L2 · L3 · Source", "Learning depth: L1 · L2 · Source")), [("V-27", k1)])
check("Z V-27 Learning Path drops a shown part (L2)", zd(lambda t: t.replace(z_path(k1), z_path(k1).replace(" → L2", ""))), [("V-27", k1)])
check("Z V-27 Learning Path loses a collapsed mark", zd(lambda t: t.replace(z_path(k1), z_path(k1).replace("L3 (collapsed)", "L3"))), [("V-27", k1)])
check("Z V-27 Learning Path names a part the section does not show",
      zd(lambda t: t.replace(z_path(k2), z_path(k2) + " → L3 (collapsed)")), [("V-27", k2)])
# failure diagnostics: link, anchor, marker line, duplicate section
check("Z broken link located by section and target",
      zd(lambda t: t.replace("Next: [Model Family](#kn-0000a902)", "Next: [Model Family](#kn-0000beef)")), [("V-01", f"{k1} -> #kn-0000beef"), ("V-17", k1)])
check("Z duplicate navigation anchor located by anchor",
      zd(lambda t: t.replace("#### L1 — Simple Mental Model\n\n", "#### L1 — Simple Mental Model\n\n##### Knowledge Map\n\n", 1)), [("V-16", "#knowledge-map")])
z_end = zt.splitlines().index(f"<!-- SITL:KN:{Z2}:START depth=L1;L2 -->") + 1
check("Z broken marker located by section and line", zd(lambda t: t.replace(f"<!-- SITL:KN:{Z2}:END -->\n", "")), [("V-03", f"{k2} line {z_end}")])
check("Z duplicate section located by key", zd(lambda t: t.replace(zb[k3], zb[k3] + "\n\n" + zb[k3])), [("V-02", k3)])
check("Z every corruption finding carries a location", [x for run in Z_RUNS for x in run if x[1] in ("", "-")], [])
check("Z integrity() keeps its contract: the (check_id, severity) view of diagnose()",
      vz.integrity(zt.replace(z_rel, z_rel.replace("USES", "DEPENDS_ON"))), [("V-21", "WARNING")])
# repair: only the located sections; == rebuild
vz.f.write_text(zt.replace("Also part of: [Data Pipeline](#kn-0000a901)\n\n", "").replace(f'    KN_0000a902 --> KN_0000a904["Child B ({Z4})"]\n', ""),
                encoding="utf-8")
z_pre = blocks(vtext(pz))
z_found, z_res = vz.repair()
check("Z V-27 repair rewrites exactly the located sections; == rebuild",
      (z_found, z_res, sorted(k for k, b in blocks(vtext(pz)).items() if b != z_pre[k]), vtext(pz) == zt),
      ([("V-27", "WARNING")], "REPAIRED", [k2, k3], True))
check("Z authoritative sources unchanged by every check and repair", vz.sources() == zS, True)

# Test AA - source event reference links (09 §6.7; CLS-14 / VIS-10 F-4)
A1, A2, A3, A4, A5, A6 = (f"KN-0000ee0{i}" for i in range(1, 7))
AA_L1 = ("Ayrıntı event 02'dedir. Yine Event 02. Çift sahip event 03. Section'sız event 04. Sahipsiz event 07.\n\n"
         "Kod `event 02` ve [event 02](#project-home) değişmez.")
AA_L2 = "```text\nadım → event 02\n```\n\nAkış (event 02)."
AA_NODES = [node(ROOT_U, "Project Root", "ROOT"),
            cnode(A1, "Leakage Lesson", depth="L1; L2", events="LE-LP-20261028-01-01"),
            node(A2, "Split Lesson", "CONCEPT", ROOT_U, "L1", arts=LIGHT_X, events="LE-LP-20261028-01-02"),
            node(A3, "Twin One", "CONCEPT", ROOT_U, "L1", arts=LIGHT_X, events="LE-LP-20261028-01-03"),
            node(A4, "Twin Two", "CONCEPT", ROOT_U, "L1", arts=LIGHT_X, events="LE-LP-20261028-01-03"),
            node(A5, "Debt Only", "CONCEPT", ROOT_U, "-", status="DEBT", events="LE-LP-20261028-01-04"),
            node(A6, "Other Pass", "CONCEPT", ROOT_U, "L1", arts=LIGHT_X, events="LE-LP-20261028-02-02")]
paa = project("paa", steps=1)
light(paa, LIGHT_A, "x", dict(L_LIGHT, **{"L1 — Simple Explanation": AA_L1, "L2 — Mechanism": AA_L2}))
light(paa, LIGHT_X, "Pipeline", X_LIGHT)
write_graph(paa, 1, AA_NODES, [])
vaa = View(P, paa.root)
vaa.update([])
aat = vtext(paa)
aa1 = blocks(aat)[f"KN:{A1}"]
aaS = vaa.sources()
AA_LINK = re.compile(r"\[([Ee]vent \d+)\]\(#kn-[0-9a-f]{8}\)")
a2 = f"(#{A2.lower()})"
check("AA unique owner with a section: reference linked to the owner's KN section, suffix outside the link, case kept",
      (f"Ayrıntı [event 02]{a2}'dedir." in aa1, f"Yine [Event 02]{a2}." in aa1, f"Akış ([event 02]{a2})." in aa1), (True, True, True))
check("AA pass taken from the artifact path: event 02 never resolves to the same number in another pass", f"(#{A6.lower()})" in aa1, False)
check("AA ambiguous (two owners), no section (DEBT) and no owner: text unchanged, no link",
      ("Çift sahip event 03." in aa1, "Section'sız event 04." in aa1, "Sahipsiz event 07." in aa1,
       any(f"(#{x.lower()})" in aa1 for x in (A3, A4, A5))), (True, True, True, False))
check("AA code span, code block and existing link unchanged",
      ("Kod `event 02` ve [event 02](#project-home) değişmez." in aa1, "adım → event 02\n" in aa1), (True, True))
aa_out = vaa.event_links(aaS, AA_L1, LIGHT_A)
check("AA outcomes per reference (code span and existing link not references)",
      aa_out[1], [("event 02", "LINKED"), ("Event 02", "LINKED"), ("event 03", "AMBIGUOUS"), ("event 04", "MISSING"), ("event 07", "MISSING")])
check("AA artifact path without a pass: every reference MISSING, text unchanged",
      vaa.event_links(aaS, AA_L1, "docs/learning/other/LIGHT_ULA.md"), (AA_L1, [(r, "MISSING") for r in ("event 02", "Event 02", "event 03", "event 04", "event 07")]))
aa_off = copy.copy(P)
aa_off.event_ref = dict(P.event_ref, reference=re.compile(r"(?!)()"))
check("AA visible text preserved: unwrapping event links gives exactly the view rendered without §6.7",
      (AA_LINK.sub(r"\1", aat) == View(aa_off, paa.root).rebuild(), len(AA_LINK.findall(aat))), (True, 3))
check("AA deterministic: rebuild twice byte-identical and == the written view", (vaa.rebuild() == vaa.rebuild(), vaa.rebuild() == aat), (True, True))
check("AA view clean: no integrity finding, no broken link", (vaa.diagnose(aat), vaa.broken_links(aat, View.spans(aat))), ([], []))
check("AA event link to a missing anchor -> V-01 located at the concept",
      [x for x in [(c, w) for c, _, w in vaa.diagnose(aat.replace(f"[event 02]{a2}'dedir", "[event 02](#kn-0000beef)'dedir"))] if x[0] == "V-01"],
      [("V-01", f"KN:{A1} -> #kn-0000beef")])
AA_CODE = ("Çift ``a `b` event 02`` ve ``event 02``.\n~~~text\nevent 02\n~~~\nevent 02 tilde sonrası.\n\n"
           "    event 02 girinti\n    ve event 02\nevent 02 girinti sonrası.\n```text\nevent 02\n```\nevent 02 fence sonrası.\n\n    event 02 tek satır\nevent 02 tek satır sonrası.")
aa_code = vaa.event_links(aaS, AA_CODE, LIGHT_A)
check("AA double-backtick span, ~~~ fence and indented code block unchanged",
      ("Çift ``a `b` event 02`` ve ``event 02``.\n~~~text\nevent 02\n~~~\n" in aa_code[0],
       "\n\n    event 02 girinti\n    ve event 02\n" in aa_code[0], "```text\nevent 02\n```\n" in aa_code[0]), (True, True, True))
check("AA reference right after a ~~~ fence, an indented block and a ``` fence still linked",
      aa_code, (AA_CODE.replace("\nevent 02 ", f"\n[event 02]{a2} "), [("event 02", "LINKED")] * 4))
check("AA authoritative sources and artifacts unchanged", (vaa.sources() == aaS, "event 02'dedir" in (paa.root / LIGHT_A).read_text(encoding="utf-8")), (True, True))

# Test AB - Learning Sessions link on Project Home (09 §3.1; CLS-25): link only, newest sessions_max, no notes -> no line
pab = project("pab", steps=2)
vab = View(P, pab.root)
sync(pab, vab)
light(pab, LIGHT_A, "x", L_LIGHT)
write_graph(pab, 1, rn, r_edges)
vab.on_map_sync(None)
check("AB no session note -> no Learning Sessions line", "Learning Sessions" in blocks(vtext(pab))["INDEX"], False)
for w in ("WS-20991201-01", "WS-20991201-02", "WS-20991202-01", "WS-20991203-01"):
    (pab.root / "docs/learning/sessions" / w).mkdir(parents=True)
    (pab.root / "docs/learning/sessions" / w / "ADAPTIVE_LEARNING.md").write_text("# Adaptive Learning\n", encoding="utf-8")
(pab.root / "docs/learning/sessions/WS-20991204-01").mkdir()
check("AB index refresh after a note", vab.update(["INDEX"]), "UPDATED")
ab = blocks(vtext(pab))["INDEX"]
check("AB newest sessions_max notes linked, sessions without a note skipped",
      re.findall(r"\[(WS-[0-9-]+)\]\(sessions/\1/ADAPTIVE_LEARNING\.md\)", ab), ["WS-20991203-01", "WS-20991202-01", "WS-20991201-02"])
check("AB line format = 09 §3.1", re.search(r"^\*\*Learning Sessions:\*\* \[<session_id>\]\(sessions/<session_id>/ADAPTIVE_LEARNING\.md\) · …$",
      (SKILL / "references" / "09_KNOWLEDGE_VIEW.md").read_text(encoding="utf-8"), re.M) is not None, True)
check("AB link targets exist relative to the view", [t for t in re.findall(r"\]\((sessions/[^)]+)\)", ab) if not (pab.root / "docs/learning" / t).exists()], [])
check("AB view clean with session links", vab.integrity(vtext(pab)), [])
check("AB Project Home keeps its other blocks", bold(ab)[:5], ["Start here:", "Human Sync", "Learning", "Knowledge Architecture:", "Open Questions / Learning Debt:"])

report(RESULTS)
