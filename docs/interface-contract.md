# Контракт получения конспекта

## Операция и сценарий

`GET /api/v1/notes/{id}` возвращает подробные данные своего конспекта. Операцию вызывает frontend при открытии страницы `/notes/{id}`; её можно вызвать и другим HTTP-клиентом.

Связь с ЛР2: [FR-6 — просмотр конспекта](01-requirements.md#функциональные-требования), [US-6 — открытие своей записи](01-requirements.md#us-6-просмотр-конспекта--fr-6), [NFR-2 — ограничение доступа](01-requirements.md#ограничения). Требования подготовлены в [PR #9](https://github.com/dmice9/Autonotes/pull/9), который должен войти в `main` перед завершением ЛР3.

Реализация:

- [NoteController.getNoteById](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/api/controller/NoteController.java) принимает запрос и текущего пользователя.
- [NoteFacadeImpl.getNoteById](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/impl/NoteFacadeImpl.java) получает запись и преобразует её в DTO.
- [NoteService.findByIdAndUserId](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/impl/service/NoteService.java) ищет запись по ID и владельцу; при отсутствии выбрасывает `ResourceNotFoundException`.
- [NoteDetailDto](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/api/dto/NoteDetailDto.java) и [NoteImageDto](../backend/src/main/java/ru/mtuci/autonotesbackend/modules/notes/api/dto/NoteImageDto.java) задают успешный ответ.
- [GlobalExceptionHandler](../backend/src/main/java/ru/mtuci/autonotesbackend/exception/GlobalExceptionHandler.java) формирует выбранную ошибку через [ErrorResponseDto](../backend/src/main/java/ru/mtuci/autonotesbackend/exception/dto/ErrorResponseDto.java).

## Как вызвать

Для локальной конфигурации из README базовый адрес — `http://localhost:8090`. Приложение должно быть запущено, пользователь — авторизован. Для успешного вызова нужен ID собственного неудалённого конспекта.

```http
GET /api/v1/notes/7 HTTP/1.1
Host: localhost:8090
Authorization: Bearer <токен владельца>
Accept: application/json
```

| Вход | Где передаётся | Тип и допустимое значение | Обязательность |
|---|---|---|---|
| `id` | Путь | Целочисленный ID из ответа создания или списка; тип backend — `Long`, пример `7` | Обязателен |
| `Authorization` | Заголовок | `Bearer <действительный JWT>` текущего пользователя | Обязателен |
| `Accept` | Заголовок | В примерах `application/json` | Рекомендуется |

Тела и query-параметров нет. `userId` не передаётся: backend берёт текущего пользователя из авторизации. GET возвращает состояние записи и не ставит её на повторную обработку.

## Успешный ответ

HTTP `200`, `Content-Type: application/json`.

| Поле | Тип в JSON | Значение |
|---|---|---|
| `id` | Целое число | ID конспекта |
| `userId` | Целое число | ID владельца |
| `title` | Строка | Название |
| `images` | Массив объектов | Метаданные изображений в порядке `orderIndex` |
| `status` | Строка | `PROCESSING`, `COMPLETED` или `FAILED` |
| `recognizedText` | Строка или `null` | Результат OCR; может отсутствовать до завершения обработки или при сбое |
| `summaryText` | Строка или `null` | Краткое содержание; при `FAILED` текущая реализация записывает сюда описание сбоя |
| `createdAt` | Строка даты и времени со смещением | Время создания; UTC может записываться с `Z` |
| `updatedAt` | Строка даты и времени со смещением | Время последнего изменения |

Элемент `images`:

| Поле | Тип | Значение |
|---|---|---|
| `id` | Целое число | ID изображения |
| `originalFileName` | Строка | Исходное имя файла |
| `orderIndex` | Целое число | Порядок изображения, начиная с нуля |
| `fileSizeBytes` | Целое число | Размер файла в байтах |

Содержимое файла и URL загрузки в этом DTO не возвращаются.

`200` означает успешное получение данных. Завершение обработки определяется отдельно: `PROCESSING` — выполняется, `COMPLETED` — завершена, `FAILED` — произошёл сбой. При `PROCESSING` оба текста могут быть `null`; повторный GET может показать уже обновлённое состояние.

## Характерная ошибка

Авторизованный пользователь запрашивает существующий конспект другого владельца. Ответ — HTTP `404`, `Content-Type: application/json`. Данные чужого конспекта не возвращаются. Отсутствующая или мягко удалённая запись даёт ту же ошибку.

| Поле | Тип | Значение |
|---|---|---|
| `status` | Целое число | `404` |
| `message` | Строка | `Note not found with id: <id>` |
| `timestamp` | Строка даты и времени | Момент ответа, формат `yyyy-MM-dd'T'HH:mm:ss.SSSXXX` |

Для этой проверки нужен действительный токен **другого** пользователя. Без токена запрос отклоняется раньше с HTTP `401`; это другая ситуация, не проверка владения.

## Пример 1. Свой конспект

Фактические данные локальной проверки 03.12.2026: владелец `lab3_owner_feb116f73f`, его ID `7`, конспект № `7`, название `Lab 3 API contract`, файл `lecture.png` размером 51 725 байт.

В PowerShell переменные `$baseUrl`, `$noteId` и `$ownerToken` подготавливаются в последнем разделе. Используется `curl.exe`, чтобы избежать встроенного псевдонима `curl` в Windows PowerShell.

```powershell
curl.exe -i "$baseUrl/api/v1/notes/$noteId" `
  -H "Authorization: Bearer $ownerToken" `
  -H "Accept: application/json"
```

Ожидается HTTP `200`. Для указанной записи после завершения обработки получен JSON:

```json
{
  "id": 7,
  "userId": 7,
  "title": "Lab 3 API contract",
  "images": [
    {
      "id": 7,
      "originalFileName": "lecture.png",
      "orderIndex": 0,
      "fileSizeBytes": 51725
    }
  ],
  "status": "COMPLETED",
  "recognizedText": "## DATABASE TRANSACTIONS\n\nA transaction groups several database operations.\n\nAtomicity means all operations succeed or none do.\n\nConsistency preserves the rules of the database.\n\nIsolation separates concurrent transactions.\n\nDurability keeps committed changes after restart.\n\nCOMMIT saves changes. ROLLBACK cancels changes.",
  "summaryText": "### Ключевые идеи\n\n- **Транзакции**: Группируют несколько операций базы данных.\n- **Атомичность**: Все операции успешны или ни одна не.\n- **Синхронизация**: Сохраняет правила базы данных.\n- **Изоляция**: Разделяет одновременные транзакции.\n- **Дисперсность**: Сохраняет выполненные изменения после перезапуска.\n- **COMMIT**: Сохраняет изменения.\n- **ROLLBACK**: Отменяет изменения.\n\n### Выводы\n\nТранзакции включают в себя атомичность, синхронизацию, изоляцию, дисперсность, COMMIT и ROLLBACK.",
  "createdAt": "2026-12-03T16:39:47.955948Z",
  "updatedAt": "2026-12-03T16:39:54.253106Z"
}
```

Это пример фактического ответа, а не эталон качества summary: неверные термины «Синхронизация» и «Дисперсность» учтены в [#7](https://github.com/dmice9/Autonotes/issues/7). При повторении ID, даты и сгенерированный текст могут отличаться. Проверяем код `200`, совпадение ID и владельца, название, изображения и описанные типы полей; качество обработки проверяется отдельно по FR-4.

## Пример 2. Чужой конспект

Пользователь `lab3_other_a8c7f1381c` запрашивает тот же конспект № `7` со своим токеном:

```powershell
curl.exe -i "$baseUrl/api/v1/notes/$noteId" `
  -H "Authorization: Bearer $otherToken" `
  -H "Accept: application/json"
```

Ожидается HTTP `404` и JSON ошибки. В локальной проверке получено:

```json
{
  "status": 404,
  "message": "Note not found with id: 7",
  "timestamp": "2026-12-03T16:39:48.077Z"
}
```

`message` содержит запрошенный ID, `timestamp` меняется при каждом вызове. Название, изображения и тексты конспекта отсутствуют. После этого владелец по-прежнему получает запись с `200`.

## Как повторить примеры

1. Запустить приложение по [README](../README.md#запуск). Следующие команды выполнять из корня репозитория в PowerShell 5.1 или 7; нужен `curl.exe`.
2. Создать два технических аккаунта и получить токены. Имена и пароли генерируются, поэтому повторный запуск не зависит от записей примера. Токены остаются в переменных текущего терминала.

```powershell
$baseUrl = 'http://localhost:8090'
function New-Lab3Account([string]$role) {
  $name = 'lab3_' + $role + '_' + [guid]::NewGuid().ToString('N').Substring(0, 10)
  $password = [guid]::NewGuid().ToString('N') + '!Aa9'
  $registration = @{ username = $name; email = "$name@example.test"; password = $password }
  $null = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/v1/auth/register" `
    -ContentType 'application/json' -Body ($registration | ConvertTo-Json -Compress)
  $login = @{ username = $name; password = $password } | ConvertTo-Json -Compress
  Invoke-RestMethod -Method Post -Uri "$baseUrl/api/v1/auth/login" `
    -ContentType 'application/json' -Body $login
}
$ownerToken = (New-Lab3Account 'owner').token
$otherToken = (New-Lab3Account 'other').token
```

3. Создать конспект владельца на общем тестовом изображении. Подготовка завершённого примера требует готовой Ollama и модели; сам GET модель не вызывает.

```powershell
$createdJson = curl.exe --fail-with-body --silent --show-error `
  "$baseUrl/api/v1/notes" `
  -H "Authorization: Bearer $ownerToken" `
  -F 'title=Lab 3 API contract' `
  -F 'files=@tests/fixtures/lecture.png;type=image/png'
if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать тестовый конспект' }
$noteId = ($createdJson | ConvertFrom-Json).id
```

4. Для сравнения с завершённым примером дождаться обработки:

```powershell
$watch = [Diagnostics.Stopwatch]::StartNew()
do {
  $detail = Invoke-RestMethod -Uri "$baseUrl/api/v1/notes/$noteId" `
    -Headers @{ Authorization = "Bearer $ownerToken" }
  if ($detail.status -eq 'COMPLETED') { break }
  if ($detail.status -eq 'FAILED') { throw $detail.summaryText }
  Start-Sleep -Seconds 3
} while ($watch.Elapsed.TotalSeconds -lt 600)
if ($detail.status -ne 'COMPLETED') { throw 'Обработка не завершилась за 600 секунд' }
```

5. Выполнить команды примеров 1 и 2. В обоих используется один `$noteId`, меняется только токен. Номера из сохранённого JSON подставлять в новую базу не нужно.

Проверено 03.12.2026 на Windows 11: свой конспект — `200`, чужой — `404`, без токена — `401`. Начальный ответ `PROCESSING` содержал `null` в обоих текстовых полях; после обработки получены `COMPLETED` и тексты. Результат не подменяет приёмку качества модели.

Примеры создают два технических аккаунта и один конспект. Запись можно оставить до ревью, затем удалить токеном владельца через обычное действие приложения. Существующие пользовательские данные не затрагиваются.
