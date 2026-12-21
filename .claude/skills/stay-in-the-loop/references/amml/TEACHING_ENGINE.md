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
| 4 | Bir ilişki hakkında tek odaklı soru (`ask`); zorunlu öğeler soruda açık (§7) |
| 5 | Dur ve bekle. Cevabı kendin verme. Turn biter. |
| 6 | Akıl yürütmeyi değerlendir: beş-neden denetimi (§8.3), sonra her zorunlu öğe için bütünlük kontrolü (§8.5) |
| 7 | Doğru kısmı koru; en küçük gap'i bul |
| 8 | Temsili değiştirerek onar |
| 9 | Cevabı vermeyen yeni bir soru ile yeniden değerlendir |
| 10 | Kanıtı kaydet (`assess`); öğrenen hazırsa devam et |

L3 ve L4 gerekince eklenir. Bir blok yaklaşık üç kavram taşır.

## 7. Questions

- Tek soru, tek seferde. Soru sorulunca turn biter. İş devam ediyormuş gibi söyleme.
- Zorunlu öğeler: soruyu yazmadan önce doğru cevabın içermesi gereken öğeleri belirle. Çoğu zaman bir veya iki öğe olur; örnek: "hangi key silinir" ve "bu neden LRU'ya aykırı". Her zorunlu öğe soruda açıkça istenir. Soruda istenmeyen şey zorunlu öğe değildir.
- Opsiyonel ayrıntı (terim, ek örnek, genel bilgi) zorunlu öğe sayılmaz. Değerlendirme sonucunu değiştirmez.
- Soru tek odaklı kalır: zorunlu öğeler aynı ilişkiye aittir (örnek: sonuç ve nedeni). Başka bir ilişki ayrı checkpoint'tir.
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
- `DEMONSTRATED` yalnız öğrenenin kendi cevabı çalışan bir mental model gösterdiğinde ve sorunun her zorunlu öğesini karşıladığında (§8.5). Kesin terim zorunlu değil; nedensel ilişki doğru olmalı.
- Belirsiz, kısmi veya çelişkili anlama: `NOT_DEMONSTRATED`; debt açık kalır.

### 8.2 Runtime enforcement

`assess` komutu şunları kontrol eder (`references/amml/WORK_MODE.md` §9):

- Alıntı, bu oturumun transcript'inde sorudan sonra gönderilmiş gerçek bir öğrenen mesajında aynen var. Claude çalışırken yazılan mesaj da sayılır; zamanı gönderildiği andır. Sorudan önce gönderilen cevap kanıt değildir.
- Alıntı yalnız self-report değil; iki outcome için de. Self-report içeren gerçek bir cevap değerlendirilebilir.
- `DEMONSTRATED` alıntısı asistan metninin kopyası değil.
- Hedef concept ve `subject_ref` sorudan gelir; `KD-` debt yalnız kendi concept'i için kapanır.

Transcript bulunamazsa kanıt kredilendirilmez. Öğrenen metni uydurulmaz.

### 8.3 Five-cause audit

Gap'e karar vermeden önce kontrol et: materyal hatası, soru hatası (belirsiz veya yönlendirici), öğretmen sezgisi veya düzeltme hatası, eksik ön koşul, öğrenen modeli. Öğrenen modeli dışında bir neden katkı verdiyse ilk cevap misconception değildir; materyali onar, adil yeni deneme ver.

### 8.4 Repair

- Her yeniden değerlendirme bir şeyi değiştirir: temsil, kapsam, örnek veya yön. Aynı soru iki kez sorulmaz. Writer aynı concept için aynı soru metnini reddeder.
- Precision ile correction ayrıdır: öğrenenin her ifadesi doğru kalıyorsa precision; değilse correction ve yeniden değerlendirme.
- Eksik zorunlu öğe precision değildir. `DEMONSTRATED` satırının `note` alanına yazılmaz; sonuç `NOT_DEMONSTRATED` olur (§8.5).
- Özet, öğrenenin cevabından daha kesin yazılmaz. Ek kesinlik `note` alanına gider.
- İlerleme yoksa öğrenene seçenek ver: başka temsil, ara ver, öğrenmeyi ertele ve yetkili işe devam et.

### 8.5 Completeness check

`assess` çağırmadan önce:

1. Sorunun zorunlu öğelerini soru metninden al (§7).
2. Öğrenenin gerçek cevabını her zorunlu öğe ile ayrı karşılaştır: doğru, eksik veya yanlış. Kesin terim gerekmez; anlamca eşdeğer açıklama doğrudur.
3. Sonucu tablodan al:

