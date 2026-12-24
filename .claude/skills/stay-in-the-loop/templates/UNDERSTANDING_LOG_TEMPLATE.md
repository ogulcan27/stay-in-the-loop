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
| `subject_ref` | `KD-...` · `LE-...` · `CH-...` · `-`. `KD-`: queue §B'de var olan debt; debt `concept` = satır `concept`. `OPEN` debt'i kapatan `DEMONSTRATED` satırı o debt'in `KD-` ref'ini taşır; taşımazsa write yok (`07` P-30). Değerlendirme satırı sorusunun `subject_ref`'ini taşır. İstisna (geç bağ): soru debt'e bağlı değilken kavram sonradan ertelendiyse (`OPEN` debt), kavramı `UNDERSTOOD` yapan `DEMONSTRATED` satırı o debt'in `KD-` ref'ini taşır ve onu kapatır (`07` P-29). |
| `answer_to` | Soru satırı: `-`. Değerlendirme satırı: aynı `concept` için `PENDING` satırının `attempt_id`'si. |
| `learner_evidence` | Öğrenenin kendi cevabının kısa özeti. Soru satırı: `-`. Değerlendirme satırında boş olamaz. |
| `outcome` | `PENDING` · `DEMONSTRATED` · `NOT_DEMONSTRATED` |
| `note` | `NOT_DEMONSTRATED` satırında zorunlu: eksik veya yanlış zorunlu öğenin adı; doğru cevap, beklenen değer veya çözüm yazılmaz (`references/amml/TEACHING_ENGINE.md` §8.5). Cevaba götüren ipucu da yazılmaz. `DEMONSTRATED` satırında: düzeltilen yanlış fikir veya ek kesinlik, kısa (`references/amml/TEACHING_ENGINE.md` §8.4). Work Mode dışında yazılan soru satırında zorunlu: yalnız takip bağı, `follow_up_of: UA-…` (takip ettiği, cevabı `NOT_DEMONSTRATED` olan soru) veya `follow_up_of: -` (bağsız soru). Yoksa `-`. |

## Understanding status (derived)

Concept başına, satır sırasıyla:

| Durum | Statü |
|---|---|
| Satır yok | `NOT_STARTED` |
| Son değerlendirme satırı `DEMONSTRATED` | `UNDERSTOOD` |
| Son değerlendirme satırı `NOT_DEMONSTRATED` | `NEEDS_REVIEW` |
| Değerlendirme satırı yok, `PENDING` var | `IN_PROGRESS` |

- Açık gap varsa statü, son satırdan bağımsız olarak `NEEDS_REVIEW`. `NOT_DEMONSTRATED` cevaplı soru, kendi takip zincirinde (`follow_up_of`: Work Mode sorusunda `WORK_SESSION_LOG` `QUESTION` kaydı, diğer soruda satırın `note` alanı; doğrudan veya takip sorusunun takibi üzerinden) `DEMONSTRATED` cevap yoksa açık gap'tir. Başka gap'in takibi, bağımsız soru veya probe (`follow_up_of: -`) onu kapatmaz. Yalnız bu alanı hiç taşımayan eski kayıtta, gap'in değerlendirmesinden sonra sorulan sorunun `DEMONSTRATED` cevabı onu kapatır (`references/amml/TEACHING_ENGINE.md` §8.5). Eski kayıt, log'daki ilk işaretli sorudan (`QUESTION` kaydında veya `note` alanında `follow_up_of`: `UA-…` ya da `-`) önceki sorudur; ilk işaretli sorudan sonraki, bağı yazılmamış soru `follow_up_of: -` sayılır.
- Açık soru: kendisine `answer_to` ile bağlanan satır olmayan `PENDING` satırı.
- Cevapsız soru statü değiştirmez.

## Evidence

`DEMONSTRATED` yalnız öğrenenin kendi cevabı çalışan bir mental model gösterdiğinde yazılır.

Kanıt değildir:

- Claude'un açıklaması, ULA artifact'i veya Concept Home içeriği.
- Kullanıcı beyanı: "anladım", "biliyorum", "mantıklı", "tamam", "evet", "makes sense", "that makes sense", "ok", "understood", "got it", "i understand".
- İş, coverage, pass veya persistence tamamlanması.
- Simüle edilmiş veya Claude'un yazdığı cevap.

## Rules

- Satır silinmez ve değiştirilmez. Statü değişimi yeni satırdır.
- Claude öğrenen adına cevap yazmaz.
- Kullanıcı beyanı yalnız knowledge gap (`03` §12) için kullanılır. Bu dosyaya satır üretmez.
