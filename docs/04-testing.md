# Тестирование

## ЛР4. Получение конспекта

Проверяем `GET /api/v1/notes/{id}` по [контракту ЛР3](interface-contract.md), FR-6 / US-6 и NFR-2 из [требований](01-requirements.md).

| ID | Исходные данные и действие | Ожидаемый результат |
|---|---|---|
| T-1 | Авторизован владелец `7`; запрос конспекта `7` с названием `Lab 3 API contract`, одним `lecture.png` и состоянием `COMPLETED`. | `200`, правильные ID, название, тексты, даты и метаданные изображения. |
| T-2 | Авторизован другой пользователь `8`; запрос того же конспекта `7`. | `404`, `status: 404`, сообщение `Note not found with id: 7` и временная метка; содержимое конспекта отсутствует. |

Оба случая находятся в [NoteReadContractTest](../backend/src/test/java/ru/mtuci/autonotesbackend/modules/notes/api/controller/NoteReadContractTest.java). Используются реальные контроллер, фасад, сервис, mapper и обработчик ошибки. Репозиторий заменён заглушкой, авторизованный пользователь задан через тестовый SecurityContext, который очищается после каждого теста.

Этот набор проверяет HTTP-контракт и передачу ID текущего пользователя в поиск. Проверка подписи JWT и работа настоящей базы остаются за существующими интеграционными тестами. OCR и качество summary здесь не проверяются.

### Локальный запуск

Нужен JDK 24. Gradle и библиотеки скачиваются Wrapper автоматически. Docker и запущенное приложение для этих двух тестов не требуются. Из каталога `backend`:

```powershell
.\gradlew.bat test --tests "*NoteReadContractTest" --rerun-tasks --no-daemon
.\gradlew.bat spotlessCheck --no-daemon
```

На Linux вместо `.\gradlew.bat` используется `./gradlew`. Ожидаются два успешных теста без пропусков и успешная проверка форматирования. HTML-отчёт: `backend/build/reports/tests/test/index.html`; XML: `backend/build/test-results/test/TEST-ru.mtuci.autonotesbackend.modules.notes.api.controller.NoteReadContractTest.xml`.

### Windows и кириллица в пути