| Cevap | Outcome |
|---|---|
| Her zorunlu öğe doğru (eşdeğer anlam yeter) | `DEMONSTRATED` |
| En az bir zorunlu öğe eksik | `NOT_DEMONSTRATED` |
| Bir zorunlu öğe yanlış veya cevap onunla çelişiyor | `NOT_DEMONSTRATED` |
| Genel açıklama; sorulan soruyu cevaplamıyor | `NOT_DEMONSTRATED` |

- Yalnız self-report ("anladım", "işi bitti say") kanıt değildir (§8.1). O mesajdan değerlendirme yazılmaz; soru açık kalır. Self-report bir cevapla birlikte gelirse yalnız cevap kısmı değerlendirilir.
- `NOT_DEMONSTRATED` kaydı: `--summary` yalnız öğrenenin doğru gösterdiğini korur. `--note` eksik veya yanlış zorunlu öğeyi adlandırır. Writer notsuz `NOT_DEMONSTRATED` yazmaz.
- Not cevabı açık etmez: doğru cevap, beklenen değer, çözüm veya cevaba götüren ipucu yazılmaz. Eksik key, değer veya sıranın kendisi nota girmez. Not dosyada kalır; öğrenen okuyabilir.

| Güvenli not | Cevabı açık eden not |
|---|---|
| Eksik: senaryoda silinecek key adlandırılmadı | Eksik: silinecek key a |
| Eksik: move_to_end olmayan durum cevaplanmadı | Eksik: move_to_end olmasa a front'ta kalır |
| Yanlış: yazma sırası ters | Yanlış: önce log, sonra data dosyası |

- Kısmi cevabı bütünüyle yanlış diye sunma. Önce doğru kısmı söyle, sonra eksik olan tek öğeyi.
- Sonuç statüsü `NEEDS_REVIEW` olur. Bağlı `OPEN` debt açık kalır; writer debt'i yalnız `DEMONSTRATED` ile kapatır.

Eksik cevaptan sonra hedefli onarım:

1. Doğru akıl yürütmeyi koru.
2. En küçük eksik öğeyi seç.
3. Beş-neden denetimini yap (§8.3). Soru veya materyal gap'e neden olduysa önce onu onar.
4. Yalnız o eksik öğe hakkında tek, yeni, odaklı soru sor (`ask`, aynı concept; açık debt varsa ona bağlanır). Orijinal soruyu tekrar etme. Numaralı alt sorular ekleme. Eksik öğe için gerekli değilse yeni bir karşılaştırma ekleme.
   - Takip sorusu tam olarak bir cevap ister: eksik öğe. Ek sonuç, ikinci bağımsız açıklama, gereksiz karşılaştırma veya ek ara hesap istemez.
   - Kural anlama göredir, kelimeye göre değil. "ve" verilen girdileri bağlayabilir; ikinci bir cevap istiyorsa kullanılmaz.
5. Cevabı takip sorusundan önce veya soru içinde verme. Takip sorusu cevabı varsaymaz ve cevaba götüren ara adımın sonucunu (sıra, seçilen key, değer) söylemez; öğrenen o adımı kendisi yapar. Amaç hedefli öğrenme; yeni bir sınav değil.

| Eksik öğe | Odaklı takip sorusu |
|---|---|
| A: senaryoda silinecek key | Kapasite 3 örneğinde move_to_end olmasaydı, d eklenince hangi key silinirdi? |
| B: move_to_end olmayan durum | get a sırayı değiştirmeseydi, put c geldiğinde hangi key evict edilirdi? |

| Takip sorusu (B) | İstenen cevap sayısı |
|---|---|
| put a ve put b'den sonra get a sırayı değiştirmeseydi, put c geldiğinde hangi key evict edilirdi? | 1 |
| get a sırayı değiştirmeseydi, put c geldiğinde front'ta hangi key olurdu ve o key silinince cache'te hangi iki key kalırdı? | 2 |

6. Öğrenme kabul kriteri veya kullanıcının açık talimatı değilse yetkili iş beklemez. Önce işi bu turda sürdür, takip sorusunu güvenli durakta sor (§7).

Sınır: Writer cevabın anlamını değerlendirmez. Bütünlük kararı Claude'un yargısıdır. Writer yalnız kanıt sahipliğini (§8.2), yalnız self-report alıntısını, `NOT_DEMONSTRATED` notunun varlığını ve aynı sorunun tekrarını kontrol eder. Notun cevabı açık etmemesi ve takip sorusunun odağı Claude'un sorumluluğudur.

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
