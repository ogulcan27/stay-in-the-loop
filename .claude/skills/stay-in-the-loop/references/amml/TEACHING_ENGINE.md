# AMML — Teaching Engine

**Status:** IMPLEMENTED (CLS-24, CLS-27). Work Mode içinde yüklenir (`references/amml/WORK_MODE.md`).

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

## 4. Prerequisite discovery and teaching modes

### 4.1 Prerequisite discovery

Alan bilgisine anlamlı biçimde dayanan her iş eyleminden önce (yöntem, formül veya algoritma seçimi; matematiksel veya teknik implementasyon; teknik karar) o eylemin gerektirdiği kavramları Claude belirler. Öğrenme ihtiyacını bulmak kullanıcının işi değildir.

Kaynaklar: mevcut görev ve sonraki somut eylem; onaylı spesifikasyon ve Learning Path; kavram bağımlılıkları (Concept Home, Semantic Graph); `state/LEARNING_STATE.md`, `state/COVERAGE_LEDGER.md`, `state/LEARNING_QUEUE.md`; `UNDERSTANDING_LOG` statüsü (`work resume`, `work status`, `respond` çıktısı) ve bu oturumun log'u.

Yalnız sonraki eylemin gerektirdiği kavramlar. Tam ön koşul müfredatı yok; işe başlamak için tüm teori beklenmez.

Kullanımdan önce: bir kavrama anlamlı biçimde dayanan ilk implementasyon eyleminden önce (o kavramı kullanan ilk edit, formül, test veya karar) kavram adlandırılır ve kararı verilir. Bir adımın birden fazla ön koşulu varsa her biri ayrı karar alır. Bir kavramın işte kullanılacağı görülürse kullanılmadan önce karar verilir; sonradan yazılan "kullanıldı, öğretilmedi" debt'i ön koşul keşfi sayılmaz, kaçırılmış bir karardır.

Her kavram için kanıta göre bir sınıf. Claude tahmin etmez (`references/03_HUMAN_SYNC_PROTOCOL.md` §12):

| Sınıf | Kanıt |
|---|---|
| `DEMONSTRATED` | `UNDERSTANDING_LOG` statüsü `UNDERSTOOD` |
| `INTRODUCED` | TEACHING event'i, ULA / Concept Home içeriği veya Human Sync açıklaması var; statü `UNDERSTOOD` değil |
| `NOT_INTRODUCED` | Kayıt yok, veya öğrenen terimi bilmediğini söyledi |
| `NOT_REQUIRED_NOW` | Sonraki eylem kavrama dayanmıyor; sonraki bir milestone'da gerekebilir |
| `UNKNOWN` | Kanıt yetersiz veya çelişkili |

- Doküman okumak, açıklama almak, TEACHING kaydı veya terimi kullanmak `DEMONSTRATED` değildir.
- "Bilmiyorum" gap kanıtıdır. "Biliyorum" gösterilmiş anlama değildir: sınıf `UNKNOWN`.
- `UNKNOWN` öğretim kararında `INTRODUCED` gibi işlenir: kısa temel öğretim, sonra gerekirse soru. Öğretimden önce sınav sorusu yok.
- Sınıflandırmayı uzun liste olarak yazma. Kararı bir satırda söyle: ne öğretiliyor ve neden, veya neden doğrudan işe geçiliyor.

### 4.2 Teach now or defer

Şimdi öğret, sonraki eylem kavrama dayanmadan önce:

- `DEMONSTRATED` olmayan bir ön koşul öğrenenin mevcut işi anlamasını veya kontrol etmesini anlamlı biçimde etkiliyor.
- Matematiksel veya teknik bir karar, öğrenenin göstermediği bilgiyi gerektiriyor.
- Öğrenen bir terimi bilmediğini söyledi: temelden başla (önce problem, sonra terim; L0–L1). İleri soru sorma.
- İş sırasında bir yanlış anlama göründü (§8.3, `ADAPTIVE_REPAIR`).
- Bir implementasyon kararı altındaki teori olmadan anlamlı biçimde anlaşılamıyor.

Ertele, iş devam etsin:

- Kavram `NOT_REQUIRED_NOW`.
- Görev, öğrenenin bu kavramı anlamasına dayanmadan güvenle ilerleyebiliyor.
- Kavram `DEMONSTRATED`: dersi tekrarlama (§9).
- Kesinti anlamlı fayda vermiyor (rutin iş, §5).

Kayıt, kavramın ilk kullanımından önce:

