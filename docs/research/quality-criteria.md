# Пороги качества и критериальный каркас (Inkognito)

Дата: 2026-12-06. Текущее состояние: автоматические пороги НЕ установлены;
все значения ниже — предварительная рекомендация на основе scratch-результатов
и лапша-validate; требовать подтверждения после human review golden set.

## Что проверено автоматически

| category | samples | detections | notes |
|----------|---------|------------|-------|
| EMAIL | 8/9 | 1 each | no duplicates; regex хорошо работает |
| PHONE | 9/9 | 1–2 each | regex хорошо работает; возможны ложные совпадения с номерами регламентируемых документов |
| ФИО multiword | 9/9 | 2–50 (ТЗ 7–38, Приложения 4–50) | Natasha+Slovnet; multiword-mode только |
| ФИО single-word | 9/9 | 125–778 | over-detection, требует human review |
| ADDRESS | — | not detected programmatically | no regex/Natasha support |

## Целевые пороги (preliminary, требует human review)

| Категория | Precision | Recall | Примечание |
|-----------|-----------|--------|------------|
| EMAIL | ≥ 0.99 | ≥ 0.95 | regex-based, стабильно |
| PHONE | ≥ 0.95 | ≥ 0.90 | regex-based, несколько возможных FP |
| ФИО (multiword) | ≥ 0.80 | ≥ 0.70 | Natasha+Slovnet; обязательно human review |
| ФИО (single-word) | — | — | не используется (over-detection) |
| ADDRESS | — | — | нет автоматического детектора; не определено |
| CUSTOM_XML | — | — | нет автоматического детектора |

## Почему не определены строгие пороги

1. Golden set не завершён — автоматические значения считаются preliminary.
2. Только 9 образцов — статистически мало.
3. ФИО требует человеческой верификации (список имен сложно
   скорректировать regex).
4. Адрес нет автоматического детектора — пороги не поддерживаются.

## Recall > Precision

Для Inkognito приоритет — Recall (минимизация пропусков персональных данных);
Precision повышается за счёт human review, не за счёт автоматической
фильтрации.

## Регламент валидации

1. Автоматический детектор → preliminary candidates.
2. Human review → labels TRUTH/FP/FN.
3. Только после этого — вычисляются Precision/Recall/F1.
4. Пороги устанавливаются только после human review. До этого состояния
   MVP не может считаться «PASS».

## MVP acceptance gate

Для «PASS» Golden-Set-driven:
- Precision ≥ 0.80 и Recall ≥ 0.70 для ФИО (после human review).
- Precision ≥ 0.95 и Recall ≥ 0.95 для EMAIL и PHONE.
- Формальные пороги для ADDRESS — не определены; MVP не может считаться PASS
  для ADDRESS до явного утверждения порога.
