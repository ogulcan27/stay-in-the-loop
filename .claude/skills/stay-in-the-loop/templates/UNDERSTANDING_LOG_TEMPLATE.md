# Understanding Log

> Template: `.claude/skills/stay-in-the-loop/templates/UNDERSTANDING_LOG_TEMPLATE.md`
> Target: `docs/learning/state/UNDERSTANDING_LOG.md`
> Role: **AUTHORITATIVE RECORD.** Öğrenenin gösterdiği anlamanın tek kaydı. Append-only. Dosya ilk kayıtla oluşur.

Kavram anlama statüsü yalnız bu dosyadan türetilir. Başka dosyada kopya statü tutulmaz.

## Attempts

| attempt_id | recorded_at | concept | subject_ref | answer_to | question | learner_evidence | outcome | note |
|---|---|---|---|---|---|---|---|---|

| Alan | Değerler |
|---|---|
| `attempt_id` | `UA-YYYYMMDD-NN`. Benzersiz. Değişmez. Tekrar kullanılmaz. |
| `concept` | Canonical technical term. Queue §B `concept` ile aynı kimlik. |
| `subject_ref` | `KD-...` · `LE-...` · `CH-...` · `-`. `KD-`: queue §B'de var olan debt; debt `concept` = satır `concept`. `OPEN` debt'i kapatan `DEMONSTRATED` satırı o debt'in `KD-` ref'ini taşır; taşımazsa write yok (`07` P-30). Değerlendirme satırı sorusunun `subject_ref`'ini taşır. |
| `answer_to` | Soru satırı: `-`. Değerlendirme satırı: aynı `concept` için `PENDING` satırının `attempt_id`'si. |
| `learner_evidence` | Öğrenenin kendi cevabının kısa özeti. Soru satırı: `-`. Değerlendirme satırında boş olamaz. |
| `outcome` | `PENDING` · `DEMONSTRATED` · `NOT_DEMONSTRATED` |
| `note` | Düzeltilen yanlış fikir ve doğru fikir, kısa. `NOT_DEMONSTRATED` satırında zorunlu: eksik veya yanlış zorunlu öğenin adı; doğru cevap, beklenen değer veya çözüm yazılmaz (`references/amml/TEACHING_ENGINE.md` §8.5). Yoksa `-`. |

## Understanding status (derived)

Concept başına, satır sırasıyla:

| Durum | Statü |
|---|---|
| Satır yok | `NOT_STARTED` |
| Son değerlendirme satırı `DEMONSTRATED` | `UNDERSTOOD` |
| Son değerlendirme satırı `NOT_DEMONSTRATED` | `NEEDS_REVIEW` |
| Değerlendirme satırı yok, `PENDING` var | `IN_PROGRESS` |

- Açık soru: kendisine `answer_to` ile bağlanan satır olmayan `PENDING` satırı.
- Cevapsız soru statü değiştirmez.

## Evidence

`DEMONSTRATED` yalnız öğrenenin kendi cevabı çalışan bir mental model gösterdiğinde yazılır.

Kanıt değildir:

- Claude'un açıklaması, ULA artifact'i veya Concept Home içeriği.
- Kullanıcı beyanı: "anladım", "biliyorum", "tamam", "evet", "ok", "understood", "got it", "i understand".
- İş, coverage, pass veya persistence tamamlanması.
- Simüle edilmiş veya Claude'un yazdığı cevap.

## Rules

- Satır silinmez ve değiştirilmez. Statü değişimi yeni satırdır.
- Claude öğrenen adına cevap yazmaz.
- Kullanıcı beyanı yalnız knowledge gap (`03` §12) için kullanılır. Bu dosyaya satır üretmez.