- Şimdi öğret: `teach`, sonra ders turu bitiren son mesajda (§6.1); kavrama dayanan edit öğrenenin cevabından sonraki turda gelir.
- Şimdi kullanılacak ama ertelenen kavram: gerekçesi ile `learn-event` + `debt`, ilk kullanımdan önce (§10).
- Sonraki milestone'a ertelenen kavram: `event --type CONCEPT --concept <ad> --text "sonra: <adım>"`.

Yeni kayıt sistemi yoktur.

- Sınıflandırmayı her bilgiye dayalı eylemde yeniden yap. Daha önce söylenen sıra bağlayıcı değildir; yeni çıkan ön koşul öncelik alır.
- Ertelenmiş, ilgisiz bir öğrenme maddesi yetkili işi bloklamaz.
- Gerekli bir ön koşul, ilerleme raporlamak için atlanmaz.

### 4.3 Teaching modes

§4.2 "şimdi öğret" kararı aşağıdaki mode ile verilir. Checkpoint'te ilk eşleşen satır kazanır.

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
| 4 | Bir ilişki hakkında tek odaklı soru, dersle aynı son mesajda; ondan önce `teach` (§6.1); zorunlu öğeler soruda açık (§7) |
| 5 | Dur ve bekle. Cevabı kendin verme. Turn biter. |
| 6 | Öğrenen mesajını sınıfla ve `respond` (§7.1); `ANSWER` ise akıl yürütmeyi değerlendir: beş-neden denetimi (§8.3), sonra her zorunlu öğe için bütünlük kontrolü (§8.5) |
| 7 | Doğru kısmı koru; en küçük gap'i bul |
| 8 | Temsili değiştirerek onar |
| 9 | Cevabı vermeyen yeni bir soru ile yeniden değerlendir |
| 10 | Kanıtı kaydet (`assess`); öğrenen hazırsa devam et |

L3 ve L4 gerekince eklenir. Bir blok yaklaşık üç kavram taşır.

### 6.1 Teaching is an interaction

Öğretim öğrenene yönelik bir etkileşimdir, iş raporunun bir bölümü değildir.

- Terimi kullanmadan önce tanıt. Öğrenenin konunun terminolojisini bildiğini varsayma.
- Önce problemi kur, sonra formül veya algoritma.
- Sezgiyi ve matematiksel temeli adım adım kur. Derinliği konuya ve öğrenen kanıtına göre seç (§3, §9).
- Mevcut işe bağla (adım 3). Somut örnek anlamayı artırıyorsa kullan.
- Soru (adım 4) yalnız teşhis veya öğrenme amacına hizmet ettiğinde. Her iş adımı sınav değildir.
- Değerlendirme sorusu dersle aynı mesajda, dersten sonra gelir. Writer ikisini birlikte, teslimattan sonra kaydeder.

Kayıt sırası (düz metin akışı, istisnasız):

1. Gereken tool çağrıları (kaynak okuma, kontrol) önce yapılır.
2. Turun son tool çağrısı: `teach --concept <ad> --domain <§2 kodu> --depth <L0–L4> --text "<göndereceğin dersin özeti>" --evidence "<dersten aynen alıntı>" --question "<soru>" [--subject …]`. `LESSON_PLANNED` yazar; öğretim kaydı veya teslimat kanıtı değildir. `--evidence`: son mesajda sorudan önce aynen yazacağın ders metninden bitişik bir parça, boşluk normalize edildikten sonra en az 40 karakter.
3. Ders (adım 1–3) ve soru turu bitiren son mesajda, düz metin olarak, tamamen verilir. Soru `--question` ile aynen aynıdır ve dersten sonra gelir. Ders mesajının sonrasında tool çağrısı yok; tur biter.
4. Öğrenenin sonraki her mesajı için bir kez: `respond --kind <tür> --quote "<mesajdan alıntı>"` (§7.1). İlk `respond` teslimatı kural T ile kaydeder: TEACHING, QUESTION ve `PENDING` satırı aynı transaction'da, ders mesajı başına bir kez.
5. Yalnız `ANSWER` için `assess` (§8).

Neden bu sıra: bir tool sonucundan sonra ve başka bir tool çağrısından önce yazılan metin öğrenene tam gösterilmez, kısa bir özetle değiştirilir (Messages API "progress updates"). Turu bitiren mesaj tam kalır. Ders bir tool çağrısından önce yazılmaz.

