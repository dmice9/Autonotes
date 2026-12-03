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
