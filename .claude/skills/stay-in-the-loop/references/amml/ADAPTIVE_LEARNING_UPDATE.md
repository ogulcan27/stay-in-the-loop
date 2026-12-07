# AMML — Adaptive Learning Update

**Status:** IMPLEMENTED (CLS-25). Tetik: `references/amml/WORK_MODE.md` §8. Şablon: `templates/ADAPTIVE_LEARNING_TEMPLATE.md`.

## 1. Purpose

Bir work session'ı kalıcı, kişisel bir öğrenme dokümanına dönüştürür: `docs/learning/sessions/<session_id>/ADAPTIVE_LEARNING.md`.

- Oturum başına tek doküman. Raw session log'dan ayrıdır.
- Doküman öğrenme materyalidir, öğrenme kanıtı değildir.
- Doküman üretimi debt kapatmaz ve `UNDERSTOOD` üretmez.

## 2. Activation

Yalnız `UPDATE_APPROVED` event'inden sonra (`update --action approve`). Onay, transcript'te kullanıcının gerçek mesajından aynen alıntıdır. Beklenmedik kapanış onay değildir. Her yeni revizyon yeni bir onay ister.

Mesajın kullanıcıya ait olması yeterli değildir. Writer alıntıyı içeren **mesajın tamamını** sınıflandırır. Büyük/küçük harf ve noktalama yok sayılır; `Filler` kelimeleri çıkarılır.

| Sınıf | Kelimeler | Sonuç |
|---|---|---|
| `Refusal` | "güncelleme", "istemiyorum", "hayır", "değil", "sonra", "ertele", "gerek", "vazgeç", "no", "not", "don't", "dont", "later", "skip" | Mesajda biri varsa onay değildir |
| `Explicit` | "adaptive learning'i güncelle", "öğrenme notlarını güncelle", "update adaptive learning", "update the learning notes" | Mesaj tam olarak budur: onay |
| `Closeout` | "bugünlük kapatıyoruz", "closing for today" | Yalnız `Explicit` ardından: kapanış onayı |
| `Confirm` | "evet", "evet güncelle", "onaylıyorum", "yes", "yes update" | Yalnız açık bir öneriye (`UPDATE_SUGGESTED`, sonrasında defer, onay veya not yok) cevap olarak gönderildiyse onay |
| `Filler` | "lütfen", "please", "hadi", "şimdi", "now" | Sınıflandırmada yok sayılır |

- Diğer her mesaj belirsizdir: onay değildir. Claude bir kez açıkça sorar ve kullanıcının `Explicit` veya `Confirm` cevabını bekler. Writer serbest dili anlamaz; bu tablo bilerek dardır.
- Onay oturuma ve güncelleme bağlamına bağlıdır: mesaj son not revizyonundan ve son onaydan sonra gönderilmiş olmalıdır. Kullanılmış bir onay sonraki revizyonu yetkilendirmez.
- Onaydan sonra gelen `UPDATE_DEFERRED` onayı geçersiz kılar. Not yazımı yeni onay ister.
- Yazmadan önce writer onaydan sonraki kullanıcı mesajlarını aynı tabloyla yeniden kontrol eder. `Refusal` sınıfında bir mesaj varsa (`UPDATE_DEFERRED` henüz kaydedilmemiş olsa bile) veya transcript okunamıyorsa yazım `BLOCKED` olur: Claude bir kez açık onay ister. Bu muhafazakâr bir kelime kontrolüdür; ilgisiz bir mesajdaki ret kelimesi de yeni onay ister.
- Tamamlanan güncelleme isteği onayı kullanır: revizyon (`NOTE_UPDATED`) veya no-op (`NOTE_UNCHANGED`). Doğrulamada reddedilen candidate onayı kullanmaz; düzeltilip aynı onayla tekrar denenir.

## 3. Sources

Sırayla oku, yalnız gerekeni:

