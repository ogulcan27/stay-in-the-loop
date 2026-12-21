# AMML — Work Mode

**Status:** IMPLEMENTED (CLS-24, CLS-25). Öğretim kuralları: `references/amml/TEACHING_ENGINE.md`.

## 1. States

| Durum | Nasıl | Öğrenme |
|---|---|---|
| Learning OFF | Normal proje işi | Yok. Passive tracking yok. |
| Learning pass | `/stay-in-the-loop` (diğer argümanlar) | İşten sonra: Coverage → Human Sync → ULA → … (`references/01_OPERATIONAL_CORE.md`) |
| Work Mode | `/stay-in-the-loop work [<iş>]` | İş sırasında interaktif öğretim ve kanıt kaydı |

Work Mode yalnız kullanıcının açık çağrısıyla başlar. Model kendisi başlatamaz (`disable-model-invocation: true`).

## 2. Activation

1. Active project root'u çöz (`references/01_OPERATIONAL_CORE.md` §0). Göster.
2. Proje initialize değilse (SKILL.md §9: `state/` ve dört başlangıç dosyası) initialization'ı öner. Onay yoksa Work Mode başlamaz. Writer da aynı kontrolü yapar.
3. `work start` çalıştır (§9). `--claude-session` = SKILL.md'deki session id.
4. Kullanıcıya iki–dört satır: oturum id, iş kapsamı, ilk adım, öğretim planı (hangi kavram önce, hangisi sonra).
5. Kapsam belirsizse sor. İş yetkisi kullanıcının talimatından ve projenin kendi kurallarından gelir; Work Mode yetki yaratmaz.

## 3. Runtime support and limits

Doğrulanmış davranış (Claude Code 2.1.335, izole runtime probe):

| Durum | Gerçek davranış |
|---|---|
| Çağrıdan önce | Skill hook'u yok. Hiçbir şey enjekte edilmez. |
| Çağrıdan sonra, her prompt | SKILL.md `UserPromptSubmit` hook'u çalışır. Bu Claude session'ının `ACTIVE` oturumu varsa kısa Work Mode hatırlatması enjekte eder. Yoksa sessizdir. |
| Context compaction | Hook sonraki prompt'ta yine çalışır. Claude Code skill metninin ilk kısmını yeniden ekler; bu dosya yeniden eklenmez → hatırlatma gelince bu dosyayı tekrar oku. |
| `--resume`, yeni session | Skill hook'u yoktur. Work Mode devam etmez. Kullanıcı `/stay-in-the-loop work resume <session_id>` ile açıkça devam eder; hatırlatma ondan sonraki prompt'ta döner. `/clear` ve interaktif `/resume` ayrıca doğrulanmadı: aynı kural geçerlidir. |
| Çağıran prompt (`work ...`) | Hook bu prompt'ta henüz çalışmaz; sonraki prompt'tan itibaren çalışır. |
| Skill iki kez çağrıldı | Hook iki kez çalışır; hatırlatma tekrarlanır. Zararsız (hook read-only). |
| Hook hatası | Hook her zaman exit 0 verir; prompt'u asla bloklamaz. Hatırlatma yalnız gelmez. |

Kural: Bu prompt ile `STAY IN THE LOOP WORK MODE ACTIVE` hatırlatması gelmediyse Work Mode bu turda aktif değildir. Öğretme, soru sorma, writer ile yazma. Kullanıcıya devam için komutu söyle.

Instruction-only kalan davranış: ne zaman öğretileceği, cevabın yeterliliği (`references/amml/TEACHING_ENGINE.md` §8.5) ve sentez içeriği Claude'un yargısıdır. Writer yalnız kayıt kurallarını zorlar (§9).

## 4. Work and learning coordination