На этом ПК Gradle 8.14.3 компилирует код из папки с кириллицей, но тестовый процесс не находит классы из-за кодировки classpath. Это [известная проблема Gradle](https://github.com/gradle/gradle/issues/30304). Перемещать проект не нужно: параметр `buildOutputDir` позволяет сохранить результаты сборки в каталоге с латинским путём.

После подготовки JDK из README, в каталоге `backend`:

```powershell
$testBuildDir = Join-Path $env:LOCALAPPDATA 'AutonotesTools\lab4-build'
.\gradlew.bat "-PbuildOutputDir=$testBuildDir" test --tests "*NoteReadContractTest" --rerun-tasks --no-daemon
.\gradlew.bat "-PbuildOutputDir=$testBuildDir" spotlessCheck --no-daemon
```

На текущем ПК этот путь содержит только латинские символы. Отчёт открывается по `$testBuildDir\reports\tests\test\index.html`, XML лежит в `$testBuildDir\test-results\test`. Исходники остаются на месте. Без параметра сохраняется обычный `backend/build`; в GitHub Actions используется именно он.

### GitHub Actions

[Workflow](../.github/workflows/interface-contract-ci.yml) запускается при открытии PR в `main`, добавлении коммитов и повторном открытии PR. Он выполняет те же тесты и Spotless, выводит число проверок и сохраняет XML/HTML-отчёты даже при падении теста. Существующий полный CI сохраняется.

В демонстрационном коммите `3e5ed47` T-1 временно ожидал `201` вместо правильного `200`. [Неуспешный прогон](https://github.com/dmice9/Autonotes/actions/runs/47173612349) выполнил два теста: T-1 упал с `Status expected:<201> but was:<200>`, T-2 прошёл. XML и HTML сохранились в артефакте `note-read-contract-tests`.

Правильное ожидание восстановлено отдельным коммитом. Ссылки на оба прогона и результаты проверки находятся в [PR ЛР4 № 12](https://github.com/dmice9/Autonotes/pull/12).

Локально проверено 03.12.2026 на Windows 11 / Temurin 24.0.2+12 с внешним каталогом сборки: два теста прошли без ошибок и пропусков, `spotlessCheck` прошёл. Использованы команды из инструкции выше.

Проверки запуска ЛР1 находятся в [протоколе](lab-1-verification.md). Таблица приёмки всех обязательных требований будет дополнена в ЛР6.

## ЛР5. Проверка CR-1

[Запрос #13](https://github.com/dmice9/Autonotes/issues/13) · [Разбор](02-validation.md) · [Схема](03-architecture.md). Вариант 1А, FR-4 / US-4, NFR-4 / NFR-5. Проверено 04.12.2026.

### Версии и среда

- До изменения: `4b6781b67dd315725f8adf46a6352c2790918d28` — `main` после ЛР4.
- После изменения промпта и обработчика: `6db89c77577a1f7a18a5624c767d3df9f6b6b8fc`. T-8/T-9 выполнены при чистом рабочем дереве; ML-образ пересобран из этой версии.
- Проверка отказа, восстановления и итоговый smoke: `b6fc979ec3cf0f65116d34910833a19c0b00c8f3`. По сравнению с предыдущей версией уточнено только ожидаемое сообщение SDK в скрипте проверки; код приложения тот же.
- Windows 11, 32 ГиБ RAM, RTX 5070 12 ГиБ, Docker 29.9.3 / Compose v5.7.0; Docker доступно 15,45 ГиБ. ML: Python 3.12 в контейнере; локальные проверки — Python 3.13. Backend: Temurin 24.0.2+12.
- Ollama 0.40.17, `qwen2.5vl:3b`, digest `fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1`, `temperature=0.0`, summary включён. Других моделей не добавляли.

[Сохранённые ответы и результаты](evidence/lab-5-summary.json) содержат даты, версии, ID, тексты и время, без паролей и токенов. Файлы временных запусков сохранялись вне репозитория; в evidence включены только результаты проверки.

### Исходное поведение

Три запуска `scripts/smoke.ps1` с одним и тем же [lecture.png](../tests/fixtures/lecture.png) создали заметки №10, 11, 12; время 9,08 / 6,04 / 3,04 с. Все технические проверки прошли, но каждый summary заменял Consistency на «Синхронизация», Durability на «Дисперсность». Сценарий нарушался на шаге 3 US-4: пользователь открывал готовый конспект с неверными определениями. Технический PASS smoke не был подтверждением NFR-5.

В отдельном воспроизведении с заглушкой Ollama OCR вернул читаемый текст, summary — пробелы. Исходный `NoteProcessor.process` вернул `COMPLETED` и строку «Не удалось составить конспект: ошибка суммаризации.». Это регрессия обработки ошибки, не результат реального запуска модели.

Промежуточный промпт `b87a40a` правильно обрабатывал ACID, но для текста о кэше терял цель и последствие, а TCP/UDP копировал целиком. Этот прогон не приняли; ответы сохранены в `intermediate` evidence. После проверки нескольких общих формулировок перенесли задачу после исходного текста и явно потребовали сохранять цели, последствия, условия и отрицания. В коде нет подстановки эталонного ответа или замены отдельных терминов.

### Автоматические тесты

| ID | Исходное состояние и действие | Проверяемый результат | Факт |
|---|---|---|---|
| T-3 | Пригодные OCR и summary → `process` | `COMPLETED`, оба текста, один вызов summary | PASS |
| T-4 | Первый summary пуст, мусор, сообщение ошибки или копия; второй пригоден → `process` | Один повтор, `COMPLETED`, оба вызова с температурой 0 | PASS, 4 случая |
| T-5 | Оба ответа непригодны → `process` | Два вызова, `FAILED`, `errorMessage`, успешных текстов нет | PASS, 5 случаев |
| T-6 | После успешного OCR сервис падает на первом либо втором вызове summary | `FAILED`, исходное сообщение ошибки, дальнейших вызовов нет | PASS, 4 случая |
| T-7 | Настоящая очередь RabbitMQ доставляет `FAILED` для PROCESSING-записи | В PostgreSQL `FAILED`, OCR отсутствует, сообщение сохранено | PASS |

T-3–T-6: [test_note_processor.py](../ml/tests/test_note_processor.py), модель и S3 заменены заглушками. T-7: [NoteResultIntegrationTest](../backend/src/test/java/ru/mtuci/autonotesbackend/modules/notes/impl/service/NoteResultIntegrationTest.java), отдельные контейнеры тестовой БД, MinIO и RabbitMQ. Рабочие данные тест не использует.

Полный набор ML: **34 теста**, без ошибок; прошёл на Windows/Python 3.13 и в контейнере/Python 3.12. Полный `backend build`: **91 тест**, 0 ошибок, 0 пропусков; также прошли Spotless, SpotBugs и JaCoCo с действующим порогом 80%. Включены T-1/T-2 ЛР4, существующие проверки OCR, S3, формул и отключённого summary. Подтверждение последней версии PR — результаты GitHub Actions; количество проверок модели не входит в число unit-тестов.

Команды из корня:

```powershell
.\.venv\Scripts\python.exe -m pytest ml/tests -q
docker compose --project-name autonotes exec -T ml python -m pytest ml/tests -q
```

Backend — из `backend`, с JDK 24. Для Windows с кириллицей в пути после настройки `JAVA_HOME` из README:

```powershell
$testBuildDir = Join-Path $env:LOCALAPPDATA 'AutonotesTools\lab5-build'
.\gradlew.bat "-PbuildOutputDir=$testBuildDir" build --no-daemon
```

При необходимости отдельно T-7 и T-1/T-2: `test --tests "*NoteResultIntegrationTest" --tests "*NoteReadContractTest"`. Docker должен работать; образ `autonotes-minio:RELEASE.2025-09-07T16-13-09Z` собирается командой `docker build -t autonotes-minio:RELEASE.2025-09-07T16-13-09Z infrastructure/minio` из корня. Без проблемы кириллицы параметр `buildOutputDir` не требуется. JUnit/HTML backend лежат в выбранном каталоге сборки.

### Настоящая модель: T-8 / T-9

При запущенном приложении и готовой Ollama из корня:

```powershell
$env:NO_PROXY = 'localhost,127.0.0.1'
.\.venv\Scripts\python.exe scripts/check-summary.py e2e --report "$env:TEMP\autonotes-lab5-e2e.json"
.\.venv\Scripts\python.exe scripts/check-summary.py texts --report "$env:TEMP\autonotes-lab5-texts.json"
```

T-8 проходит обычный путь: регистрация → вход → multipart POST → очередь и ML → GET своей записи. T-9 вызывает настоящий `_summarize` по готовому тексту; OCR и очередь в T-9 не участвуют. Скрипт проверяет структуру результата, но не оценивает смысл автоматически. После запуска нужно прочитать сохранённые тексты и сверить каждое ожидаемое положение.

| ID / набор | Ожидание, заданное до проверки | Фактический результат |
|---|---|---|
| T-8, `lecture.png`, 3 загрузки | ≤600 с; английский summary; четыре верные пары ACID и значения COMMIT/ROLLBACK; не полная копия OCR | №16 / 17 / 18: **4,02 / 2,01 / 2,02 с**, все `COMPLETED`. Все шесть значений сохранены, ошибочного перевода нет, добавленных фактов нет. Повторный GET не меняет данные. |
| T-9, `russian-cache`, 3 вызова | Кэш уменьшает обращения к БД, TTL=60 секунд и удаление по TTL, не заменяет БД, промах → БД → кэш, обновление → сброс во избежание устаревания | Все 3 ответа сохранили 5 ожидаемых положений, русский язык и TTL. **2,80 / 0,67 / 0,66 с**. |
| T-9, `mixed-network`, 3 вызова | TCP: порядок и повтор; UDP: нет гарантии доставки/порядка и автоматического повтора; телеметрия UDP, ≤512 байт, допустима потеря; команды TCP для надёжности | Все 3 ответа сохранили 5 ожидаемых положений, русский язык, TCP/UDP, число 512 и отрицания. **0,72 / 0,69 / 0,68 с**. |

Входы T-9 и список `expectedFacts` зафиксированы в [summary-cases.json](../tests/fixtures/summary-cases.json) до выполнения. T-8 сравнивался с [lecture.txt](../tests/fixtures/lecture.txt). Таймер T-8 начинается после ответа на загрузку; старт контейнеров и загрузка весов не включены, очередь перед серией была пуста. Опрос раз в 2 с ограничивает точность измерения.

Для ACID итоговый summary:

```text
- Atomicity: Ensures all operations succeed or none do.
- Consistency: Maintains database rules.
- Isolation: Separates concurrent transactions.
- Durability: Keeps committed changes after restart.
- COMMIT: Saves changes.
- ROLLBACK: Cancels changes.
```

### Контролируемый отказ и восстановление: T-10

Проверяли при пустых очередях, без чужих заданий обработки. Временный override находился в `%TEMP%`, основной `.env` не менялся. Адрес `127.0.0.1:1` недоступен внутри ML-контейнера.

Результат: загрузка №20 принята с `201`; через **2,01 с** GET вернул `200` и `FAILED`, `recognizedText: null`, `summaryText: "Processing failed: Failed to connect to Ollama. ..."`. Повторный GET подтвердил сохранённое состояние. После восстановления обычного ML заметка №21 получила `COMPLETED` за **2,02 с**. Повторный общий smoke прошёл все **11 проверок**, включая регистрацию, вход, список, чтение своей записи, `401` без токена, `404` чужому пользователю и удаление.

Это проверка недоступности сервиса целиком, до OCR. Сбой именно summary после хорошего OCR изолирован в T-6, сохранение его результата — в T-7. При первом запуске проверочный скрипт ожидал другой префикс сетевой ошибки; приложение уже выдало правильный `FAILED`. В `b6fc979` учли фактический текст SDK и повторили проверку.

Повторять только в свободной локальной среде. Сначала `docker compose --project-name autonotes exec -T rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged` — все счётчики должны быть нулевыми. Затем из корня:

```powershell
$repoRoot = (Get-Location).Path
$override = Join-Path $env:TEMP 'autonotes-lab5-unavailable.yml'
$yaml = "services:`n  ml:`n    environment:`n      OLLAMA_BASE_URL: http://127.0.0.1:1`n      OLLAMA_TIMEOUT_SEC: '5'`n"
[IO.File]::WriteAllText($override, $yaml, [Text.UTF8Encoding]::new($false))
try {
    docker compose --project-directory "$repoRoot" --project-name autonotes -f "$repoRoot\docker-compose.yaml" -f "$override" up -d --no-deps --wait ml
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось подготовить отказ' }
    .\.venv\Scripts\python.exe scripts/check-summary.py failure --runs 1 --report "$env:TEMP\autonotes-lab5-failure.json"
    if ($LASTEXITCODE -ne 0) { throw 'Проверка отказа не прошла' }
} finally {
    docker compose --project-name autonotes up -d --force-recreate --no-deps --wait ml
    if ($LASTEXITCODE -ne 0) { throw 'Нужно восстановить обычный запуск ML' }
}
.\.venv\Scripts\python.exe scripts/check-summary.py e2e --runs 1 --report "$env:TEMP\autonotes-lab5-recovery.json"
```

Новые заметки создаются только в технических аккаунтах. Их ID берутся из отчёта, рабочие пользовательские записи не меняются. Тексты и схема HTTP проверены через API; показ `FAILED` обеспечивают существующие `NoteDetailView` и `useNoteDetail`, см. [связь с кодом](03-architecture.md). Отдельную ручную проверку браузера этот протокол не заявляет.

### Вывод и ограничения

CR-1 выполнен на согласованном наборе: FR-4 / US-4 завершается корректным результатом либо сохранённой ошибкой. NFR-4 / NFR-5 прошли на указанной среде и файле. Формат HTTP и событий не менялся; реальный повторный запрос чужой заметки №16 дал `404` без содержимого. Новый пример ответа включён в [контракт](interface-contract.md).

Короткие русские тексты модель сокращает слабо, иногда сохраняет исходные формулировки в тезисах. Семантическую правильность фильтр в приложении не доказывает: он отклоняет только очевидно негодный текст. Три повтора на конечном наборе не гарантируют качество на других лекциях, длинных материалах и плохих фото. Полная приёмка всех обязательных FR и запуск из чистого клона остаются задачей ЛР6.
