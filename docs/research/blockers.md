# Блокеры и ограничения (Inkognito)

Дата: 2026-12-06. Что мешает пройти 9 критериев MVP целиком.

## Открытые блокеры

### 1. Golden set не завершён (критический)
- Нет human-verified разметки ни в одном из 9 образцов.
- Требуется участия человека: 2–3 ч per sample.
- Последствие: Recall/Precision невозможно вычислить → нет валидных порогов →
  MVP не может быть объявлена PASS.

### 2. Нет проверенного автоматического детектора ADDRESS
- В 9 образцах не было явно структурированных адресов.
- Нет regex/Natasha покрытия категории «адрес».
- Последствие: MVP не может считаться PAСе для адреса.

### 3. Проверка в Microsoft Word не выполнена
- Нет доступа к MS Word в среде.
- Проверка структуры (ZIP/XML/rels) — НЕ равносильна проверке в Word.
- Последствие: все прототипы attachment replacement — «structural-OK,
  Word-unverified».

### 4. Прототип attachment replacement не сохраняет геометрию
- Прототип вставляет текстовую заглушку без VML-обёртки и без w:dxaOrig/dyaOrig.
- Последствие: внешний вид документа визуально может отличаться от оригинала.
- Решение: в production-коде восстановить w:object, заменив внутренние части
  (v:shape + o:OLEObject) на placeholder с сохранением геометрии.

### 5. Комментарии (SAMPLE-08) — не зачищены в прототипе
- Прототип не удаляет comments.xml + people.xml + commentsExtended/Ids/Extensible
  и не очищает author/date.
- Последствие: экспериментальные документы могут содержать author/date comments.

### 6. Скрытые runs (SAMPLE-06, 11 w:vanish) — не зачищены
- Прототип не обрабатывает w:vanish.
- Последствие: hidden runs (содержание) не обезличены.

### 7. Свойства документа (docProps) — не зачищены
- core.xml: creator, lastModifiedBy, title, lastPrinted, keywords/subject/
  description, created/modified — персональные данные.
- app.xml: Application, Company, TitlesOfParts — company data.
- custom.xml: property elements.
- Прототип не трогает docProps.

### 8. customXml — не проанализирован 1:1
- Не расшифровано полное содержание customXml (есть примечания).
- Последствие: риск утечки в customXml.

### 9. Нет проверенной валидации Trusted/деактивированного документа
- Никакая автоматическая валидация OOXML не заменит ручную проверку в Word.

## Частичные решения (зафиксированы как хорошее)

- 6/9 образцов содержат OLE — все 7 вложений протестированы в prototype;
  удаление embeddings + preview + rels даёт валидный ZIP с no dangling refs.
- 9/9 образцов структурно валидны; все XML парсятся.
- Все 9 образцов без внешних hyperlinks, без track changes, без sdt.

## Примечание об MVP

Нет валидных thresholds и нет golden set → MVP по критерию "PASS" не может
быть объявлена.
