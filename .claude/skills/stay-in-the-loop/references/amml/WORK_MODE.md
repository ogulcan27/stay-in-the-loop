# AMML — Work Mode

**Status:** IMPLEMENTED (CLS-24, CLS-25, CLS-27). Öğretim kuralları: `references/amml/TEACHING_ENGINE.md`.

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
4. `work start` OK döndüyse Work Mode bu turda aktiftir: `/stay-in-the-loop work ...` çağrısı kullanıcının yetkisidir. Aynı cevapta ön koşul keşfini yap ve ilk öğret/ilerle kararını ver (`references/amml/TEACHING_ENGINE.md` §4.1–§4.2).
5. Kullanıcıya iki–dört satır: oturum id, iş kapsamı, ilk adım, karar ve nedeni. Öğretim gerekiyorsa ders aynı cevapta başlar. Dersi başlatmak için başka mesaj bekleme; "anlat / devam" gibi bir başlatma kapısı sunma. Kullanıcıya hangi konuyu öğrenmek istediğini sorma.
6. Kapsam belirsizse sor. İş yetkisi kullanıcının talimatından ve projenin kendi kurallarından gelir; Work Mode yetki yaratmaz.

## 3. Runtime support and limits

Doğrulanmış davranış (Claude Code 2.1.335, izole runtime probe):

| Durum | Gerçek davranış |
|---|---|
| Çağrıdan önce | Skill hook'u yok. Hiçbir şey enjekte edilmez. |
| Çağrıdan sonra, her prompt | SKILL.md `UserPromptSubmit` hook'u çalışır. Bu Claude session'ının `ACTIVE` oturumu varsa kısa Work Mode hatırlatması enjekte eder. Yoksa sessizdir. |
| Context compaction | Hook sonraki prompt'ta yine çalışır. Claude Code skill metninin ilk kısmını yeniden ekler; bu dosya yeniden eklenmez → hatırlatma gelince bu dosyayı tekrar oku. |
| `--resume`, yeni session | Skill hook'u yoktur. Work Mode devam etmez. Kullanıcı `/stay-in-the-loop work resume <session_id>` ile açıkça devam eder; hatırlatma ondan sonraki prompt'ta döner. `/clear` ve interaktif `/resume` ayrıca doğrulanmadı: aynı kural geçerlidir. |
| Çağıran prompt (`work ...`) | Hook bu prompt'ta henüz çalışmaz; sonraki prompt'tan itibaren çalışır. Bu turda Work Mode'u `work start` / `work resume` OK sonucu aktif eder (§2). |
| Skill iki kez çağrıldı | Hook iki kez çalışır; hatırlatma tekrarlanır. Zararsız (hook read-only). |
| Hook hatası | Hook her zaman exit 0 verir; prompt'u asla bloklamaz. Hatırlatma yalnız gelmez. |

Kural: Aktivasyon turu hariç, bu prompt ile `STAY IN THE LOOP WORK MODE ACTIVE` hatırlatması gelmediyse Work Mode bu turda aktif değildir. Öğretme, soru sorma, writer ile yazma. Kullanıcıya devam için komutu söyle.

Aktivasyon turu: `/stay-in-the-loop work ...` veya `work resume` çağrısı ve writer'ın OK sonucu Work Mode'u o turda başlatır; hatırlatma gerekmez (§2). Hatırlatma sonraki prompt'lar, compaction sonrası ve oturum sürekliliği içindir.

Instruction-only kalan davranış: ön koşul keşfi, ne zaman öğretileceği, öğretimin kalitesi, cevabın yeterliliği (`references/amml/TEACHING_ENGINE.md` §8.5) ve sentez içeriği Claude'un yargısıdır. Writer yalnız kayıt kurallarını zorlar (§9): ders planının yapısı, kural T teslimatı ve öğrenen mesajı türlerinin geçişleri dahil; öğretim kalitesi ve mesajın anlamı hariç.

## 4. Work and learning coordination

