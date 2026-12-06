# Замена вложенных объектов и вложений (Inkognito)

Дата: 2026-12-06. Прототипы созданы в scratch-области (`research-scratch/proto/`),
не в production-коде. Исходные файлы не изменялись.

## Что обнаружено в образцах

Всего 6 из 9 образцов содержат OLE-объекты (Embed):

| ID | ProgID | Embedded part | Preview | Кол-во |
|----|--------|---------------|---------|--------|
| SAMPLE-02 | Word.Document.12 | Microsoft_Word_Document.docx (114 993 B) | image1.emf | 1 |
| SAMPLE-03 | Word.Document.12 | Microsoft_Word_Document.docx (87 532 B) | image1.emf | 1 |
| SAMPLE-06 | Excel.Sheet.12 | Microsoft_Excel_Worksheet.xlsx (57 799 B) | image4.emf | 1 |
| SAMPLE-07 | Word.Document.12 | Microsoft_Word_Document.docx (146 155 B) | image1.emf | 1 |
| SAMPLE-08 | Word.Document.12 | Microsoft_Word_Document.docx (7 744 166 B) + Microsoft_Word_Document1.docx (87 532 B) | image1.emf + image2.emf | 2 |
| SAMPLE-09 | Package | oleObject1.bin (10 752 B, OLE Compound `d0cf11e0`) | image2.emf | 1 |

Anatomy каждого OLE-объекта (`Приложение к ТЗ ...-10/47/63`, `ТЗ ...-47/63`):

```xml
<w:object w:dxaOrig="1545" w:dyaOrig="999" w14:anchorId="{...}">
  <v:shapetype id="_x0000_t2026" coordsize="21600,21600" o:spt="2026" path="m...">
  <v:shape id="_x0000_i1025" type="#_x0000_t2026" style="width:77.6pt;height:50.05pt"
           stroked="f" fillcolor="#fbfcf7">
    <v:imagedata r:id="rIdN" o:title=""/>
  </v:shape>
  <o:OLEObject Type="Embed" ProgID="Word.Document.12" ShapeID="_x0000_i1025"
               DrawAspect="Icon" ObjectID="_1855131099" r:id="rIdM"/>
</w:object>
```

Ключевые механизмы:
- `w:object` — обёртка с `w:dxaOrig`/`w:dyaOrig` (расположение/геометрия).
- `v:shapetype`/`v:shape` — Legacy VML (размер в pt), `v:imagedata r:id="rId9"` — превью.
- `<o:OLEObject>` — настоящая связь с вложением (`r:id` → `word/_rels/document.xml.rels`
  → `word/embeddings/...`).
- Preview-образ — отдельный `word/media/*.emf`, связанный отдельным `r:id`.

## Что удаляется при замене

1. `word/embeddings/*` — исходные вложенные файлы.
2. `word/media/*` — превью-картинка OLE (только если не используется другими частями).
3. `<v:shape>`, `<v:shapetype>`, `<v:imagedata>`, `<o:OLEObject>` — VML/OLE-обёртки.
4. `<w:object>` — вставляется placeholder-run на её месте.
5. Doc rels: записи на embedding и preview (`rId9`/`rId10`, `rId8`/`rId9`, ...).
6. `[Content_Types].xml`: override на удалённые части (если есть).

Что НЕ удаляется: тело остальных частей (document/styles/settings/headers/footers/
footnotes/endnotes/comments), другие media-картинки (inline), customXml, docProps
(автор/дата — отдельно, см. раздел «Ограничения»).

## Прототипы (scratch-результаты)

| ID | Вставка | Preview | Embeddings | Проверка |
|----|---------|---------|------------|----------|
| SAMPLE-02 | 1 run | image1.emf | Microsoft_Word_Document.docx | OK |
| SAMPLE-03 | 1 run | image1.emf | Microsoft_Word_Document.docx | OK |
| SAMPLE-06 | 1 run | image4.emf | Microsoft_Excel_Worksheet.xlsx | OK |
| SAMPLE-07 | 1 run | image1.emf | Microsoft_Word_Document.docx | OK |
| SAMPLE-08 | 2 runs | image1.emf + image2.emf | Microsoft_Word_Document.docx + Microsoft_Word_Document1.docx | OK |
| SAMPLE-09 | 1 run | image2.emf | oleObject1.bin | OK |

Проверка каждого прототипа (все 6):
- ZIP валидный, все XML-части парсятся.
- Нет dangling `r:id` ссылок на удалённые части.
- `word/embeddings/` отсутствует, `image1.emf`/`image2.emf`/`image4.emf` отсутствует.
- `[Content_Types].xml` — override на удалённые части убран; default `docx`/`xlsx`/`emf`
  остаётся, но не привязан к отсутствующим частям.
- Заглушка `[ВСТАВКА ОБЪЕКТА: удалено при обезличивании]` вставлена на месте исходной
  обёртки (в том же paragraph).
- Вставляемый run сохраняет размер `w:object` по геометрии (в прототипе: фиксированный
  placeholder-run, геометрия не скопирована строго — см. Ограничения).

## Что NOT проверено / исключено из прототипа

- Открытие в MS Word — **не выполнено** (нет инструмента Word в среде). Проверка
  структуры (ZIP/XML/rels/content-types) не равна проверке в Word.
- Оригинальные `w:dxaOrig`/`w:dyaOrig`/`wp:anchorId` — не восстановлены в
  placeholder; в прототипе заглушка — обычный inline-run без обёртки. Для production
  стоит сохранить `w:object` по геометрии, заменив внутренние обёртки.
- `w14:anchorId` — свойства Word 2010+ (привязка) не восстановлены.
- Author/date/time в comments.xml + people.xml (SAMPLE-08) не удаляются прототипом.
- Встраиваемый файл "Package" (OLE Compound) — структура неизвестна 1:1; прототип
  удаляет embedded part и превью, как и у Word.Document/Excel.Sheet.

## Риски/несоответствия

- SAMPLE-08 (2 вложения) — оба вложения одного семейства (Word.Document) разных размеров;
  оба удалены корректно.
- Превью-картинки других OLE (image1..4.emf) — проверено наличие только для OLE-вложенных
  образцов, inline-изображения (media/image5..15) оставлены нетронутыми.
- `VML imagedata` без `o:OLEObject` — не обнаружено.