1. `sessions/<session_id>/WORK_SESSION_LOG.md` (event'ler, öğrenen cevapları aynen).
2. `state/UNDERSTANDING_LOG.md` ve queue §B (yalnız bu oturumun concept'leri).
3. Mevcut ULA artifact'i ve Concept Home (varsa; tekrar yazma, link ver).
4. Gerçek proje kararları, kod ve kaynaklar (dosyayı oku; hafızadan yazma).
5. Konuşmada hâlâ görünen içerik.

Eksik konuşma kanıtı uydurulmaz. Proje kararı, kaynak ilişkisi veya kullanıcı cevabı icat edilmez.

## 4. Synthesis

Kronolojik transcript kopyası değil. Öğretici bir yeniden kurgu. Konuya göre gerekli olanı seç:

- Ne üzerinde çalışıldı ve neden önemliydi.
- İlgili teori.
- Teorinin nasıl implement edildiği.
- Önemli engineering kararları.
- İlgili System Design.
- Oturumda kullanılan örnekler ve akıl yürütme.
- Misconception'lar ve nasıl ele alındıkları.
- Kalan belirsizlik, açık debt ve sonraki öğrenme fırsatları.

Yapı konuya uyar. Her oturumu sabit bir şablona zorlama.

## 5. Provenance

Her `## ` section'da tek `Source:` satırı (`templates/ADAPTIVE_LEARNING_TEMPLATE.md` Source labels):

| Label | Kural |
|---|---|
| `SESSION` | Oturumda gerçekten konuşuldu. `E-NNNN` ref'leri zorunlu ve log'da var olmalı. |
| `SUPPLEMENTARY` | Oturum sonrası tamamlayıcı materyal. Güvenilir kaynak, proje gerçeği veya mevcut bilgi sözleşmesi parantez içinde; zorunlu. Kaynak uydurulmaz. Konuşulmuş veya öğrenilmiş diye sunulmaz. |
| `UNRESOLVED` | Belirsiz veya açık bilgi. |

- `UNDERSTOOD` ve `DEMONSTRATED` kelimeleri öğretim metninde yok. Statü yalnız writer'ın ürettiği `## Learning status (derived)` section'ındadır; `UNDERSTANDING_LOG` ve queue §B'den türetilir.
- `UA-` ref'i verilirse log'da var olmalı.

## 6. Presentation

Sunum geometrisi bilginin yapısından seçilir (`templates/ADAPTIVE_LEARNING_TEMPLATE.md` Presentation). Derinlik (L0–L4) ayrı boyuttur.

| Bilgi | Strategy |
|---|---|
| Formül, model | `FORMULA_DECOMPOSITION` |
| Hiyerarşi | `CONCEPT_MAP` |
| Veri akışı | `PIPELINE` |
| Durum | `STATE_MACHINE` |
| Karar | `DECISION_TREE` |
| Zaman | `TIMELINE` |
| Karşılaştırma | `COMPARISON_MATRIX` |
| Hata | `FAULT_TREE` |
| Neden–sonuç | `CAUSAL_CHAIN` |
| Bileşenler | `COMPONENT_DIAGRAM` |
| Diğer | `PROSE` |

- Strategy anlamayı artırdığı için seçilir, görsellik için değil.
- Markdown uyumlu biçim. Mermaid desteklenmezse okunur metin fallback'i.
- Diyagram için Graph relation veya dependency claim'i üretme. Öğretim illüstrasyonu stored semantic relation değildir. NEXT okuma sırasıdır, dependency değildir.
- Dış rendering servisi veya HTML yok.

## 7. Write

1. Öğretim section'larını candidate dosyasına yaz: `docs/learning/sessions/<session_id>/ADAPTIVE_LEARNING.candidate.md`.
2. `note --file <candidate>` çalıştır. Writer kontrol eder, başlığı, derived statü tablosunu ve revision geçmişini ekler, `NOTE_UPDATED` yazar, candidate'i siler.
3. `BLOCKED` ise nedenini düzelt; kullanıcı onayı aynı kalır.

- Body ve derived statü/debt tablosu aynıysa not yazılmaz (no-op): revizyon yok, session log'a `NOTE_UNCHANGED` yazılır ve onay kullanılmış olur. Body aynı ama statü veya açık debt değiştiyse onaylı güncelleme yeni revizyon yazar. Revision tablosu her değişikliği ve türünü izler (`change`: `BODY`, `STATUS`, `BODY+STATUS`).
- Kesilen yazım bir sonraki writer komutunda tamamlanır (`references/amml/WORK_MODE.md` §9).
- Not yazımı `UNDERSTANDING_LOG`, queue §B, ledger, graph veya Concept Home'a yazmaz.
- Mevcut ULA ve Concept Home içeriğini kopyalama; link ver. Oturuma özgü örnekler korunur.

## 8. Knowledge view

`docs/learning/STAY_IN_THE_LOOP.md` ana navigasyon yüzeyidir. Session dokümanları yalnız Project Home'daki tek bir `Learning Sessions` satırı ile erişilir (`references/09_KNOWLEDGE_VIEW.md` §3.1). View'a session içeriği kopyalanmaz.

## 9. Must not

- Onaysız güncelleme.
- Ek materyali oturumda konuşulmuş veya öğrenilmiş gibi sunma.
- Not üretimiyle debt kapatma veya statü değiştirme.
- Ana view'u transcript veya ders birikimine çevirme.
