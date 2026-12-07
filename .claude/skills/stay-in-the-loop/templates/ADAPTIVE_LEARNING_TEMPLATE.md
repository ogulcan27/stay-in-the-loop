# Adaptive Learning

> Template: `.claude/skills/stay-in-the-loop/templates/ADAPTIVE_LEARNING_TEMPLATE.md`
> Target: `docs/learning/sessions/<session_id>/ADAPTIVE_LEARNING.md`
> Role: **DERIVED LEARNING MATERIAL.** Öğrenme kanıtı değildir. Kurallar: `references/amml/ADAPTIVE_LEARNING_UPDATE.md`.

Claude yalnız `## ` öğretim section'larını yazar (candidate). Writer başlığı, `## Learning status (derived)` ve `## Revisions` section'larını ekler.

Örnek section:

```text
## Neden bu cache katmanı?
Source: SESSION (E-0004, E-0007)
Presentation: DECISION_TREE

<öğretim metni>
```

## Source labels

Her `## ` section'ın ilk satırlarında tek `Source:` satırı vardır.

| Label | Anlam |
|---|---|
| `SESSION` | Oturumda gerçekten konuşulan içerik. `E-NNNN` event ref zorunlu. |
| `SUPPLEMENTARY` | Oturumdan sonra eklenen tamamlayıcı materyal. Kaynak parantez içinde, zorunlu: proje dosyası, Concept Home veya dış kaynak. Konuşulmuş veya öğrenilmiş sayılmaz. |
| `UNRESOLVED` | Belirsiz veya açık bilgi. |

## Presentation

Opsiyonel `Presentation:` satırı. Bilginin yapısına göre seçilir. Diyagram anlamayı artırmıyorsa kullanılmaz.

| Bilgi yapısı | Strategy | Markdown biçimi |
|---|---|---|
| Matematiksel model | `FORMULA_DECOMPOSITION` | Formül + bileşen tablosu |
| Hiyerarşik bilgi | `CONCEPT_MAP` | İç içe liste veya Mermaid `flowchart TD` |
| Veri dönüşümü | `PIPELINE` | Mermaid `flowchart LR` veya `A → B → C` |
| Durum geçişi | `STATE_MACHINE` | Mermaid `stateDiagram-v2` veya geçiş tablosu |
| Karar ve trade-off | `DECISION_TREE` | Soru → dal listesi (Plinko) |
| Zaman içinde gelişme | `TIMELINE` | Tarihli liste |
| Karşılaştırma | `COMPARISON_MATRIX` | Tablo |
| Hata analizi | `FAULT_TREE` | Üst olay → neden ağacı listesi |
| Nedensel akıl yürütme | `CAUSAL_CHAIN` | `neden → sonuç` zinciri |
| System Design | `COMPONENT_DIAGRAM` | Mermaid `flowchart` bileşen + etkileşim |
| Düz açıklama | `PROSE` | Kısa paragraflar |

- Mermaid desteklenmezse aynı section'da okunur metin fallback vardır.
- Öğretim diyagramı Semantic Graph relation veya dependency claim'i değildir.

## Revisions

Writer tablosu: `revision | at | approval | body_sha256 | change`. `change`: `BODY`, `STATUS` (derived statü veya açık debt) veya `BODY+STATUS`. Body ve statü aynıysa yazım yoktur.
