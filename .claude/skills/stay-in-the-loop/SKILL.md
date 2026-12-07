---
name: stay-in-the-loop
description: Run the project's manual System Design + Problem-Pattern DSA + ULA learning workflow, maintain project learning coverage, and teach interactively during real work in an explicitly activated Work Mode.
disable-model-invocation: true
user-invocable: true
argument-hint: "[latest | pending | catch-up | show skipped | resume | new | abandon <pass-id> | map [<node-id> [L1-L4] | debt | sync] | concept <concept-id> | library | experiences | debt | integrity | sync [latest | pending | catch-up | <work-unit-id>] | work [<task> | resume <session-id> | stop | status] | <work-unit-id>]"
hooks:
  UserPromptSubmit:
    - hooks:
        - type: command
          command: 'S=scripts/work_mode_hook.py; F="$CLAUDE_PLUGIN_ROOT/$S"; [ -f "$F" ] || F="$CLAUDE_PROJECT_DIR/.claude/skills/stay-in-the-loop/$S"; [ -f "$F" ] || F="$HOME/.claude/skills/stay-in-the-loop/$S"; [ -f "$F" ] && uv run --no-project python "$F"; exit 0'
---

# /stay-in-the-loop — Entry Router

Bu dosya `/stay-in-the-loop` için tek giriş noktasıdır.
Ayrıntılı kurallar burada değildir. Her adım ilgili reference dosyasına route edilir.

Argüman: `$ARGUMENTS`

---

## 1. Manual only

```text
Normal project work         → Learning OFF
/stay-in-the-loop           → Learning ON (işten sonra)
/stay-in-the-loop work ...  → Work Mode (iş sırasında öğretim; açıkça kapatılana kadar bu session'da)
```

- Bu skill yalnız kullanıcı `/stay-in-the-loop` yazdığında çalışır.
- Work Mode yalnız `work` ile başlar. Bu session'ın sonraki prompt'larında hook hatırlatması ile sürer; yeni session'a geçmez (`references/amml/WORK_MODE.md` §3).
- Model bu skill'i kendisi çağıramaz (`disable-model-invocation: true`).
- Learning OFF iken passive tracking yoktur. Learning event, queue, coverage ledger, Human Synchronization, ULA ve checkpoint sorusu yoktur.
- Work unit history `/stay-in-the-loop` anında project evidence üzerinden reconstruct edilir.

## 2. Primary learning axis

```text
Real Data Science / ML project
↓
System Design = PRIMARY ENGINEERING LEARNING AXIS
↓
DSA only when computationally relevant
↓
AI-assisted implementation
↓
Human Synchronization
↓
ULA only when a knowledge gap exists
```

## 3. Authority

Domain ownership determines authority.

| Domain | Authoritative kaynak |
|---|---|
| Project-learning lifecycle | `references/00_MASTER_SYSTEM_SPEC.md` |
| Learning architecture, L0–L4, ULA roles, ULA terminology | `ula/ULA_SPECIFICATION.md` + `ula/` rol dosyaları |

ULA terimleri canonical'dır. Master terimleri alias olarak kabul edilir (ör. `L1 — Simple Explanation`, alias: Simple Meaning).

## 4. Language

User-facing learning content:

- Türkçe açıklama,
- İngilizce canonical technical term,
- ASD-STE100 yaklaşımı: kısa cümle, bir cümlede bir fikir, sabit terim.

Outside knowledge: `ALLOWED WITH LABELS`. Project facts için project sources authoritative'dir. Source-derived bilgi ile outside knowledge ayrı etiketlenir.

## 5. State layers

| Katman | Konum | Yazma |
|---|---|---|
| UNIVERSAL SKILL LOGIC | Bu skill klasörü | Runtime'da read-only kabul edilir. Buraya state yazma. |
| PROJECT-SPECIFIC STATE | `<ACTIVE_PROJECT_ROOT>/docs/learning/` | `/stay-in-the-loop` yazar |
| PERSONAL CROSS-PROJECT STATE | `LEARNING_CONFIG.md → personal_library_path` | Yalnız yapılandırılmışsa |

`ACTIVE_PROJECT_ROOT` = çağrı başındaki primary working directory'nin git top-level'ı (`references/01_OPERATIONAL_CORE.md` §0). Additional working directory, personal library, example veya başka repository project seçmez. Belirlenemezse `BLOCKED`.

`personal_library_path` hard-code edilmez. Yapılandırılmadıysa hata verme. Kullanıcıya sor: yapılandır / `LOCAL_TEMPORARY` / ertele (`references/06_KNOWLEDGE_PERSISTENCE.md` §2.2).