- Önce yetkili işi yap. Öğrenme, kabul kriteri veya kullanıcı açıkça istemedikçe işi bloklamaz.
- Öğretim işten önce, iş sırasında veya sonra olabilir (`references/amml/TEACHING_ENGINE.md` §4–§5).
- Soru sorunca turn biter. Cevap gelmeden iş devam etmez; devam ediyormuş gibi söyleme. Arka planda yetkili bir süreç varsa adını ve durumunu söyle.
- Kullanıcı "devam" derse ve öğretimi istemiyorsa: yetkili işe devam et, kavramı debt yap, soruyu bu işte tekrarlama.
- İş tamamlanması `UNDERSTOOD` üretmez. `UNDERSTOOD` iş tamamlanması üretmez.
- Eksik cevap (`references/amml/TEACHING_ENGINE.md` §8.5) yetkili işi bekletmez: önce işi sürdür, hedefli takip sorusunu güvenli durakta sor.
- Kontrol başarısızsa: raporla; o artifact üzerinde `TEACH_AFTER` yok.

## 5. Reply kinds and authority

| Cevap türü | Yetkilendirir | Yetkilendirmez |
|---|---|---|
| Öğrenme hazır ("devam" bir dersten sonra) | Sonraki öğretim adımı | Dosya değişikliği, Git, Jira, deployment, karar |
| İş talimatı | Kapsam içindeki adlandırılmış iş | Kapsam dışı iş, bağlayıcı karar |
| Karar onayı (`TEACH_BEFORE_DECISION` sonrası) | O kararın kendi kaydı | Başka iş; anlama kanıtı değil |

- Açık cevabı doğal yorumla. Onay döngüsü yok.
- Belirsiz cevap + sonraki eylem onay istiyor → bir netleştirme sorusu.
- Belirsiz cevap + onay gerekmiyor → ne devam ettiğini bir satırda söyle, devam et.
- Work Mode durum değiştiren eylem yetkisi vermez. Git, Jira geçişi, deployment ve bağlayıcı mimari karar yalnız projenin kuralı veya kullanıcının açık talimatıyla.
- Projenin kendi kuralları (`CLAUDE.md`, issue tracker akışı, onay kuralları) geçerli kalır. Skill onları okur; yeni kural yapmaz.

## 6. Session log content

Önemli şeyi oturum sırasında hemen kaydet. Kapanışa bırakma.

| Ne zaman | Komut |
|---|---|
| Anlamlı iş adımı veya karar | `event --type TASK` / `DECISION` |
| Kavram ilk kez önemli | `event --type CONCEPT` |
| Öğretim yapıldı | `event --type TEACHING --domain <domain> --text "<özet veya ref>"` |
| Misconception ve onarım | `event --type MISCONCEPTION` |
| Kaynak / kod referansı | `event --type ARTIFACT --ref <path>` |
| Öğrenme fırsatı | `learn-event` |
| Ertelenen öğrenme | `debt` |
| Soru | `ask` |
| Öğrenen cevabı + değerlendirme | `assess` |
| Milestone | `event --type CHECKPOINT` |

Kaydetme: her konuşma turu, terminal çıktısı, credential, secret, büyük kod bloğu. Writer secret görünümlü metni ve 2000 karakterden uzun metni reddeder.

## 7. Learning debt in Work Mode

Work Mode ayrı debt türü açmaz (X-6). Learning event üretir:

- `learn-event` → `LE-<session_id>-NN` (`WS-YYYYMMDD-NN` pass id yerine geçer).
- `debt --event LE-...` → queue §B `KD-<session_id>-NN`, `OPEN`.
- Aynı concept için `OPEN` debt varsa yeni debt yazılmaz; mevcut debt döner.
- `07` E-07 / L-03: `originating_event_id` bir pass event'ine veya bir work session `LEARNING_EVENT`'ine çözülür.

## 8. Adaptive Learning update triggers

