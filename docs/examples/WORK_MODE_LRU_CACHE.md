# Work Mode example: an LRU cache read

This page shows the files one Work Mode session produced.

> **What this is.** A scripted runtime check of the accepted skill: Claude Code 2.1.335 on Windows, a disposable project, the skill installed as a project skill. The learner's lines were **scripted test input**, not a person. It shows how the records work. It is **not** evidence that anyone learned anything.
>
> **Sanitized.** The Claude Code session id is replaced with `<claude-session-id>`. Nothing else is changed. The skill writes learning content in Turkish with English technical terms; English translations are given below each Turkish excerpt.
>
> **Format note.** The run used an earlier review round of the writer. The current writer adds a `change` column (`BODY`, `STATUS`, `BODY+STATUS`) to the `Revisions` table and writes a `NOTE_UNCHANGED` event when an approved update changes nothing. The run also predates verified teaching delivery (CLS-27): the current writer first records a `LESSON_PLANNED` plan, writes `TEACHING` and `QUESTION` only after the lesson was delivered and the learner replied (with `delivered_at` and a verbatim lesson excerpt as `evidence`), and records a `REPLY` classification before each assessment.

## The conversation

| # | Who | Message (shortened) |
|---|---|---|
| 1 | You | `/stay-in-the-loop work Add a tiny Python function lru_get(cache, key) to cache.py ... After the change is verified, teach me the one concept that matters and ask me one question.` |
| 2 | Claude | Starts session `WS-20261203-01`, writes `lru_get`, runs a hit/miss check (`PASS`), then teaches **LRU recency order** in three steps and asks one question. The turn ends. |
| 3 | You | *"Moving the key to the end marks it as the most recently used one. When the cache is full you pop from the front, and the front is then always the least recently used key, so the eviction choice stays correct in O(1)."* |
| 4 | Claude | Keeps the correct part, names the gap, records `NOT_DEMONSTRATED`. Offers: try again, defer, or close. |
| 5 | You | `/compact`, then *"Which Work Mode session is active right now?"* → `WS-20261203-01 (ACTIVE)` |
| 6 | You | *"Adaptive Learning'i güncelle, bugünlük kapatıyoruz."* (Update Adaptive Learning, we are closing for today.) |
| 7 | Claude | Records the approval, keeps the open point as learning debt, writes note revision 1, closes the session, runs `verify` (`PASS`), and gives a two-part report. |

### Step 2: the teaching turn

Original:

```text
Tek kavram: LRU recency order

- Basit: OrderedDict içindeki sıra, "en son kim kullanıldı" bilgisini tutar. Bu yüzden LRU cache'te
  bir okuma (read) aynı zamanda sırayı güncelleyen bir yazmadır.
- Benzetme: Bir kitap yığını düşün. Okuduğun kitabı yığının en üstüne geri koyarsın. Uzun süre
  dokunulmayan kitaplar altta kalır.
- Proje bağlamı: cache.move_to_end(key) key'i "most recently used" ucuna, yani sona taşır. Projede
  henüz eviction (yer açmak için silme) kodu yok.

Soru (eviction kısmı varsayımsal):
Cache dolunca en baştaki key'in silindiğini düşün. lru_get içinden move_to_end satırını kaldırırsak,
hangi durumda yanlış key silinir? Cache fiilen hangi kurala göre silmeye başlar?
```

Translation:

```text
One concept: LRU recency order

- Simple: the order inside the OrderedDict records "who was used last". So in an LRU cache a read
  is also a write that updates the order.
- Analogy: a stack of books. You put the book you read back on top. Books nobody touches sink.
- Project context: cache.move_to_end(key) moves the key to the "most recently used" end. The project
  has no eviction code yet.

Question (the eviction part is hypothetical):
Assume the front key is removed when the cache is full. If we remove the move_to_end line from
lru_get, when is the wrong key removed? Which rule does the cache then follow?
```

### Step 4: the assessment

```text
Correct part: move_to_end makes the key most recently used, so the front key is always the least
recently used one and popitem(last=False) removes it in O(1).

Missing part: your answer explains what happens while the line is there. The question asked what
happens when it is removed. Recorded as NOT_DEMONSTRATED; the concept is NEEDS_REVIEW. This does not
mean your answer was wrong; the asked part was not shown yet.
```

(Translated from the Turkish reply.)

## The files it wrote

### `docs/learning/sessions/WS-20261203-01/WORK_SESSION_LOG.md`

Evidence and recovery record. Append-only. It never gives a status.

