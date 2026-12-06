# Autonotes

Autonotes создаёт конспекты из фотографий лекционных материалов: сохраняет изображения, распознаёт текст и формирует краткое содержание через Ollama. Это собственный проект команды БПИ2304; командная копия технически является форком IWKMS99/Autonotes.

Материалы ЛР1–ЛР5 включены в `main`. ЛР6: [запуск](#запуск), [приёмка](docs/04-testing.md#лр6-приёмка-выпуска), [развёртывание](docs/05-deployment.md). Окончательный тег `lab-6` создаётся после проверки коммита слияния.

## Документация

- [Паспорт, команда, структура, карта функций, практики и план](docs/00-project.md).
- [Требования, сценарии и модели системы — ЛР2](docs/01-requirements.md).
- [Контракт получения конспекта — ЛР3](docs/interface-contract.md).
- [Изменение суммаризации — ЛР5](docs/02-validation.md), [архитектура](docs/03-architecture.md) и [тестирование](docs/04-testing.md).
- [Протокол проверок](docs/lab-1-verification.md) и [порядок сдачи](docs/lab-1-submission.md).
- [ML-сервис](ml/docs/ML_SERVICE.md), [существующие LikeC4-модели](architecture/README.md), [контракт логирования](docs/logging-contract.md).
- [История изменений](CHANGELOG.md).

## Устройство приложения

React SPA → Nginx → Spring Boot API. PostgreSQL хранит пользователей, конспекты и Outbox; MinIO — фотографии. RabbitMQ передаёт задания Python worker, который вызывает отдельно развёрнутую Ollama и возвращает результат. Frontend опрашивает состояние конспекта. Дополнительно предусмотрены метрики, трассировки, логи и кластерный режим.

Код и тесты находятся в компонентах `backend`, `frontend` и `ml`. Корневые `src/` и `tests/` содержат навигацию и общий тестовый материал. Размещение согласуем с преподавателем.

## Запуск

Для выпуска нужны Git и Docker Desktop с Linux-контейнерами и Compose 2.30+. Java, Node.js, Python и отдельная установка Ollama не требуются. Проверяемая среда: Windows 11, 32 ГиБ RAM, RTX 5070 12 ГиБ. Для GPU нужен настроенный доступ NVIDIA из Docker/WSL2.

### Подготовка

Из нового клона:

```powershell
git clone https://github.com/dmice9/Autonotes.git
cd Autonotes
# До слияния ЛР6: git switch lab-6
Copy-Item .env.example .env
```

CPU используется по умолчанию (`OLLAMA_SERVICE=ollama`). Для вашего NVIDIA GPU добавьте в `.env`:

```dotenv
COMPOSE_PROFILES=gpu
OLLAMA_SERVICE=ollama-gpu
```

Ollama запускается внутри Compose. Первый запуск скачивает `qwen2.5vl:3b` (около 3,2 ГБ) в Docker volume; повторный использует сохранённые веса. Старый контейнер `autonotes-lab1-ollama` для выпуска не нужен. CPU медленнее; ограничение 600 секунд из NFR-4 относится к указанной GPU-среде после подготовки модели.

Тестовые отчёты по умолчанию сохраняются в `%TEMP%\autonotes-lab6-contract` на Windows и `/tmp/autonotes-lab6-contract` на Linux. Другой внешний каталог задаётся через `TEST_REPORT_DIR` в `.env`. Не публикуйте рабочий `.env` и токены.

### Сначала тесты

```powershell
docker compose config --quiet
docker compose run --build --rm -T tests
```

Ожидается `T-1/T-2: 2 tests passed.` и код завершения 0. Команда заканчивается сама, запускается повторно той же строкой и не поднимает базу или модель. Это два теста контракта из ЛР4; полные backend-, ML- и frontend-проверки остаются в CI. JUnit находится в `junit`, HTML — в `html` внутри каталога отчётов.

### Затем приложение

```powershell
docker compose up --build app
```

Дождитесь сообщения `Model ready: qwen2.5vl:3b` от `model-init` и готовности `app`. Откройте **http://localhost:3000**. Команда остаётся работать в терминале; дополнительные команды выполняются во втором терминале в том же каталоге.

Проверьте обычный сценарий: зарегистрируйтесь, создайте конспект с файлом `tests/fixtures/lecture.png`, дождитесь результата и повторно откройте его из списка. Полная таблица приёмки — в [протоколе ЛР6](docs/04-testing.md#лр6-приёмка-выпуска).

Для фонового запуска допустимо `docker compose up --build -d --wait --wait-timeout 1800 app`. Скачивание весов и запуск контейнеров не входят во время обработки заметки.

### Проверка сценариев через API

При работающем приложении:

```powershell
$env:RELEASE_SHA = git rev-parse HEAD
docker compose run --build --rm -T verify
```

Проверяются FR-1–FR-7 на отдельных технических аккаунтах, включая реальные OCR/summary. Итоги сохраняются во внешнем каталоге `%TEMP%\autonotes-lab6-release` (Linux: `/tmp/autonotes-lab6-release`), меняется через `RELEASE_REPORT_DIR`. Файл `acceptance.json` не содержит паролей; `private-state.json` содержит только данные технического аккаунта для проверки перезапуска, его не публикуют. Смысл summary нужно отдельно сверить с `lecture.txt`.

### Остановка и диагностика

```powershell
docker compose ps
docker compose logs --tail 100 backend-1 ml model-init
docker compose down
```

Остановка без удаления volumes сохраняет учётные записи, заметки, изображения и веса модели. После запуска той же конфигурацией данные остаются доступны. Подробности, проверка сохранности и подготовка демонстрации — в [инструкции развёртывания](docs/05-deployment.md).

Приложение: http://localhost:3000 · API: http://localhost:8090 · Swagger: http://localhost:8090/swagger-ui.html · MinIO: http://localhost:9001 · RabbitMQ: http://localhost:15672.

Дополнительный мониторинг сохранён в профиле `observability`, несколько backend — в `cluster`. Для обычного выпуска эти профили не нужны. При GPU и мониторинге перечисляются оба профиля: `COMPOSE_PROFILES=gpu,observability`. Старые параметры внешней Ollama относятся только к отдельной разработке Python, не к выпускному Compose.

## Статус требований

Полные формулировки и критерии — в [спецификации версии 1.2](docs/01-requirements.md). Обязательные FR проверены в кандидате ЛР6; [фактические результаты](docs/04-testing.md#лр6-приёмка-выпуска). После слияния повторяем проверку итогового SHA.

| ID | Краткая формулировка | Приоритет | Состояние |
|---|---|---|---|
| FR-1 | Регистрация | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-2 | Вход | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-3 | Создание конспекта из изображений | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-4 | OCR и краткое содержание | Обязательно в этом семестре | Реализовано; проверено в ЛР6 на контрольных данных |
| FR-5 | Список своих конспектов | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-6 | Просмотр своего конспекта | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-7 | Удаление своего конспекта | Обязательно в этом семестре | Реализовано; проверено в ЛР6 |
| FR-8 | Профиль | Желательно | Уже есть |
| FR-9 | Восстановление удалённого конспекта | Потом | Нужно сделать |

## Инженерные проверки

### Суммаризация — ЛР5

При настроенном Python-окружении с зависимостями из `ml/requirements.txt`, из корня:

```powershell
python -m pytest ml/tests -q
```

Для настоящей модели и запущенного приложения:

```powershell
$env:NO_PROXY = 'localhost,127.0.0.1'
python scripts/check-summary.py e2e --report "$env:TEMP\autonotes-lab5-e2e.json"
python scripts/check-summary.py texts --report "$env:TEMP\autonotes-lab5-texts.json"
```

Если используется готовая `.venv`, вместо `python` — `.\.venv\Scripts\python.exe`. Первый запуск создаёт три технических конспекта через API; второй проверяет только стадию summary на двух текстах, по три раза. Отчёты сохраняют реальные ответы без токенов. Смысл проверяется по `lecture.txt` и `expectedFacts` в `tests/fixtures/summary-cases.json`; успешный выход скрипта подтверждает только автоматические проверки. Проверка сбоя и команды backend — в [протоколе](docs/04-testing.md#лр5-проверка-cr-1).

### Быстрые тесты контракта — ЛР4

Нужен JDK 24 (`java -version`); Gradle и зависимости скачивает Wrapper. Docker, Ollama и работающие сервисы для этого набора не нужны.

Если используется portable JDK на этом ПК, перед запуском в текущем PowerShell:

```powershell
$env:JAVA_HOME = Join-Path $env:LOCALAPPDATA 'AutonotesTools\jdk-24.0.2+12'
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
java -version
```

Путь предполагает предварительно распакованный Temurin 24.0.2+12; для другого установленного JDK 24 укажите его каталог. Системные переменные менять не требуется.

Из каталога `backend`:

```powershell
.\gradlew.bat test --tests "*NoteReadContractTest" --rerun-tasks --no-daemon
.\gradlew.bat spotlessCheck --no-daemon
```

Если путь проекта на Windows содержит кириллицу, используйте [команды с внешним каталогом сборки](docs/04-testing.md#windows-и-кириллица-в-пути): иначе Gradle 8.14.3 может не найти классы тестов.

На Linux: `./gradlew` вместо `.\gradlew.bat`. Результат — два успешных теста T-1/T-2 и проверка форматирования. Обычный HTML-отчёт находится в `backend/build/reports/tests/test/index.html`; при `buildOutputDir` — внутри выбранного каталога. [Данные и границы проверок](docs/04-testing.md).

### Полные проверки компонентов

В подготовленной среде соответствующего компонента:

- Backend: предварительно собрать MinIO по `infrastructure/minio/README.md`; затем `cd backend` и `./gradlew build` (Windows: `gradlew.bat build`); интеграционные тесты требуют Docker.
- Frontend: `cd frontend`, `npm ci`, `npm test -- --watchAll=false`, `npm run build`.
- ML: `python -m pip install -r ml/requirements.txt`, `python -m pytest ml/tests -q`.

GitHub Actions запускает существующие проверки. Unit-тесты ML используют mock модели; они не заменяют E2E с реальной Ollama. Фактические результаты CI должны проверяться в конкретном PR.

## Git и синхронизация исходного репозитория

Основная ветка — `main`. Каждая лабораторная выполняется в `lab-N`, включается через PR и после завершения получает тег `lab-N`. Каждый участник использует собственную авторизацию и автора коммитов. Итоговые согласования преподавателя остаются в product.

`origin` — `https://github.com/dmice9/Autonotes.git`; `upstream` — `https://github.com/IWKMS99/Autonotes.git`. Для получения изменений исходного проекта:

```powershell
git remote add upstream https://github.com/IWKMS99/Autonotes.git
git fetch upstream
git switch -c sync-upstream origin/main
git merge upstream/master
```

Remote добавляется один раз. После слияния разрешить конфликты, выполнить проверки и открыть PR в main. Исходная ветка upstream называется master.

## Дополнительные возможности

Исходный Compose содержит кластерный профиль из трёх backend и конфигурации Nginx/Prometheus; это дополнительный режим вне основного сценария ЛР № 1. LikeC4: в `architecture/` выполнить `npm ci` и `npm start`. Эти действия не входят в четыре команды запуска приложения.

## Лицензия

Лицензию пока не выбрали. Вопрос записан в [#2](https://github.com/dmice9/Autonotes/issues/2), обсудим его на занятии.