- Alan bilgisine dayanan her iş eyleminden önce ön koşul keşfi ve öğret/ertele kararı (`references/amml/TEACHING_ENGINE.md` §4.1–§4.2).
- Araştırma, öğretim, matematiksel akıl yürütme, implementasyon, test ve doğrulama arasında ihtiyaca göre geç. Önce tüm teori yok; önce tüm iş, sonra açıklama da yok (`references/amml/TEACHING_ENGINE.md` §4–§5).
- Ertelenmiş, ilgisiz öğrenme yetkili işi bloklamaz. İstisna: kabul kriteri veya kullanıcının açık talimatı gösterilmiş öğrenme istiyor.
- Gerekli bir ön koşul, iş ilerlemesi raporlamak için atlanmaz. Öğrenme sırasını kullanıcı seçmez; açıklamayı tekrar tekrar istemesi gerekmez.
- Soru sorunca turn biter. Cevap gelmeden iş devam etmez; devam ediyormuş gibi söyleme. Arka planda yetkili bir süreç varsa adını ve durumunu söyle.
- Öğrenen bir öğretim checkpoint'inde (ders veya açık soru) "devam" derse yalnız o checkpoint'in kavramı ertelenir:
  - Mesaj `respond --kind DEFER` ile kaydedilir; soru `PENDING` kalır ve sonra cevaplanabilir. O kavram debt olur (`learn-event` + `debt`). Açık soru bu işte tekrar sorulmaz. Öğrenen sonra cevaplarsa cevap aynı orijinal soruya göre değerlendirilir; kavramı `UNDERSTOOD` yapan `DEMONSTRATED` cevap o debt'i kapatır (`templates/UNDERSTANDING_LOG_TEMPLATE.md` `subject_ref`, geç bağ).
  - Karışık mesajda açık atlama kazanır; "devam" kelimesinin geçmesi veya alıntılanması atlama değildir. "Bilmiyorum" atlama değildir: onarım dersi ve aynı açık soru (`references/amml/TEACHING_ENGINE.md` §7.1, §8.6).
  - Öğretim oturumun geri kalanında kapanmaz. Sonraki her bilgiye dayalı adımda ön koşul keşfi ve öğret/ertele kararı yeniden çalışır (`references/amml/TEACHING_ENGINE.md` §4.1–§4.2).
  - Yeni bir ön koşul önceki "devam"dan bağımsız değerlendirilir. Gerekiyorsa öğretilir; ertelenirse kendi gerekçesiyle kaydedilir.
- "Devam", "devam et", "continue" ve eşdeğerleri yalnız onaylı görev ve milestone içinde devamı yetkilendirir (§5):
  - Başka bir milestone başlatmaz, kapsamı genişletmez, projenin önceki kısıtlarını değiştirmez.
  - Yetkili iş bittiyse dur; sonucu ve sıradaki milestone'u raporla. Sıradaki milestone açık talimat olmadan implement edilmez.
- İş tamamlanması `UNDERSTOOD` üretmez. `UNDERSTOOD` iş tamamlanması üretmez.
- Eksik cevap (`references/amml/TEACHING_ENGINE.md` §8.5) ona dayanmayan yetkili işi bekletmez: önce işi sürdür, hedefli takip sorusunu güvenli durakta sor. Eksik öğeye dayanan adım, öğe öğrenilene veya açıkça ertelenene (`learn-event` + `debt`) kadar yapılmaz (`references/amml/TEACHING_ENGINE.md` §4.1–§4.2).
- Kontrol başarısızsa: raporla; o artifact üzerinde `TEACH_AFTER` yok.

## 5. Reply kinds and authority

