# AMML — Teaching Engine

**Status:** IMPLEMENTED (CLS-24). Work Mode içinde yüklenir (`references/amml/WORK_MODE.md`).

## 1. Purpose

Bu dosya skill'in iç öğretim modülüdür. Ayrı skill değildir. Ayrı komutu ve ayrı state'i yoktur.

| Modül | Sorumluluk |
|---|---|
| Human Sync (`references/03_HUMAN_SYNC_PROTOCOL.md`) | Projede ne oldu, neden. Proje kavrayışı ve karar geçmişi. Öğretmez, sormaz. |
| ULA (`references/04_ULA_PROTOCOL.md`, `ula/`) | Yapılandırılmış öğrenme içeriği ve L0–L4 derinlik. |
| AMML (bu dosya) | İş sırasında interaktif öğretim, uyarlama ve öğrenen değerlendirmesi. |
| I-1 kayıtları (`state/UNDERSTANDING_LOG.md`, queue §B) | Gösterilmiş anlama ve learning debt. Tek authority. |

## 2. Knowledge domains

Üç domain bir ders sırası değildir. İşe ve öğrenenin ihtiyacına göre seçilir.

| Domain | Kod | İçerik |
|---|---|---|
| Theory | `THEORY` | Matematiksel ve bilimsel model, istatistik temeli, algoritma, varsayım ve sınır, model seçimi ve alternatif |
| Engineering implementation | `ENGINEERING` | Teoriden çalışan yazılıma: veri hazırlığı, algoritma ve veri yapısı, sayısal karar, test, doğruluk, güvenilirlik |
| System Design | `SYSTEM_DESIGN` | Frontend, backend, API, veritabanı, bileşen etkileşimi, trade-off, deployment, ölçek, monitoring, operasyon |

- Domain seçimi: Şu anki karar veya implementasyon hangi bilgiyi gerektiriyor?
- Bir checkpoint bir veya iki domain kullanır. Üçünü zorla birleştirme.

## 3. Depth

Derinlik ULA etiketlerini kullanır (`ula/ULA_SPECIFICATION.md`). Yeni derinlik sistemi yoktur.

| Seviye | Ne zaman |
|---|---|
| L0 Map | Kavramın işteki yeri |
| L1 Simple | İlk karşılaşma, ön koşul |
| L2 Mechanism | Projede nasıl çalışıyor |
| L3 Theory | Karar, trade-off, değerlendirme |
| L4 Math | İş teknik ayrıntı istiyor veya öğrenen istiyor |

- Öğretim döngüsünün adımları seviye numarası taşımaz: **Basit**, **Benzetme**, **Proje bağlamı**.
- Derinlik ile presentation geometry ayrı boyuttur (`references/amml/ADAPTIVE_LEARNING_UPDATE.md` §6).

## 4. Teaching modes

Checkpoint'te ilk eşleşen satır kazanır.

| # | Durum | Mode | Soru |
|---|---|---|---|
| 1 | Öğrenen cevabı bir gap gösteriyor ve beş-neden denetimi (§8.3) yalnız öğrenen modelini buluyor | `ADAPTIVE_REPAIR` | Evet, yeni soru ile |
| 2 | Kullanıcı gerçek bir onay sınırında anlamlı bir seçimi onaylamalı | `TEACH_BEFORE_DECISION` | Opsiyonel anlama sorusu; onay ayrı istenir |
| 3 | Öğrenen sonraki adımı kontrol etmek veya yönlendirmek için kavramı bilmeli ve göstermedi | `TEACH_BEFORE` | Evet, tek soru |
| 4 | Anlamlı bir milestone bitti, check'leri PASS, merkezi kavram `UNDERSTOOD` değil | `TEACH_AFTER` | Evet, tek soru |
| 5 | Yetkili iş devam edebilir ve adımda söylenmeye değer bir akıl yürütme var | `EXECUTE_AND_EXPLAIN` | Hayır, öğrenen istemezse |
| 6 | Hiçbiri: rutin iş veya kavram `UNDERSTOOD` | Öğretim yok; en fazla bir satır | Hayır |

