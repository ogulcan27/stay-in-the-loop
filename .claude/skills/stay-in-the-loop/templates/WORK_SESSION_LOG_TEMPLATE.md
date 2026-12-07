# Work Session Log

> Template: `.claude/skills/stay-in-the-loop/templates/WORK_SESSION_LOG_TEMPLATE.md`
> Target: `docs/learning/sessions/<session_id>/WORK_SESSION_LOG.md`
> Role: **EVIDENCE + RECOVERY RECORD.** Append-only. Anlama statüsü vermez. Yalnız `scripts/sitl_learning.py` yazar (`references/amml/WORK_MODE.md` §9).

session_id: <WS-YYYYMMDD-NN>
project_id: <PRJ-xxxxxxxx | UNCONFIGURED>
created_at: <YYYY-MM-DDTHH:MM:SSZ>
claude_session: <Claude Code session id>
transcript: <FOUND | NOT_FOUND>

## Events

## Event types

Event `### E-NNNN · <UTC time> · <TYPE>` başlığı ve `key: value` satırlarıdır. Öğrenen metni `quote:` altında aynen (`> `) durur.

| Type | Anlam | Yazan komut |
|---|---|---|
| `ACTIVATED` | Work Mode açıldı. `claude_session` bağlanır. | `work start` |
| `RESUMED` | Kullanıcı yeni Claude session'da açıkça devam etti. Yeni `claude_session` bağlanır. | `work resume` |
| `DEACTIVATED` | Work Mode kapandı. `reason` zorunlu. | `work stop` |
| `TASK` | Yetkili proje işi veya adım. | `event` |
| `DECISION` | Proje kararı ve kaynağı. Onay yalnız kendi governance kaydında yaşar. | `event` |
| `CONCEPT` | İşte karşılaşılan kavram. | `event` |
| `TEACHING` | Anlatım, örnek veya referansı. Domain ve derinlik. | `event` |
| `MISCONCEPTION` | Tespit edilen yanlış fikir ve onarım. | `event` |
| `CHECKPOINT` | Learning-update checkpoint veya güvenli durak. | `event` |
| `ARTIFACT` | Kaynak, kod veya artifact referansı. Büyük kod bloğu yok. | `event` |
| `UPDATE_SUGGESTED` | Adaptive Learning güncellemesi önerildi. | `event` |
| `UPDATE_DEFERRED` | Kullanıcı güncellemeyi erteledi. | `event` |
| `LEARNING_EVENT` | Work Mode learning event: `event_id` = `LE-<session_id>-NN`. | `learn-event` |
| `DEFERRED` | Ertelenen öğrenme. Debt referansı. | `debt` |
| `QUESTION` | Değerlendirme sorusu. `attempt` = `PENDING` `UA-` satırı. | `ask` |
| `LEARNER_RESPONSE` | Öğrenenin gerçek cevabı, aynen. Transcript'te doğrulanmış. | `assess` |
| `ASSESSMENT` | Değerlendirme sonucu ve authoritative `UA-` referansı. | `assess` |
| `UPDATE_APPROVED` | Kullanıcının güncelleme onayı, aynen. Transcript'te doğrulanmış; `approval_kind` (`references/amml/ADAPTIVE_LEARNING_UPDATE.md` §2). | `update approve` |
| `NOTE_UPDATED` | `ADAPTIVE_LEARNING.md` revizyonu yazıldı; `change` türüyle. | `note` |
| `NOTE_UNCHANGED` | Onaylı güncelleme no-op ile tamamlandı: revizyon yok, onay kullanıldı. | `note` |

## Evidence kinds

| Kind | Öğrenenin gösterdiği |
|---|---|
| `EXPLANATION` | Kendi sözleriyle açıklama |
| `REASONING` | Doğru akıl yürütme |
| `PREDICTION` | Sistem davranışı tahmini |
| `FAILURE_MODE` | Bir hata biçimini bulma |
| `DERIVATION` | Matematiksel türetme |
| `APPLICATION` | Uygun çözüm veya uygulama |

Yeni örnek zorunlu değildir. Self-report, Claude'un açıklaması, kopyalanmış cevap veya tamamlanmış proje işi tek başına kanıt değildir (`templates/UNDERSTANDING_LOG_TEMPLATE.md` Evidence).

## Rules

- Event silinmez ve değiştirilmez. Düzeltme yeni event'tir.
- Session log `UNDERSTOOD` vermez. Statü yalnız `state/UNDERSTANDING_LOG.md`'den türetilir.
- Gözlenen event, öğrenen ifadesi (`LEARNER_RESPONSE`), doğrulanmış değerlendirme (`ASSESSMENT` + `UA-`), authoritative geçiş (`UNDERSTANDING_LOG` / queue §B) ve türetilmiş not (`ADAPTIVE_LEARNING.md`) ayrı kayıtlardır.
- Her konuşma turu, terminal çıktısı, credential, secret veya büyük kod bloğu kopyalanmaz.
- Son lifecycle event'i `DEACTIVATED` değilse oturum bitmiş sayılmaz.