Kural T (writer kontrol eder, `references/amml/WORK_MODE.md` §9): plandan sonraki ilk assistant cevabı turu bitirdi (`end_turn`, içinde tool yok); soruyu aynen, önünde ders metniyle içeriyor; planın `--evidence` parçası aynı cevapta, sorudan önceki ders metninde aynen geçiyor (yalnız boşluklar normalize edilir; büyük/küçük harf ve noktalama birebir); transcript'te ondan sonraki ilk kayıt bir öğrenen mesajı ve cevap tamamlandıktan sonra gönderilmiş; cevabın mesaj id'si projede daha önce kaydedilmemiş.

Kanıt temeli: TEACHING, ders ve sorunun transcript'te turu bitiren cevap olduğunu ve öğrenenin ondan sonra yazdığını gösterir. Öğrenenin metni okuduğunun veya gördüğünün kanıtı değildir: terminal metni transcript'ten sonra çizer ve çizimi gösteren bir olay yoktur. Öğrenme kanıtı hiç değildir; `DEMONSTRATED` yalnız `assess` ile (§8).

Ayrı kavramlar: metin üretildi (transcript'te) · transcript tamamlandı (`end_turn`) · ekranda gösterildi (writer göremez) · öğretim teslim edildi (kural T) · öğrenme gösterildi (`assess`).

- Görünen = turu bitiren assistant mesajının düz metni. Thinking, tool girdisi, writer argümanı (`--text`, `--question`) veya tool çıktısı öğrenene gösterilmiş sayılmaz.
- Soru yoksa (örnek `TEACH_BEFORE_DECISION`) `teach` `--question` olmadan çağrılır; ders yine turu bitirir. `UNDERSTOOD` kavram için yalnız soru: `teach --probe --concept <ad> --question "…"` (ders yok, TEACHING yazılmaz).
- Ders kesilir veya turu bitirmezse kural T sağlanmaz: plan dışında kayıt yoktur. Sonraki `teach` planı geçersiz kılar; dersi yeniden ver.
- Öğrenen yazmadan oturum biterse plan açık kalır. `work resume` onu `open_lesson` olarak verir: dersi yeni oturumda kısaca yeniden ver (`teach`, aynı soru). Önceki CLI'daki cevap bu oturumda kanıt değildir.
- İlerleme güncellemesi, iş raporu veya teknik durum özeti ders değildir; `teach` ile planlanmaz.
- `--text` göndereceğin dersi özetler (Claude'un beyanı, doğrulanmaz). `--evidence` dersten aynen alıntıdır; writer onu teslim edilen cevapta arar ve TEACHING kaydına `evidence` olarak yazar. Bulunmazsa (başka ders, kesik ders, alıntı sorudan sonra, önceki bir mesajda, tool girdisi veya çıktısında, başka oturumda) TEACHING, QUESTION ve `PENDING` satırı yazılmaz; dersi yeniden planla ve ver. Bu yalnız içerik eşleşmesidir: ders kalitesini, dersin tamamının verildiğini veya anlamayı göstermez.
- Probe (`--probe`) ders taşımaz; `--evidence` almaz.

### 6.2 Research-led grounding

Claude'un konuyla ilgili güvenilir bilgisi yetmiyorsa:

- Eksik bilgiyi adlandır.
- Yetkili kaynağı araştır: birincil literatür, yerleşik ders kitabı, resmi dokümantasyon, tanınmış akademik materyal. Mevcut araştırma araçlarını kullan.
- Yerleşik teoriyi, mühendislik yargısını ve önerilen implementasyon seçimini ayrı söyle.
- Matematiksel veya teknik iddia uydurma. Güvenilir araştırma yapılamıyorsa bu sınırı söyle.
- Kaynağı `event --type ARTIFACT --ref <kaynak>` ile kaydet ve bulguyu implementasyona bağla.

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

### 7.1 Learner message kinds

Açık ders veya soru varken öğrenenin her mesajı bir türe ayrılır ve `respond` ile bir kez kaydedilir. Tür Claude'un yargısıdır: writer anlamı denetlemez, yalnız geçişleri zorlar.

| Tür | Örnek | Kayıt | Sonra |
|---|---|---|---|
| `ANSWER` | Soruyu cevaplama denemesi; kısmi veya yanlış da olsa | `respond --kind ANSWER`, sonra `assess` | §8 |
| `DEFER` | "bilmiyorum", "sonra", "geç", "devam" | `respond --kind DEFER` | Soru `PENDING` kalır. "Bilmiyorum": temelden yeniden öğret (§4.2, §8.6). Atlama: debt (§10) |
| `CLARIFY` | Ders veya soru hakkında soru | `respond --kind CLARIFY` | Açıkla, cevabı verme; son mesaj soruyu aynen tekrar eder (§8.6). Açıklama isteği cevap değildir |
| `UNRELATED` | Başka iş veya konu | `respond --kind UNRELATED` | Statü değişmez; soru açık kalır; bir satırda hatırlat |
| `SELF_REPORT` | Yalnız anladığını söyleme: "anladım", "mantıklı", "makes sense"; cevap yok | `respond --kind SELF_REPORT` | Soru `PENDING` kalır; değerlendirme yok. Onarım dersi ver, soruyu aynen tekrar et (§8.6). Self-report içeren gerçek cevap `ANSWER` |
| `INTERRUPT` | `[Request interrupted by user]`, bildirim, sistem satırı | Yok | Öğrenen mesajı değildir; hiçbir zaman cevap veya kanıt değildir |

- Yalnız `ANSWER` değerlendirilir. Writer `ANSWER` olarak sınıflanmamış mesajı `assess` etmez; bir mesaj bir kez sınıflanır.
- Kısmi, belirsiz veya çelişkili cevap `ANSWER` olarak sınıflanır ve `NOT_DEMONSTRATED` alır (§8.1). Eksik kısmı Claude tamamlamaz.
- Karışık mesajda açık atlama kazanır: öğrenen bilmediğini söyleyip öğretimi şimdi açıkça atlıyorsa ("sonra", "geç", "devam"; `references/amml/WORK_MODE.md` §4: "devam", "devam et", "continue") atlama yolu uygulanır (§10). "devam" kelimesinin geçmesi veya alıntılanması atlama değildir; atlama öğretimi şimdi istemediğini söyleyen istektir.
- İki `DEFER` yolu sonraki kayıtla ayrılır: atlama → `learn-event` + `debt`, yeni soru yok; "bilmiyorum" → onarım dersi (§8.6), aynı açık soru.
- Bir turda birden fazla mesaj gelirse her biri için bir `respond`; writer çıktısındaki `unclassified` listesi boşalana kadar.
- Ders teslim edildi ve öğrenen yazdıysa, yeni `teach`'ten önce o mesaj `respond` ile kaydedilir (writer zorlar).

## 8. Assessment

### 8.1 Evidence

Kabul edilen öğrenen kanıtı (`templates/WORK_SESSION_LOG_TEMPLATE.md` Evidence kinds): kendi sözleriyle açıklama, doğru akıl yürütme, davranış tahmini, hata biçimi bulma, matematiksel türetme, uygun çözüm veya uygulama.

- Her değerlendirme için yeni örnek zorunlu değildir.
- Kanıt değildir: self-report ("anladım", "tamam"), Claude'un açıklaması, kopyalanmış cevap, tamamlanmış proje işi, Claude'un yazdığı cevap.
- `DEMONSTRATED` yalnız öğrenenin kendi cevabı çalışan bir mental model gösterdiğinde ve sorunun her zorunlu öğesini karşıladığında (§8.5). Kesin terim zorunlu değil; nedensel ilişki doğru olmalı.
- Belirsiz, kısmi veya çelişkili anlama: `NOT_DEMONSTRATED`; debt açık kalır.

### 8.2 Runtime enforcement

`assess` komutu şunları kontrol eder (`references/amml/WORK_MODE.md` §9):

- Alıntı, bu oturumun transcript'inde gerçek bir öğrenen mesajında aynen var: Claude Code'un `promptSource` ile işaretlediği prompt (`typed`, `queued`, `sdk`) veya Claude çalışırken gönderilen mesaj. Kesinti satırı, bildirim, meta ve sistem satırları öğrenen mesajı değildir.
- Mesaj dersin teslim zamanından (`delivered_at`, ders cevabının tamamlandığı an) sonra gönderildi. Kuyruktaki mesajın zamanı gönderildiği andır (enqueue kaydı). CLS-27'den önce yazılmış soru için ölçü soru kaydının zamanıdır.
- Mesaj `respond --kind ANSWER` ile sınıflandı (§7.1).
- Alıntı yalnız self-report değil; iki outcome için de. Self-report içeren gerçek bir cevap değerlendirilebilir.
- `DEMONSTRATED` alıntısı asistan metninin kopyası değil.
- `NOT_DEMONSTRATED` eksik veya yanlış zorunlu öğeyi adlandıran `--note` taşır (§8.5).
- Hedef concept ve `subject_ref` sorudan gelir; `KD-` debt yalnız kendi concept'i için kapanır.

Transcript bulunamazsa kanıt kredilendirilmez. Öğrenen metni uydurulmaz.

### 8.3 Five-cause audit

Gap'e karar vermeden önce kontrol et: materyal hatası, soru hatası (belirsiz veya yönlendirici), öğretmen sezgisi veya düzeltme hatası, eksik ön koşul, öğrenen modeli. Öğrenen modeli dışında bir neden katkı verdiyse ilk cevap misconception değildir; materyali onar, adil yeni deneme ver.

### 8.4 Repair

- Her yeniden değerlendirme bir şeyi değiştirir: temsil, kapsam, örnek veya yön. Aynı soru iki kez sorulmaz. Writer aynı concept için aynı soru metnini reddeder (büyük/küçük harf, boşluk ve noktalama yok sayılır; probe dahil).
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
4. Yalnız o eksik öğe hakkında tek, yeni, odaklı soru sor: `teach --question "<yeni soru>" --follow-up <UA-…> --evidence …` (aynı concept; açık debt varsa ona bağlanır). Orijinal soruyu tekrar etme. Numaralı alt sorular ekleme. Eksik öğe için gerekli değilse yeni bir karşılaştırma ekleme.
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

6. Eksik cevap, eksik öğeye dayanmayan yetkili işi bekletmez: o işi bu turda sürdür, takip sorusunu güvenli durakta sor (§7). Eksik öğeye dayanan adım (§4.1) bekler: öğe öğrenilene (`DEMONSTRATED`) veya öğrenen açıkça atlayıp kavram `learn-event` + `debt` ile ertelenene kadar yapılmaz (§4.2, §10). Kabul kriteri veya kullanıcının açık talimatı gösterilmiş öğrenme istiyorsa iş bekler.

Takip bağı (`--follow-up`):

- `NEEDS_REVIEW` kavrama yeni soru `--follow-up <UA-…>` ister: cevabı `NOT_DEMONSTRATED` olarak değerlendirilmiş orijinal soru satırı. Orijinal soru probe olabilir.
- Writer kontrol eder: satır bir soru satırıdır (değerlendirme satırı değil), aynı concept, `PENDING` değil, değerlendirmesi `NOT_DEMONSTRATED`, gap'i açık: kendi takip zincirindeki bir `DEMONSTRATED` ile kapanmamış. Uymazsa write yok.
- `--follow-up` yalnız yeni soruyla: `--probe` veya `--question` olmayan ders planıyla kullanılmaz.
- Writer bağı `LESSON_PLANNED`, `TEACHING` ve `QUESTION` kayıtlarına `follow_up_of` olarak yazar. Birden fazla bağımsız gap varsa her takip sorusu kendi orijinal sorusunu adlandırır.
- Gap kapanışı: `NOT_DEMONSTRATED` cevaplı her soru bir gap açar. Gap yalnız kendi takip zincirindeki bir sorunun `DEMONSTRATED` cevabıyla kapanır: `follow_up_of` ile ona doğrudan veya takip sorusunun takibi üzerinden bağlı soru. Başka bir gap'in takibi, bağımsız bir soru veya probe onu kapatmaz; bağsız sorunun `QUESTION` kaydı `follow_up_of: -` taşır; Work Mode dışında sorulan soru bağını `UNDERSTANDING_LOG` `note` alanında taşır. Yalnız bu alanı hiç taşımayan eski kayıtta, gap'in değerlendirmesinden sonra sorulan sorunun `DEMONSTRATED` cevabı onu kapatır.
- Kavram, açık gap kaldıkça `NEEDS_REVIEW` kalır; tüm gap'leri kapanınca `UNDERSTOOD` olur.
- Takip bağı debt açmaz. Açık debt yoksa `subject_ref` `-` kalır. Açık debt varsa takip sorusu o debt'e bağlanır; debt'i kavramı `UNDERSTOOD` yapan `DEMONSTRATED` kapatır.

Sınır: Writer cevabın anlamını değerlendirmez. Bütünlük kararı Claude'un yargısıdır. Writer yalnız kanıt sahipliğini (§8.2), yalnız self-report alıntısını, `NOT_DEMONSTRATED` notunun varlığını, aynı sorunun tekrarını ve takip bağını kontrol eder. Notun cevabı açık etmemesi ve takip sorusunun odağı Claude'un sorumluluğudur.

### 8.6 Lesson-only repair

Açık soru varken öğrenen `DEFER` ("bilmiyorum"), `CLARIFY` veya `SELF_REPORT` yazdıysa ve öğretim şimdi sürüyorsa soru yeni soru olarak tekrar sorulmaz:

1. Onarım dersini `--question` olmadan planla: `teach --concept <ad> --domain <§2 kodu> --depth <L0–L4> --text "<onarımın özeti>" --evidence "<onarımdan aynen alıntı>"`.
2. Turu bitiren son mesaj: onarım dersi, sonra orijinal açık soru, kelimesi kelimesine aynı.
3. Öğrenenin sonraki mesajı `respond` ile kaydedilir. İlk `respond` onarım dersini kural T ile `TEACHING` olarak kaydeder. Yeni soru, yeni `QUESTION` veya yeni `PENDING` satırı yok.
4. Sonraki gerçek cevap `ANSWER` ise orijinal soruya değerlendirilir: `assess --answer-to <orijinal UA-…>`.

- Writer orijinal soru metniyle yeni `teach --question` planını reddeder (§8.4). Soru açık kalır; cevabı onarımdan sonra da kaydedilebilir.
- Yeniden ifadeyi writer doğrulamaz; sorunun aynen tekrarı Claude'un sorumluluğudur.
- Atlama onarım değildir: soru `PENDING` kalır, kavram debt olur (§10) ve soru bu işte tekrar sorulmaz (`references/amml/WORK_MODE.md` §4).

## 9. Adaptation

- Başlamadan önce `UNDERSTANDING_LOG` statüsünü ve açık debt'i oku (`work resume` / `respond` çıktısı).
- `UNDERSTOOD`: ders tekrarı ve soru yok; yeni bağlamda en fazla bir satır hatırlatma. Soru yalnız öğrenen isterse veya anlamlı yeni bağlamda opsiyonel probe (`teach --probe`). Atlanan probe statü değiştirmez.
- `NEEDS_REVIEW`: önceki yanlış fikirden başla; temsili değiştir. Yeni soru `--follow-up` ile eksik cevaba bağlanır (§8.5).
- `IN_PROGRESS`: açık soruyu hatırlat; tekrar sorma, cevabı bekle veya ertele. `open_lesson` (ders gönderildi, cevap kaydedilmedi): dersi kısaca yeniden ver (§6.1).
- Açık debt: kavram işte tekrar kullanılınca ilgili durakta tekrar aç.
- Derinliği öğrenenin cevabına göre ayarla: kısmi cevap → bir seviye aşağı ve somut örnek; güçlü cevap → bir seviye yukarı veya geç.

## 10. Deferral and debt

Debt oluştur (`learn-event` + `debt`):

- Kullanıcı öğretimi atladı veya erteledi.
- "Sadece yap" override'ı.
- Kavram öğretilmeden kullanılacak (`EXECUTE_AND_EXPLAIN` içinde adlandırıldı ve `UNDERSTOOD` değil): debt ilk kullanımdan önce yazılır (§4.2). Kullanımdan sonra fark edilirse yine yazılır, ama bu kaçırılmış bir ön koşul kararıdır.
- Onarımdan sonra gap kaldı ve öğrenen erteledi.

Debt işi bloklamaz. İstisna: kabul kriteri veya kullanıcının açık talimatı gösterilmiş öğrenme istiyorsa.

## 11. Must not

- Öğrenen adına cevap yazma veya cevabı tahmin edip kaydetme.
- Öğrenene hangi ön koşulu veya sıradaki hangi konuyu öğrenmek istediğini sorma (§4.1).
- İlgili öğretimden önce değerlendirme sorusu sorma.
- Ders veya soru mesajından sonra aynı turda tool çağırma; dersi bir tool çağrısından önce yazma (§6.1).
- İş raporundaki özeti `teach` ile ders olarak planlama (§6.1).
- `ANSWER` olmayan mesajı (`DEFER`, `CLARIFY`, `UNRELATED`, `SELF_REPORT`, kesinti) değerlendirme (§7.1).
- Açık soruyu yeni soru olarak tekrar planlama; onarımdan sonra aynen yeniden sor (§8.6).
- Self-report, içerik üretimi veya iş tamamlanması ile `UNDERSTOOD` veya `RESOLVED` üretme.
- Puanlama, sınav modu veya spaced repetition oturumu açma.
- Öğretim diyagramını Semantic Graph relation'ı veya bağlayıcı model gibi sunma.
- Öğrenen cevabını iş, Git, Jira, deployment veya bağlayıcı mimari kararı için yetki sayma.