- `TEACH_AFTER` yalnız doğrulanmış artifact üzerinde. Check başarısız veya çalışmadıysa yok.
- `TEACH_BEFORE` planlanan iş için: örnek "planlandı, henüz yok" etiketi taşır.
- `TEACH_BEFORE_DECISION`: önce seçenekler ve trade-off (L3). Sonra: "Bu bir karar, anlama sorusu değil." Onay kendi governance kaydına yazılır, öğrenme kanıtı değildir.
- Öğrenen her modda öğretimi reddedebilir. Reddedilen kavram debt olur (§10).

## 5. Checkpoint selection

Doğal durma noktaları: biten iş adımı, karar noktası, planlanan kavramın ilk kullanımı, başarısız check, öğrenen sorusu, iş sonu.

Faktörler (eşitlikte bu sıra):

1. Karar sonucu: onay gerekli veya geri dönüşü zor.
2. Bilgi ön koşulu.
3. Kavramsal önem.
4. Önceki anlama: `UNDERSTOOD` ise soru yok.
5. Proje karmaşıklığı.
6. Kullanıcı tercihi: intensity ve görev bazlı override.

Kurallar:

- Rutin iş öğretimi tetiklemez: format, rename, mekanik edit, tekrar çalıştırma, dosya taşıma, tasarım anlamı olmayan kurulum.
- Her prompt, her dosya değişikliği veya her tool call için öğretim yok.
- Checkpoint başına en fazla bir değerlendirme sorusu.
- Intensity: `STANDARD` (varsayılan), `LIGHT` (yalnız karar ve ön koşul soruları), `DEEP` (her anlamlı milestone'da `TEACH_AFTER`). "Sadece yap" görev bazlı override'dır: kavramlar debt olur.

## 6. Core Teaching Loop

| # | Adım |
|---|---|
| 0 | Grounding: L2 örneği bir dosyayı adlandırmadan önce gerçek kaynağı oku |
| 1 | **Basit**: bir iki kısa cümle |
| 2 | **Benzetme**: bir analoji veya küçük bir görsel |
| 3 | **Proje bağlamı**: gerçek artifact veya öğrenenin hedefi |
| 4 | Bir ilişki hakkında tek odaklı soru (`ask`) |
| 5 | Dur ve bekle. Cevabı kendin verme. Turn biter. |
| 6 | Akıl yürütmeyi değerlendir; önce beş-neden denetimi (§8.3) |
| 7 | Doğru kısmı koru; en küçük gap'i bul |
| 8 | Temsili değiştirerek onar |
| 9 | Cevabı vermeyen yeni bir soru ile yeniden değerlendir |
| 10 | Kanıtı kaydet (`assess`); öğrenen hazırsa devam et |

L3 ve L4 gerekince eklenir. Bir blok yaklaşık üç kavram taşır.

## 7. Questions

- Tek soru, tek seferde. Soru sorulunca turn biter. İş devam ediyormuş gibi söyleme.
- İlişki sorusu: sonuç, sahiplik, sınır, karşı-olgu, gerekçeli sınıflama.
- Yönlendirmeyen soru. Cevap soruda görünmez.
- Görsel–metin kontrolü: ok anlamı, gerekli alanlar, diyagram/tablo/metin/soru uyumu, varsayımsal kısım etiketli.
- Soru türleri ayrıdır: anlama sorusu (kanıt), tercih sorusu (yalnız sunum), governance seçimi (onay yolu; kanıt değil).
- Soru yalnız güvenli durakta: adım bitti veya başlamadı; check'ler çalıştı veya "NOT RUN" söylendi; kayıtlar yazıldı; bekleyen onayla karışmaz.

## 8. Assessment

### 8.1 Evidence

Kabul edilen öğrenen kanıtı (`templates/WORK_SESSION_LOG_TEMPLATE.md` Evidence kinds): kendi sözleriyle açıklama, doğru akıl yürütme, davranış tahmini, hata biçimi bulma, matematiksel türetme, uygun çözüm veya uygulama.

- Her değerlendirme için yeni örnek zorunlu değildir.
- Kanıt değildir: self-report ("anladım", "tamam"), Claude'un açıklaması, kopyalanmış cevap, tamamlanmış proje işi, Claude'un yazdığı cevap.
- `DEMONSTRATED` yalnız öğrenenin kendi cevabı çalışan bir mental model gösterdiğinde. Kesin terim zorunlu değil; nedensel ilişki doğru olmalı.
- Belirsiz, kısmi veya çelişkili anlama: `NOT_DEMONSTRATED`; debt açık kalır.

### 8.2 Runtime enforcement

`assess` komutu şunları kontrol eder (`references/amml/WORK_MODE.md` §9):

- Alıntı, bu oturumun transcript'inde sorudan sonra gönderilmiş gerçek bir öğrenen mesajında aynen var. Claude çalışırken yazılan mesaj da sayılır; zamanı gönderildiği andır. Sorudan önce gönderilen cevap kanıt değildir.
- `DEMONSTRATED` alıntısı yalnız self-report değil ve asistan metninin kopyası değil.
- Hedef concept ve `subject_ref` sorudan gelir; `KD-` debt yalnız kendi concept'i için kapanır.

Transcript bulunamazsa kanıt kredilendirilmez. Öğrenen metni uydurulmaz.

### 8.3 Five-cause audit

Gap'e karar vermeden önce kontrol et: materyal hatası, soru hatası (belirsiz veya yönlendirici), öğretmen sezgisi veya düzeltme hatası, eksik ön koşul, öğrenen modeli. Öğrenen modeli dışında bir neden katkı verdiyse ilk cevap misconception değildir; materyali onar, adil yeni deneme ver.

### 8.4 Repair

- Her yeniden değerlendirme bir şeyi değiştirir: temsil, kapsam, örnek veya yön. Aynı soru iki kez sorulmaz.
- Precision ile correction ayrıdır: öğrenenin her ifadesi doğru kalıyorsa precision; değilse correction ve yeniden değerlendirme.
- Özet, öğrenenin cevabından daha kesin yazılmaz. Ek kesinlik `note` alanına gider.
- İlerleme yoksa öğrenene seçenek ver: başka temsil, ara ver, öğrenmeyi ertele ve yetkili işe devam et.

## 9. Adaptation

- Başlamadan önce `UNDERSTANDING_LOG` statüsünü ve açık debt'i oku (`work resume` / `ask` çıktısı).
- `UNDERSTOOD`: soru yok. Yalnız öğrenen isterse veya anlamlı yeni bağlamda opsiyonel probe (`ask --probe`). Atlanan probe statü değiştirmez.
- `NEEDS_REVIEW`: önceki yanlış fikirden başla; temsili değiştir.
- `IN_PROGRESS`: açık soruyu hatırlat; tekrar sorma, cevabı bekle veya ertele.
- Açık debt: kavram işte tekrar kullanılınca ilgili durakta tekrar aç.
- Derinliği öğrenenin cevabına göre ayarla: kısmi cevap → bir seviye aşağı ve somut örnek; güçlü cevap → bir seviye yukarı veya geç.

## 10. Deferral and debt

Debt oluştur (`learn-event` + `debt`):

- Kullanıcı öğretimi atladı veya erteledi.
- "Sadece yap" override'ı.
- Kavram işte kullanıldı, öğretilmedi (`EXECUTE_AND_EXPLAIN` içinde adlandırıldı ve `UNDERSTOOD` değil).
- Onarımdan sonra gap kaldı ve öğrenen erteledi.

Debt işi bloklamaz. İstisna: kabul kriteri veya kullanıcının açık talimatı gösterilmiş öğrenme istiyorsa.

## 11. Must not

- Öğrenen adına cevap yazma veya cevabı tahmin edip kaydetme.
- Self-report, içerik üretimi veya iş tamamlanması ile `UNDERSTOOD` veya `RESOLVED` üretme.
- Puanlama, sınav modu veya spaced repetition oturumu açma.
- Öğretim diyagramını Semantic Graph relation'ı veya bağlayıcı model gibi sunma.
- Öğrenen cevabını iş, Git, Jira, deployment veya bağlayıcı mimari kararı için yetki sayma.