## 6. Arguments

| Argüman | Anlam |
|---|---|
| (boş) | Tam router. Gap varsa scope sor. |
| `latest` | Scope = son work unit |
| `pending` | Scope = DEFERRED / PARTIAL queue |
| `catch-up` | Scope = bütün açık gap |
| `show skipped` | SKIPPED_BY_USER birimlerini de göster |
| `<work-unit-id>` | Scope = bu work unit (ör. issue key, commit, phase step) |
| `resume` | Active pass'e devam et (`04` §10.2) |
| `new` | Active pass varken yeni pass başlat; overlap → CONFLICT (`04` §10.3) |
| `abandon <pass-id>` | Pass'i `ABANDONED` yap; ledger açık kalır (`04` §10.4) |
| `map` | Root Knowledge Map (`05` §12). Coverage çalışmaz. |
| `map <node-id>` | Recursive local zoom (`05` §13) |
| `map <node-id> L1`…`L4` | Depth view; yalnız mevcut seviye (`05` §14) |
| `map debt` | `DEBT` node listesi |
| `map sync` | `COMPLETE` pass'lerde bekleyen map sync (`05` §8) |
| `concept <concept-id>` | Pointer + Concept Home (`06` §24) |
| `library` | Personal library status / index; promotion önerisi (`06` §24) |
| `experiences` | Experience Note listesi (`06` §24) |
| `debt` | `OPEN` Knowledge Debt (`06` §24) |
| `integrity` | Final Integrity + derived repair önerisi. Pass, coverage, ULA yok (`07` §L.6) |
| `work [<iş>]` / `work resume <session-id>` / `work stop` / `work status` | Work Mode (`references/amml/WORK_MODE.md`). Session id: `${CLAUDE_SESSION_ID}`. Writer: `${CLAUDE_SKILL_DIR}/scripts/sitl_learning.py`. Coverage ve pass çalışmaz. |
| `sync [latest / pending / catch-up / <work-unit-id>]` | Standalone incremental Human Sync. ULA, coverage ve debt yok (`08` §7, §11). İlk token `sync` her zaman bu mode'dur; custom scope değildir. `map sync` map komutudur. |

Argüman belirsizse tahmin etme. Kullanıcıya sor.

## 7. Run router