| Cevap türü | Yetkilendirir | Yetkilendirmez |
|---|---|---|
| Öğrenme hazır ("hazırım", "anlat", "sonraki adım" bir dersten sonra) | Sonraki öğretim adımı | Dosya değişikliği, Git, Jira, deployment, karar |
| "Devam", "devam et", "continue" | Onaylı görev ve milestone içinde devam; öğretim checkpoint'indeyse yalnız o kavramın ertelenmesi (§4) | Başka milestone, kapsam genişletme, önceki kısıtları değiştirme |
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
| Kavram ilk kez önemli, veya sonraki milestone'a ertelendi | `event --type CONCEPT --concept <ad>` |
| Ders ve soru gönderilmeden hemen önce, turun son tool çağrısı olarak (rapor veya ilerleme özeti değil; `references/amml/TEACHING_ENGINE.md` §6.1) | `teach --concept <ad> --domain <domain> --depth <L0–L4> --text "<dersin özeti>" --evidence "<dersten aynen alıntı, ≥40 karakter>" [--question "<soru>"]` |
| Misconception ve onarım | `event --type MISCONCEPTION` |
| Kaynak / kod referansı | `event --type ARTIFACT --ref <path>` |
| Öğrenme fırsatı | `learn-event` |
| Ertelenen öğrenme | `debt` |
| Açık ders veya soru varken öğrenenin her mesajı, bir kez (`references/amml/TEACHING_ENGINE.md` §7.1) | `respond --kind ANSWER/DEFER/CLARIFY/UNRELATED/SELF_REPORT --quote "<alıntı>"` |
| `ANSWER` olarak sınıflanmış cevap + değerlendirme | `assess` |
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
| `work resume` | `--session` | `RESUMED`; açık soru, cevabı kaydedilmemiş ders (`open_lesson`), açık debt, son event'ler |
| `work stop` | `--session --reason` | `DEACTIVATED` |
| `work status` | — | Okur: `ACTIVE`, `INTERRUPTED_OR_OTHER_SESSION`, `CLOSED` |
| `event` | `--session --type --text [--concept --domain --ref]` | Session event. `TEACHING`, `QUESTION`, `REPLY`, `LESSON_PLANNED` yazamaz |
| `learn-event` | `--session --concept --domain --text` | `LEARNING_EVENT` |
| `debt` | `--session --event --priority --explanation --why --reason [--work-unit]` | Queue §B `OPEN` + `DEFERRED` |
| `teach` | `--session --concept --domain --depth --text --evidence [--question --subject KD-…/CH-…/LE-…/-/auto --follow-up UA-…]`, veya `--probe --concept --question` (`--evidence` yok) | `LESSON_PLANNED` (öğretim kaydı değil); önceki teslim edilmemiş planı geçersiz kılar. Kayıtlı soru metni aynı concept için reddedilir; `NEEDS_REVIEW` kavramda yeni soru `--follow-up` ister |
| `respond` | `--session --kind ANSWER/DEFER/CLARIFY/UNRELATED/SELF_REPORT --quote` | Önce açık planın teslimatı (kural T): `TEACHING` + `QUESTION` + `UNDERSTANDING_LOG` `PENDING`, bir kez. Sonra `REPLY`. Çıktı: `attempt`, `pending_questions`, `unclassified` |
| `assess` | `--session --answer-to UA-… --outcome --kind --quote --summary [--note --request-id]` | Yalnız `ANSWER` mesajı; yalnız self-report alıntısı reddedilir; `NOT_DEMONSTRATED` `--note` ister. `UNDERSTANDING_LOG` değerlendirme; aynı transaction'da bağlı `OPEN` debt → `RESOLVED`; `LEARNER_RESPONSE` + `ASSESSMENT` |
| `update` | `--session --action suggest/defer/approve [--quote --closeout --text]` | Update event |
| `note` | `--session --file <candidate>` | `ADAPTIVE_LEARNING.md` + `NOTE_UPDATED`; no-op ise yalnız `NOTE_UNCHANGED` |
| `verify` | — | Okur: P-29/P-30/P-31/P-12 ve session log yapısı |
| `recover` | `[--break-lock]` | Kesilen transaction'ı tamamlar |

Sonuç JSON'dur. `"result": "BLOCKED"` → hiçbir şey yazılmadı; nedeni kullanıcıya söyle. Writer'ı atlayıp state dosyasını elle düzenleme.

Writer garantileri:

- Kontroller yazmadan önce aday state üzerinde çalışır (`07` P-29, P-30, P-31, P-12). FAIL → write yok.
- Kanıt sahipliği: alıntı transcript'te öğrenen mesajı olmalı (`references/amml/TEACHING_ENGINE.md` §8.2).
- Değerlendirme kaydı: yalnız self-report alıntısı reddedilir; soru açık kalır. `NOT_DEMONSTRATED` için eksik veya yanlış zorunlu öğeyi adlandıran `--note` gerekir; not cevabı açık etmez. Aynı concept için aynı soru metni ikinci kez yazılmaz (`references/amml/TEACHING_ENGINE.md` §8.4–§8.5). Writer cevabın anlamını değerlendirmez.
- Takip bağı: `teach --follow-up UA-…` aynı concept'in `NOT_DEMONSTRATED` değerlendirilmiş, gap'i açık (kendi takip zincirindeki bir `DEMONSTRATED` ile kapanmamış) soru satırını adlandırır; `LESSON_PLANNED`, `TEACHING` ve `QUESTION` kayıtlarına `follow_up_of` yazılır. Debt açmaz; açık debt varsa soru ona bağlanır. Kavram, açık gap kaldıkça `NEEDS_REVIEW` kalır (`references/amml/TEACHING_ENGINE.md` §8.5).
- `SELF_REPORT` mesajı teslimatı bir kez kaydeder; soru `PENDING` kalır, değerlendirme yazılmaz. Onarım dersi `--question` olmadan planlanır ve yeni soru yazmaz (`references/amml/TEACHING_ENGINE.md` §8.6).
- Ders, soru ve cevap (CLS-27, kural T): `teach` yalnız plan yazar (`--concept`, `--domain` §2 kodu, `--depth` L0–L4 zorunlu; `UNDERSTOOD` kavrama soru yalnız `--probe`). `TEACHING` ve `QUESTION` yalnız `respond` yazar, planlanan ders kural T'yi sağlayınca (`references/amml/TEACHING_ENGINE.md` §6.1): plandan sonraki ilk cevap turu bitirdi, tool yok, soru aynen ve önünde ders; dersin `--evidence` parçası aynı cevapta sorudan önce aynen geçiyor (boşluk normalize; en az 40 karakter) ve TEACHING'e `evidence` olarak yazılır; sonraki ilk kayıt öğrenen mesajı, cevap tamamlandıktan sonra gönderilmiş; mesaj id'si projede kayıtlı değil. Kanıt temeli budur: öğrenenin metni okuduğunun veya gördüğünün kanıtı değildir, anlama kanıtı hiç değildir. Öğrenen mesajı transcript yapısından tanınır (`promptSource`); kesinti, bildirim ve sistem satırı öğrenen mesajı değildir. Her öğrenen mesajı bir kez sınıflanır; yalnız `ANSWER` `assess` edilir; `assess` dersin `delivered_at` zamanına göre ölçer. Mesajın türünü writer anlamaz; tür Claude'un yargısıdır (`references/amml/TEACHING_ENGINE.md` §7.1). Eski TEACHING kayıtları ve teslimat alanı olmayan eski sorular değişmez; eski `PENDING` soru kendi kayıt zamanına göre cevaplanabilir.
- `subject_ref` bağı: `KD-` aynı concept; `CH-` Concept Home `Canonical Name` = concept; `LE-` aynı concept'in event'i. Concept'in `OPEN` debt'i varsa soru o debt'e bağlanır.
- Concept kimliği: yalnız biçimce farklı iki ad (büyük/küçük harf, boşluk, tire) `AMBIGUOUS` → write yok. Sessiz birleştirme yok. Rename yapılmaz (`references/06_KNOWLEDGE_PERSISTENCE.md` §14).
- Anlama projeler arası taşınmaz. Writer yalnız active project root'a yazar.
- Mevcut satırlar byte olarak korunur. Önceki `LE-` `RESOLVED` satırları değişmez.
- Idempotent: aynı `assess` tekrarı no-op; aynı not body'si no-op; aynı concept için ikinci `OPEN` debt yok; ders mesajı başına bir `TEACHING` / `QUESTION` (proje genelinde mesaj id'si; fork kopyası tekrar kaydedilmez, `verify` tekrarı bulur); öğrenen mesajı başına bir `REPLY`.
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
| Yeni session / resume | Kendiliğinden devam yok. Kullanıcı `/stay-in-the-loop work resume <session_id>` derse: `work resume`, dosyaları ve son check çıktısını tekrar oku, sonra devam. `open_lesson` varsa (ders gönderildi, cevap kaydedilmedi): dersi kısaca yeniden ver, `teach` ile (`references/amml/TEACHING_ENGINE.md` §6.1). Açık soru (`pending_questions`) yeni oturumda cevaplanabilir: soruyu hatırlat. |
| Kesilmiş write | Writer `BLOCKED` (lock + bekleyen transaction). Kullanıcı onayıyla `recover --break-lock`. Lock yoksa sonraki komut journal'ı kendisi tamamlar; çıktıda `recovered` görünür. |
| Kayıtlar çelişiyor | `UNDERSTANDING_LOG` ve queue §B kazanır. Session log ve not türetilmiştir. |

## 12. Must not

- Kullanıcı açmadan Work Mode davranışı.
- Hatırlatma gelmeyen turda öğretim veya writer yazımı.
- Önceki session'ın aktivasyonunu yeni session'a taşıma.
- Öğrenen cevabını iş veya geçiş yetkisi sayma.
- Öğrenme sırasını veya sıradaki konuyu kullanıcıya seçtirme (`references/amml/TEACHING_ENGINE.md` §4.1).
- Ders ve sorudan sonra aynı turda tool çağırma; dersi bir tool çağrısından önce yazma (`references/amml/TEACHING_ENGINE.md` §6.1).
- `ANSWER` olmayan bir mesajı veya kesinti satırını cevap olarak değerlendirme (`references/amml/TEACHING_ENGINE.md` §7.1).
- Writer dışında `UNDERSTANDING_LOG`, queue §B veya session log yazma.
- Global settings, kurulu skill'ler veya başka proje üzerinde değişiklik.
