# Архитектура

## Обработка конспекта — CR-1

[Запрос #13](https://github.com/dmice9/Autonotes/issues/13) · [Решение и критерии](02-validation.md#cr-1-точность-краткого-содержания-лекции) · FR-4 / US-4.

![Обработка и получение результата](diagrams/lab5-summary-flow.png)

[Исходник PlantUML](diagrams/lab5-summary-flow.puml). Оранжевым выделены изменяемые участки. Отдельная Ollama получает изображения для OCR и текст для summary; тексты и состояние сохраняет backend. Результат возвращается через очередь, frontend получает его обычным GET с проверкой владельца.

| Узел схемы | Реальный файл / функция | Изменение в CR-1 |
|---|---|---|
| Создание и чтение | [NoteController](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/api/controller/NoteController.java), [NoteService](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/impl/service/NoteService.java) | HTTP-схема прежняя: создание `201`, получение своей записи `200`, чужой `404`. |
| Хранение | `LectureNote`, `NoteImage`, `OutboxEvent`; PostgreSQL и MinIO | Таблицы и файлы не мигрируют. |
| Доставка задания | [consumer.py](../ml/messaging/consumer.py) → `NoteProcessor.process` | Формат входного события прежний. |
| OCR | [note_processor.py](../ml/pipeline/note_processor.py): `_recognize_text_with_fallbacks` | Алгоритм распознавания прежний; повторяем регрессию. |
| Summary | [prompts.py](../ml/pipeline/prompts.py), `NoteProcessor._summarize` | Сохраняем язык и термины, максимум два вызова. Непригодный ответ после повтора вызывает ошибку. |
| Клиент модели | [OllamaClient.chat_text](../ml/llm/ollama_client.py) | Та же модель, `temperature=0.0`, прежний таймаут. Ошибки передаются вызывающему коду. |
| Результат ML | `NoteProcessor.process`, [NoteResultDto](../ml/schemas/events.py) | `COMPLETED` только после пригодного результата; исключение summary даёт `FAILED`, `errorMessage`, без успешных текстов. Поля события не добавляются. |
| Сохранение результата | `NoteService.processCompletion` | Уже обрабатывает `FAILED`; новый [интеграционный тест](../backend/src/test/java/ru/mtuci/autonotesbackend/modules/notes/impl/service/NoteResultIntegrationTest.java) проверяет очередь и состояние БД. |
| Показ пользователю | [useNoteDetail](../frontend/src/features/note-detail/model/useNoteDetail.js), [NoteDetailView](../frontend/src/widgets/note-detail/NoteDetailView.js) | Существующий polling до конечного статуса и блок ошибки. |

`FAILED` — состояние обработки, а не HTTP-ошибка чтения. Backend хранит сообщение в `summaryText` с префиксом `Processing failed:`, frontend убирает префикс при показе. Частичный OCR при ошибке не сохраняем; новых состояний и механизма повторного запуска в CR нет.

Схема соответствует выбранному способу A. Базовые модели ЛР2 остаются в [спецификации](01-requirements.md#4-модели-системы), обзор проекта — в [паспорте](00-project.md), исходные LikeC4-модели — в [architecture](../architecture/).

Экспорт: `java -jar <plantuml.jar> -charset UTF-8 -tpng docs/diagrams/lab5-summary-flow.puml`. Используется Smetana, отдельный Graphviz не нужен.