```text
session_id: WS-20261203-01
project_id: PRJ-0000rt03
created_at: 2026-12-03T12:36:22Z
claude_session: <claude-session-id>
transcript: FOUND

## Events

### E-0001 · 2026-12-03T12:36:22Z · ACTIVATED
text: Add lru_get to cache.py

### E-0002 · 2026-12-03T12:36:34Z · TASK
ref: cache.py
text: Added lru_get to cache.py; inline hit and miss assertions PASS

### E-0003 · 2026-12-03T12:36:35Z · TEACHING
concept: LRU recency order
domain: ENGINEERING
ref: cache.py
text: Order of the OrderedDict encodes recency; a read must update it with move_to_end

### E-0004 · 2026-12-03T12:36:37Z · QUESTION
attempt: UA-20261203-01
concept: LRU recency order
domain: ENGINEERING
text: Varsayimsal: cache dolunca en bastaki key siliniyor. lru_get icinden move_to_end satiri
      kaldirilirsa hangi durumda yanlis key silinir ve cache fiilen hangi kurala gore silmeye baslar?

### E-0005 · 2026-12-03T12:36:59Z · LEARNER_RESPONSE
answer_to: UA-20261203-01
transcript_at: 2026-12-03T12:36:43.418Z
quote:
> Moving the key to the end marks it as the most recently used one. When the cache is full you pop
> from the front, and the front is then always the least recently used key, so the eviction choice
> stays correct in O(1).

### E-0006 · 2026-12-03T12:36:59Z · ASSESSMENT
attempt: UA-20261203-02
answer_to: UA-20261203-01
outcome: NOT_DEMONSTRATED
kind: EXPLANATION
response: E-0005
note: Correct for the case with move_to_end. The asked counterfactual (line removed: wrong key
      evicted, resulting policy) was not addressed.

### E-0007 · 2026-12-03T12:37:38Z · UPDATE_APPROVED
transcript_at: 2026-12-03T12:37:28.299Z
closeout: yes
quote:
> Adaptive Learning'i güncelle, bugünlük kapatıyoruz.

### E-0008 · LEARNING_EVENT   event_id: LE-WS-20261203-01-01
### E-0009 · DEFERRED         debt: KD-WS-20261203-01-01
### E-0010 · NOTE_UPDATED     revision: 1, approval: E-0007
### E-0011 · DEACTIVATED      reason: User closed for today
```

Some `claude_session`, `subject` and `request_id` lines are left out, and events E-0008 to E-0011 are shortened to one line each.

### `docs/learning/state/UNDERSTANDING_LOG.md` (authority)

The only record of demonstrated understanding. A status is derived from its rows.

| attempt_id | concept | answer_to | learner_evidence | outcome |
|---|---|---|---|---|
| UA-20261203-01 | LRU recency order | - | - | PENDING |
| UA-20261203-02 | LRU recency order | UA-20261203-01 | Explains that move_to_end marks most recent and front eviction then removes least recent in O(1) | NOT_DEMONSTRATED |

Some columns are left out. Derived status: `NEEDS_REVIEW`. A `DEMONSTRATED` answer to a follow-up of this question would make it `UNDERSTOOD`.

### `docs/learning/state/LEARNING_QUEUE.md` §B (authority for learning debt)

| debt_id | concept | originating_event_id | one_sentence_explanation | priority | debt_status |
|---|---|---|---|---|---|
| KD-WS-20261203-01-01 | LRU recency order | LE-WS-20261203-01-01 | Reads must update OrderedDict order, otherwise front eviction no longer targets the least recently used key | LATER | OPEN |

Some columns are left out.

### `docs/learning/sessions/WS-20261203-01/ADAPTIVE_LEARNING.md` (derived notes)

Written only after the user's approval. Learning material, not learning evidence. Each section says where it came from.

```markdown
# Adaptive Learning — WS-20261203-01

> Role: DERIVED learning material. Not evidence of learning. Status comes only from
> `state/UNDERSTANDING_LOG.md` and `state/LEARNING_QUEUE.md` §B.

## LRU recency order
Source: SESSION (E-0003, E-0005)
Presentation: CAUSAL_CHAIN

`OrderedDict` içindeki sıra, recency bilgisini taşır.

`read` → `move_to_end(key)` → key most recently used olur → baştaki key least recently used olur

## Sıranın her kullanımda güncellenmesi
Source: SUPPLEMENTARY (Python `collections.OrderedDict` davranışı)

Var olan bir key'e yeniden değer atamak onu sona taşımaz. İleride bir `put` fonksiyonu yazılırsa
o da `move_to_end` çağırmalıdır.

## Açık soru
Source: UNRESOLVED

`lru_get` içinden `move_to_end` satırı kaldırılırsa hangi durumda yanlış key silinir? ...
Sonraki oturumda küçük bir erişim sırasını elle takip ederek dene.

## Learning status (derived)

| concept | status | open debt |
|---|---|---|
| LRU recency order | NEEDS_REVIEW | KD-WS-20261203-01-01 |

## Revisions

| revision | at | approval | body_sha256 |
|---|---|---|---|
| 1 | 2026-12-03T12:37:49Z | E-0007 | 23d913cca99496d4 |
```

Two of the five sections (`Ne üzerinde çalıştık`, `Bilinen sınır`) are left out here. Section labels: `SESSION` = discussed in the session, with event references; `SUPPLEMENTARY` = added afterwards, with a required source, never counted as learned; `UNRESOLVED` = still open. The open question is kept without its answer on purpose, so the learner can try it later.