- Anlamlı bir öğrenme milestone'unda bir kez öner: `update --action suggest`. Her küçük kavramda sorma.
- Kullanıcı ertelerse: `update --action defer`. Aynı milestone'da tekrar önerme.
- Kullanıcı onaylar veya kendisi ister ("Adaptive Learning'i güncelle", "Öğrenme notlarını güncelle", "Adaptive Learning'i güncelle, bugünlük kapatıyoruz"): `update --action approve --quote "<kullanıcının sözü aynen>"` (kapanış ise `--closeout`). Sonra `references/amml/ADAPTIVE_LEARNING_UPDATE.md`.
- Beklenmedik kapanış onay değildir. Onay transcript'te gerçek bir kullanıcı mesajı olmalıdır.
- Ret, erteleme, ilgisiz cevap veya belirsiz mesaj onay değildir (`references/amml/ADAPTIVE_LEARNING_UPDATE.md` §2). Writer `BLOCKED` derse bir kez açık onay iste. Onaydan sonra kullanıcı reddeder veya ertelerse `update --action defer` kaydet; writer yazmadan önce de kontrol eder.

## 9. Writer

Tek production yazıcı: `<skill dir>/scripts/sitl_learning.py`. Python standard library. Çağrı:

```text
uv run --no-project python "<skill dir>/scripts/sitl_learning.py" <command> --project "<root>" --claude-session <id> [options]
```

| Komut | Seçenekler | Yazar |
|---|---|---|
| `work start` | `--text` | Yeni `sessions/WS-.../WORK_SESSION_LOG.md`, `ACTIVATED` |
| `work resume` | `--session` | `RESUMED`; açık soru, açık debt, son event'ler |
| `work stop` | `--session --reason` | `DEACTIVATED` |
| `work status` | — | Okur: `ACTIVE`, `INTERRUPTED_OR_OTHER_SESSION`, `CLOSED` |
| `event` | `--session --type --text [--concept --domain --ref]` | Session event |
| `learn-event` | `--session --concept --domain --text` | `LEARNING_EVENT` |
| `debt` | `--session --event --priority --explanation --why --reason [--work-unit]` | Queue §B `OPEN` + `DEFERRED` |
| `ask` | `--session --concept --subject KD-…/CH-…/LE-…/-/auto --question [--domain --probe]` | `UNDERSTANDING_LOG` `PENDING` + `QUESTION` |
| `assess` | `--session --answer-to UA-… --outcome --kind --quote --summary [--note --request-id]` | `UNDERSTANDING_LOG` değerlendirme; aynı transaction'da bağlı `OPEN` debt → `RESOLVED`; `LEARNER_RESPONSE` + `ASSESSMENT` |
| `update` | `--session --action suggest/defer/approve [--quote --closeout --text]` | Update event |
| `note` | `--session --file <candidate>` | `ADAPTIVE_LEARNING.md` + `NOTE_UPDATED`; no-op ise yalnız `NOTE_UNCHANGED` |
| `verify` | — | Okur: P-29/P-30/P-31/P-12 ve session log yapısı |
| `recover` | `[--break-lock]` | Kesilen transaction'ı tamamlar |

Sonuç JSON'dur. `"result": "BLOCKED"` → hiçbir şey yazılmadı; nedeni kullanıcıya söyle. Writer'ı atlayıp state dosyasını elle düzenleme.

Writer garantileri:

- Kontroller yazmadan önce aday state üzerinde çalışır (`07` P-29, P-30, P-31, P-12). FAIL → write yok.
- Kanıt sahipliği: alıntı transcript'te öğrenen mesajı olmalı (`references/amml/TEACHING_ENGINE.md` §8.2).
- Değerlendirme kaydı: yalnız self-report alıntısı reddedilir; soru açık kalır. `NOT_DEMONSTRATED` için eksik veya yanlış zorunlu öğeyi adlandıran `--note` gerekir; not cevabı açık etmez. Aynı concept için aynı soru metni ikinci kez yazılmaz (`references/amml/TEACHING_ENGINE.md` §8.4–§8.5). Writer cevabın anlamını değerlendirmez.
- `subject_ref` bağı: `KD-` aynı concept; `CH-` Concept Home `Canonical Name` = concept; `LE-` aynı concept'in event'i. Concept'in `OPEN` debt'i varsa soru o debt'e bağlanır.
- Concept kimliği: yalnız biçimce farklı iki ad (büyük/küçük harf, boşluk, tire) `AMBIGUOUS` → write yok. Sessiz birleştirme yok. Rename yapılmaz (`references/06_KNOWLEDGE_PERSISTENCE.md` §14).
- Anlama projeler arası taşınmaz. Writer yalnız active project root'a yazar.
- Mevcut satırlar byte olarak korunur. Önceki `LE-` `RESOLVED` satırları değişmez.
- Idempotent: aynı `assess` tekrarı no-op; aynı not body'si no-op; aynı concept için ikinci `OPEN` debt yok.
- Crash safety: lock (`state/.sitl-write-lock/`) → journal (`state/.sitl-journal.json`) → dosya başına atomic replace → journal silinir. Journal yalnız kontrolden geçmiş tek bir bekleyen yazımı tutar; ikinci bir authority değildir.
- Ani sonlanma lock'u ve journal'ı bırakır. Sonraki komut `BLOCKED` döner ve bekleyen transaction'ı söyler. Lock otomatik silinmez (`references/06_KNOWLEDGE_PERSISTENCE.md` §22.1 ile aynı): kullanıcıya sor; başka writer çalışmıyorsa `recover --break-lock` journal'ı ileri tamamlar ve `verify` çalıştırır.
- Dosya journal'dan başka biçimde değiştiyse recovery `BLOCKED`: journal kalır, state geçerli sayılmaz, kullanıcı review eder.

## 10. Deactivation and closeout

1. İş durumunu raporla, sonra öğrenmeyi. İki ayrı bölüm:
   - **PROJECT PROGRESS**: artifact, yapılan iş, check ve çıktı, açık problem, gereken onay, gerçek iş durumu.
   - **LEARNING PROGRESS**: karşılaşılan ve öğretilen kavram, öğrenen kanıtı (`UA-` ref), açık misconception, açık debt, sonraki öğrenme.
2. Kullanıcı istediyse Adaptive Learning update (§8).
3. `work stop --reason "<neden>"`.

Kullanıcı "Work Mode'u kapat" derse: rapor + `work stop`. Kapatılmayan oturum `INTERRUPTED_OR_OTHER_SESSION` görünür; tamamlanmış sayılmaz.

## 11. Recovery

| Tetik | Davranış |
|---|---|
| Compaction (hatırlatma geldi) | Bu dosyayı ve `references/amml/TEACHING_ENGINE.md`'yi tekrar oku. Açık soruyu hatırlatmadan al. Özetten cevap, check sonucu veya iş durumu çıkarma. |
| Yeni session / resume | Kendiliğinden devam yok. Kullanıcı `/stay-in-the-loop work resume <session_id>` derse: `work resume`, dosyaları ve son check çıktısını tekrar oku, sonra devam. |
| Kesilmiş write | Writer `BLOCKED` (lock + bekleyen transaction). Kullanıcı onayıyla `recover --break-lock`. Lock yoksa sonraki komut journal'ı kendisi tamamlar; çıktıda `recovered` görünür. |
| Kayıtlar çelişiyor | `UNDERSTANDING_LOG` ve queue §B kazanır. Session log ve not türetilmiştir. |

## 12. Must not

- Kullanıcı açmadan Work Mode davranışı.
- Hatırlatma gelmeyen turda öğretim veya writer yazımı.
- Önceki session'ın aktivasyonunu yeni session'a taşıma.
- Öğrenen cevabını iş veya geçiş yetkisi sayma.
- Writer dışında `UNDERSTANDING_LOG`, queue §B veya session log yazma.
- Global settings, kurulu skill'ler veya başka proje üzerinde değişiklik.
