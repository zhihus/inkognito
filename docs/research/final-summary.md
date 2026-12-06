# Финальная сводка исследования образцов DOCX (Inkognito)

Дата: 2026-12-06. Статус: НЕ PASS; часть критериев закрыта, часть — не выполнена.

## 1. Репозиторий и ветка
- Repo: https://github.com/zhihus/inkognito
- Ветка: **Develop** (не main). Проверено: HEAD `e19051f`, feat-ветка соответствует origin/Develop, working tree clean.
- `main` не тронута.

## 2. Анонимизированные ID образцов (внутренние)
| ID | Тип | Размер | Частей | OLE | Примечание |
|----|-----|--------|--------|-----|------------|
| SAMPLE-01 | ТЗ ПРВО.01.04.1-10 | 582 KB | 42 | 0 | |
| SAMPLE-02 | ТЗ ПРВО.01.04.1-47 | 765 KB | 43 | 1 | Word.Document.12 |
| SAMPLE-03 | ТЗ ПРВО.01.04.1-63 | 414 KB | 39 | 1 | Word.Document.12 |
| SAMPLE-04 | ТЗ УСИЗ 02-15/02-21 | 291 KB | 41 | 0 | |
| SAMPLE-05 | ТЗ УСИЗ 02-72 | 134 KB | 30 | 0 | |
| SAMPLE-06 | Приложение к ТЗ 01 | 348 KB | 20 | 1 | Excel.Sheet.12 + 11 hidden runs |
| SAMPLE-07 | Приложение к ТЗ 47 | 330 KB | 29 | 1 | Word.Document.12 |
| SAMPLE-08 | Приложение к ТЗ 63 | 7 950 KB | 34 | 2 | 2× Word.Document.12 + comments |
| SAMPLE-09 | Приложение УСИЗ | 288 KB | 34 | 1 | Package / oleObject1.bin |

## 3. Типы вложенных объектов (реальная статистика)
- Word.Document.12 — 4 образца (5 вложений).
- Excel.Sheet.12 — 1 образец (1 вложение).
- Package (OLE Compound) — 1 образец (1 вложение).
- Preview-картинки: `image1.emf`, `image2.emf`, `image4.emf` (только для OLE; другие
  media — inline DrawingML images).

## 4. Результаты прототипов attachment replacement (scratch, не production)
- SAMPLE-02: OK, 1 placeholder run, image1.emf + Microsoft_Word_Document.docx удалены.
- SAMPLE-03: OK, 1 placeholder, аналогично.
- SAMPLE-06: OK, 1 placeholder, image4.emf + XLSX удалены.
- SAMPLE-07: OK, 1 placeholder, image1.emf + DOCX удалены.
- SAMPLE-08: OK, 2 placeholder runs, 2×DOCX + 2×emf удалены.
- SAMPLE-09: OK, 1 placeholder, oleObject1.bin + image2.emf удалены.
- Все 6 прототипов прошли проверку: ZIP валидный, XML парсится, dangling rIds нет,
  embeddings/media-preview удалены, [Content_Types].xml корректно ссылается на
  существующие части.
- Проверка в MS Word: **не выполнена** (нет инструмента Word). Структурная
  проверка ≠ проверка в Word.

## 5. OOXML-покрытие
- Тело документа: есть, все 9 образцов.
- Headers/footers: есть в 8/9; SAMPLE-06 — нет.
- Footnotes/endnotes: есть в 8/9; SAMPLE-06 — нет.
- Hidden runs (w:vanish): SAMPLE-06 (11).
- Comments: SAMPLE-08 (2 ranges, 5 runs, author/date).
- Fields: fldSimple + instrText в 8/9.
- customXml + webSettings: 9/9.
- docProps (core/app/custom): есть; персональные данные + lastPrinted — нужно удаление.
- Inline images: 9/9; VML OLE preview shapes: 6/9.
- Трекинг изменений/внешние ссылки/sdt/track changes: **отсутствуют**.

## 6. Категории конфиденциальных данных
- ФИО (Natasha/Slovnet): multiword-spans 2–50 на образец (ТЗ 7–38, Приложения 4–50);
  total 116–828; single-word spans 125–778 — over-detection, требует human review.
- Phone (regex): 1–2 на образец; 8/9 образцов + 2 на SAMPLE-06.
- Email (regex): 1 на большинство образцов (8/9); SAMPLE-06: 0.
- Адреса: **не обнаружены** автоматически; детектора/порогов нет.
- Company/Application (app.xml), author/lastModifiedBy (core.xml), customXml:
  содержат персональное/корпоративное — должны быть зачищены.

## 7. Golden set и quality criteria
- Golden set: **не завершён**. План готов (human-verified labels TRUTH/FP/FN),
  автоматические значения — preliminary только.
- Пороги (Precision ≥ 0.95, Recall ≥ 0.90 для EMAIL/PHONE; ≥ 0.80/0.70 для ФИО)
  — preliminary, без валидации.
- Recall — приоритет, т.к. риск утечки персональных данных критичен.

## 8. Неподдерживаемые типы (UNVERIFIED)
- Адреса (нет детектора).
- Скрытые runs / comments / customXml — не проверены в прототипе (не удалены).
- Свойства docProps — не обрабатываются прототипом.
- В Word — не проверено.

## 9. Контрарые ситуации и блокеры
- Нет golden set → MVP не может быть PASS.
- Нет проверки в Word.
- Прототип attachment replacement не сохраняет геометрию.
- Скрытый текст / comments / docProps / customXml — не зачищены в прототипе.
- Только 9 образцов — недостаточно для статистически значимых порогов.

## 10. Что должно остаться после закрытия блокеров
1. Human review golden set.
2. Настройка детектора ADDRESS.
3. Прототип с сохранением геометрии (w:object + v:shape + w:dxaOrig).
4. Зачистка comments/hidden/customXml/docProps.
5. Проверка в Microsoft Word.
6. Формализация quality gate (Precision/Recall/F1 по каждому category).

## 11. Артефакты
- docs/research/docx-sample-inventory.md
- docs/research/attachment-replacement-report.md
- docs/research/ooxml-coverage-report.md
- docs/research/detection-categories.md
- docs/research/golden-set-plan.md
- docs/research/quality-criteria.md
- docs/research/blockers.md
- docs/research/final-summary.md (этот файл)

## 12. Отсутствующие шаги (не выполнено этим исследованием)
- OpenSpec — не создаётся, согласно задаче.
- Production implementation — не начата.
- Полный запуск anonymizer на всех 9 образцах — не выполнен.
