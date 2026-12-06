# OOXML-покрытие: механизмы, реально используемые в образцах (Inkognito)

Дата: 2026-12-06. Анализ по 9 образцам (SAMPLE-01..09). Для каждого механизма:
факты + риск. Никаких значений из образцов не публикуется.

## 1. Тело документа (word/document.xml)
- Все 9 образцов: параграфы, таблицы, inline-images.
- Inline DrawingML (`wp:inline`/`a:blip`) — все 9 (1–13 blips на образец).
- Legacy VML (`v:shape`) — только OLE-образцы (SAMPLE-02,03,06,07,08,09) — 1–2 штуки (VML shape для OLE preview).
- Нет `w:txbxContent` (text boxes) — нет.
- Нет внешних hyperlinks; только внутренние `w:hyperlink w:anchor="_Toc..."` (TOC): 0–17 на образец.
- Нет track changes (`w:ins`/`w:del` = 0).
- Нет hidden runs в 8 из 9 (SAMPLE-06: 11 `w:vanish`).
- Нет comments в 8 из 9 (SAMPLE-08: 2 comment ranges, text 5 runs).
- Нет embedded/external OLE других типов.

## 2. Headers/Footers
- Header 1 + Header 2 + Footer 1 + Footer 2 — есть во всех 8 образцах с шапкой
  (SAMPLE-06 — без). Текст/др. абсолютно стандартный: номер страницы, название.
- Механизм: `word/header1.xml`, `word/header2.xml`, `word/footer1.xml`, `word/footer2.xml`
  + их rels.

## 3. Footnotes/Endnotes
- Все 8 образцов с сносками: footnotes = 2, endnotes = 2 (оба типа).
- SAMPLE-06 — нет footnotes/endnotes.

## 4. Comments (SAMPLE-08)
- `word/comments.xml` + `commentsExtended.xml` + `commentsIds.xml` +
  `commentsExtensible.xml` + `people.xml`.
- 2 comment ranges; 5 text runs в comments; author/date в attributes.
- people.xml содержит стандартные w:people-маски, без `w:name` (маскирование в
  замаскированном виде, не публикуется).

## 5. Fields
- `w:fldSimple` — 0/4/6 на образцы с сносками (в некоторых Приложениях).
- `w:instrText` — 0–43 на образец (чаще TOC/page-number/date-поля).
- SAMPLE-06: 6 fldSimple + 6 instrText, все внутренние.
- Нет external-link полей, нет `w:sdt` (structured document tags) — нет.

## 6. Свойства документа (docProps)
- `docProps/core.xml`: creator, lastModifiedBy, title, created, modified (+lastPrinted
  в SAMPLE-05), keywords/subject/description (Приложения).
- `docProps/app.xml`: Application, Company, Page/Words/Characters, Paragraphs,
  HeadingPairs, TitlesOfParts и прочее.
- `docProps/custom.xml`: 2 `property` элементов в ТЗ-образцах (5 ТЗ файлов).
- Все свойства содержат персональные данные (ФИО автора/модификатора) — считаются
  confidential.

## 7. customXml + webSettings
- `customXml/item1.xml` и `item2.xml` + `itemProps1/2.xml` + `_rels` — есть во всех
  9 образцах.
- В customXml хранится дополнительный метаданные (см. §1), в Приложении-01 (SAMPLE-06)
  — примечания/библиография (b:Sources).
- `word/webSettings.xml` — все 9.

## 8. Скрытый текст
- Только SAMPLE-06: 11 `w:vanish` runs.
- Не проверяется факт наличия значений, т.к. содержимое скрыто (не раскрывается).

## 9. Гиперссылки и mailto
- Нет external hyperlinks ни в одном образце.
- Нет mailto.
- Внутренние `_Toc` ссылки (TOC) — 0–17; не являются источником персональных данных.

## 10. OLE / вложенные объекты
- 6 образцов, 7 вложений (2 в SAMPLE-08).
- ProgID: Word.Document.12 (4), Excel.Sheet.12 (1), Package (1) — все 3 семейства.
- Preview — image1.emf/image2.emf/image4.emf; у OLE нет inline blip.
- Геометрия: `w:dxaOrig="1545"`/`w:dyaOrig="999"`; размер 77.6pt × 50.05pt.

## 11. Что НЕ обнаружено (но в теорию OOXML входит)
- Нет `w:sdt` (structured document tags).
- Нет `w:fldSimple` с внешними URL.
- Нет VML/DrawingML посторонних объектов (только embedded OLE + inline images).
- Нет comments в 8 из 9.
- Нет track changes.
- Нет внешних hyperlink.
- Нет embedded XLSX без Preview (XLSX embeddings всегда имеют preview).
- Нет `w:pict` (legacy picture), `w:object` с `o:sp` (у нас только VML shape).
- Нет headers/footers без inline-элементов.

## Риск-кластеры для production

1. **custom.xml / core.xml / app.xml / customXml** — авторство и дата (lastPrinted)
   — должны быть заменены/удалены; ФИО у автора (lastModifiedBy) запрещено оставлять.
2. **comments** — в SAMPLE-08 есть скрытые comments с автором/датой.
3. **Скрытый текст** — SAMPLE-06 (11 runs) требует обработки `w:vanish`.
4. **customXml** — может нести метаданные, не связанные с телом документа.
5. **Вложения** (OLE) — требуется полное удаление embedded part + preview + rel.