| # | Adım | Reference | Durum |
|---|---|---|---|
| 1 | LOAD PROJECT CONFIG / STATE | `references/01_OPERATIONAL_CORE.md` §1 | IMPLEMENTED |
| 2 | DISCOVER CURRENT WORK UNITS | `references/02_COVERAGE_PROTOCOL.md` §3–§6 | IMPLEMENTED |
| 3 | COVERAGE CHECK | `references/02_COVERAGE_PROTOCOL.md` §6 | IMPLEMENTED |
| 4 | SCOPE RESOLUTION | `references/02_COVERAGE_PROTOCOL.md` §8 | IMPLEMENTED |
| 5 | HUMAN SYNCHRONIZATION | `references/03_HUMAN_SYNC_PROTOCOL.md` §3–§7 | IMPLEMENTED |
| 6 | LEARNING EVENT EXTRACTION | `references/03_HUMAN_SYNC_PROTOCOL.md` §8–§10 | IMPLEMENTED |
| 7 | KNOWLEDGE PRIORITY + EVENT DISPOSITION + HANDOFF | `references/03_HUMAN_SYNC_PROTOCOL.md` §11–§17 | IMPLEMENTED |
| 8 | ULA ROUTING + EARLY COMPLETION CHECK | `references/04_ULA_PROTOCOL.md` §3–§5 | IMPLEMENTED |
| 9 | LIGHT ULA / FULL ULA (retrieval prompt dahil) | `references/04_ULA_PROTOCOL.md` §6–§8 | IMPLEMENTED |
| 10 | COVERAGE COMPLETION COMMIT (unit bazında) | `references/04_ULA_PROTOCOL.md` §11 + `references/02_COVERAGE_PROTOCOL.md` §9–§10 | IMPLEMENTED |
| 11 | MAP SYNC: SEMANTIC GRAPH + HORIZONTAL MAP | `references/05_MINDMAP_PROTOCOL.md` §6–§12 | IMPLEMENTED (yalnız pass COMPLETE ise; completion'ı geri almaz) |
| 12 | KNOWLEDGE PERSISTENCE | `references/06_KNOWLEDGE_PERSISTENCE.md` §5–§22.1 | IMPLEMENTED (post-completion; completion'ı geri almaz) |
| 13 | FINAL INTEGRITY → DONE | `references/07_INTEGRITY_CHECKS.md` §L (§C, §E, §U, §M, §P, §V dahil) | IMPLEMENTED |

Startup'ta active pass varsa önce resume / new / abandon sorulur (`references/04_ULA_PROTOCOL.md` §10). Resume, pass'in `current_stage` adımından devam eder.

`map ...` argümanları run loop'u çalıştırmaz. Doğrudan `references/05_MINDMAP_PROTOCOL.md` §15'e gider.
`concept`, `library`, `experiences`, `debt` argümanları run loop'u çalıştırmaz. Doğrudan `references/06_KNOWLEDGE_PERSISTENCE.md` §24'e gider.
`integrity` argümanı run loop'u çalıştırmaz. Doğrudan `references/07_INTEGRITY_CHECKS.md` §L.6'ya gider.
`sync ...` argümanları run loop'u çalıştırmaz. Doğrudan `references/08_HUMAN_SYNC_STATE.md` §11'e gider. Human Sync persist edilir, sonra STOP.
`work ...` argümanları run loop'u çalıştırmaz. Doğrudan `references/amml/WORK_MODE.md` §2'ye gider.

Genel akış ve dur kuralları: `references/01_OPERATIONAL_CORE.md`.

Human-facing knowledge tek dosyadır: `docs/learning/STAY_IN_THE_LOOP.md` (`references/09_KNOWLEDGE_VIEW.md`). Derived'dir. Adım 7, 11, 12 ve 13 yalnız ilgili section'ı yazar.

Ledger yalnız Discovery, Scope ve Completion Commit ile yazılır (`02_COVERAGE_PROTOCOL.md` §10). Learning pass'te retrieval yalnız ULA artifact içindeki prompt'tur; interactive retrieval session yoktur. İnteraktif soru yalnız Work Mode'dadır (`references/amml/TEACHING_ENGINE.md`).

```text
START → COVERAGE → HUMAN SYNC → ULA → COMPLETION → MAP SYNC → KNOWLEDGE PERSISTENCE → FINAL INTEGRITY → DONE
```

`DONE` tanımı: `references/01_OPERATIONAL_CORE.md` §5. Final integrity `FAIL` ise `DONE` yoktur.

## 8. Load map

Token kuralı: Yalnız aktif adımın dosyasını oku. Bir dosyayı aynı çağrıda tekrar okuma.

| Durum | Oku |
|---|---|
| Startup | Bu dosya + `docs/learning/state/LEARNING_CONFIG.md` + `docs/learning/state/LEARNING_STATE.md` |
| Coverage | `references/01_OPERATIONAL_CORE.md` + `references/02_COVERAGE_PROTOCOL.md` + `references/07_INTEGRITY_CHECKS.md` §C + `docs/learning/state/COVERAGE_LEDGER.md` |
| Human Sync | `references/03_HUMAN_SYNC_PROTOCOL.md` + `templates/LEARNING_PASS_TEMPLATE.md` + `templates/HUMAN_SYNC_TEMPLATE.md` + `references/07_INTEGRITY_CHECKS.md` §E + `docs/learning/state/LEARNING_QUEUE.md` §B + unit record reuse (`references/08_HUMAN_SYNC_STATE.md` §12) |
| `sync ...` | `references/08_HUMAN_SYNC_STATE.md` + `references/03_HUMAN_SYNC_PROTOCOL.md` §4–§7 + `references/07_INTEGRITY_CHECKS.md` §S + `docs/learning/sync/HUMAN_SYNC_STATE.md` + `PROJECT_SYNC_CONTEXT.md`. Record ve evidence yalnız `08` §8 planı kadar. |
| ULA Routing / Completion | `references/04_ULA_PROTOCOL.md` + pass `LEARNING_PASS.md` + `references/07_INTEGRITY_CHECKS.md` §U |
| Light ULA | `references/04_ULA_PROTOCOL.md` + `templates/LIGHT_ULA_TEMPLATE.md` + gerekli project evidence |
| Full ULA | Sırayla, aynı anda değil: `ula/LEARNING_ARCHITECT.md` → user review → `ula/CONTENT_BUILDER.md` → `ula/LEARNING_AUDITOR.md`. Stage başına dosyalar: `references/04_ULA_PROTOCOL.md` §12 |
| Map sync / `map ...` | `references/05_MINDMAP_PROTOCOL.md` + `docs/learning/maps/SEMANTIC_GRAPH.md` (+ `HORIZONTAL_MAP.md`) + `references/07_INTEGRITY_CHECKS.md` §M. Depth view: yalnız ilgili artifact bölümü. |
| Persistence | `references/06_KNOWLEDGE_PERSISTENCE.md` + `references/07_INTEGRITY_CHECKS.md` §P + registry + yalnız candidate Concept Home + yalnız ilgili Experience Map + gerekli `templates/` dosyası (`06` §25) |
| `concept` / `library` / `experiences` / `debt` | `06` §24–§25 içindeki dosyalar. Bütün personal library yüklenmez. |
| Final integrity / `integrity` | `references/07_INTEGRITY_CHECKS.md` + `07` §L.7 sırası. Personal library yalnız configured ve gerekli ise. |
| Work Mode | `references/amml/WORK_MODE.md` + `references/amml/TEACHING_ENGINE.md`. Update sırasında `references/amml/ADAPTIVE_LEARNING_UPDATE.md`. State yalnız writer çıktısı kadar. |
| Knowledge view read / write | `references/09_KNOWLEDGE_VIEW.md` + `STAY_IN_THE_LOOP.md` marker satırları + yalnız hedef section (`09` §9). Bütün dosya okunmaz. |

**Default olarak ASLA otomatik yükleme:**

- `references/00_MASTER_SYSTEM_SPEC.md`
- Historical audit, example veya construction source material (runtime paketinde yoktur)
- Full ULA source set (spec + üç rol + `ula/templates/` birlikte)
- Personal Technical Library (normal project work sırasında hiç; persistence sırasında yalnız `06` §25 kadar)

Master yalnız ambiguity, audit, maintenance veya explicit deep verification gerektiğinde okunur.

## 9. Project-state initialization

Startup'ta `<ACTIVE_PROJECT_ROOT>/docs/learning/state/` veya içindeki dört başlangıç dosyasından biri yoksa bu proje initialize edilmemiştir. Başka project aranmaz. Ayrıntı: `references/02_COVERAGE_PROTOCOL.md` §11.

1. Kullanıcıya initialization gerektiğini bildir.
2. Kullanıcı onayı olmadan dosya oluşturma.
3. Onay varsa yalnız eksik dosyaları `templates/` üzerinden oluştur. Mevcut dosyayı overwrite etme.

```text
docs/learning/
├── state/
│   ├── LEARNING_CONFIG.md     ← templates/LEARNING_CONFIG_TEMPLATE.md
│   ├── LEARNING_STATE.md      ← templates/LEARNING_STATE_TEMPLATE.md
│   ├── COVERAGE_LEDGER.md     ← templates/COVERAGE_LEDGER_TEMPLATE.md
│   ├── LEARNING_QUEUE.md      ← templates/LEARNING_QUEUE_TEMPLATE.md
│   └── UNDERSTANDING_LOG.md   ← yalnız ilk anlama kaydında (templates/UNDERSTANDING_LOG_TEMPLATE.md)
├── passes/
├── experiences/
├── concepts/
├── maps/
├── audits/
├── sync/                      ← yalnız gerektiğinde (`references/08_HUMAN_SYNC_STATE.md` §3)
├── sessions/                  ← yalnız Work Mode (`references/amml/WORK_MODE.md`)
└── STAY_IN_THE_LOOP.md        ← yalnız içerik oluşunca (`references/09_KNOWLEDGE_VIEW.md` §2)
```

Config default değerleri:

```text
project_id            = UNCONFIGURED   (06 §2.1)
project_name          = UNCONFIGURED
personal_library_path = UNCONFIGURED
work_unit_source      = auto
```

Authority: `COVERAGE_LEDGER.md` coverage truth taşır. `LEARNING_STATE.md` ve `LEARNING_QUEUE.md` §A ledger'dan türetilir ve yeniden üretilebilir. `UNDERSTANDING_LOG.md` gösterilmiş anlamanın tek kaydıdır. Coverage `COVERED` anlama demek değildir.

Development repository kuralı: Bu skill'in kendi geliştirme repository'sinde project state oluşturma.

## 10. Must not

- Normal project work sırasında çalışma. İstisna: kullanıcının açtığı Work Mode.
- Skill klasörüne project state yazma.
- File modification time, directory listing order, filename sort veya persistent evidence olmayan çıkarım ile coverage kararı verme.
- Chat context'i tek başına persistent coverage source kabul etme.
- Tek bir `last covered boundary` değerini coverage gerçeği kabul etme.
- Her teknik ayrıntıyı öğretme. Yalnız MUST UNDERSTAND + knowledge gap olan event ULA adayı olur.
- Kullanıcı istemeden HTML üretme.
- Per-level, per-concept veya per-sync ayrı user-facing dosya üretme (`09` §11).
