# DBSM Buildings Viewer

Одностраничное веб-приложение для отображения нежилых зданий из локальных DBSM R2025 GeoPackage файлов на карте Leaflet.

Текущий MVP:
- поддерживает 2 страны: Люксембург и Болгария
- читает локальные `.gpkg` файлы без базы данных
- показывает только нежилые здания с `use = 2`
- отдает GeoJSON в `EPSG:4326`
- работает локально и через Docker Compose

## Структура проекта

```text
app/
  main.py
  config.py
  services/
    dbsm_loader.py
  static/
    index.html
    style.css
    app.js
data/
requirements.txt
Dockerfile
docker-compose.yml
.gitignore
.dockerignore
README.md
```

## Какие данные нужны

Положите в папку `data/` два файла:

- `dbsm-luxembourg-R2025.gpkg`
- `dbsm-bulgaria-R2025.gpkg`

По умолчанию приложение ищет их в локальной директории `./data`.

## Установка зависимостей

Требуется Python `3.11`, `3.12` или `3.13`.

Python `3.14+` для этого стека сейчас не рекомендуется: в таком окружении `pyogrio` может потребовать ручную сборку с GDAL.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Для Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Запуск локально без Docker

1. Убедитесь, что файлы `.gpkg` лежат в `data/`.
2. Установите зависимости.
3. Запустите приложение:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

После запуска откройте:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Запуск через Docker

1. Положите `.gpkg` файлы в `./data`.
2. Выполните:

```bash
docker compose up --build
```

Для фонового запуска:

```bash
docker compose up -d --build
```

После запуска откройте:

- [http://localhost:8000](http://localhost:8000)

## Поддерживаемые переменные окружения

- `APP_HOST` — хост приложения, по умолчанию `127.0.0.1`, в Docker `0.0.0.0`
- `APP_PORT` — порт приложения, по умолчанию `8000`
- `DATA_DIR` — директория с `.gpkg`, по умолчанию `./data`
- `DEBUG` — режим FastAPI debug, по умолчанию `false`

Пример:

```bash
export APP_HOST=0.0.0.0
export APP_PORT=8000
export DATA_DIR=/opt/dbsm/data
export DEBUG=false
uvicorn app.main:app --host "$APP_HOST" --port "$APP_PORT"
```

## Доступные API endpoints

### `GET /api/countries`

Возвращает список доступных стран:

```json
[
  {"code": "luxembourg", "name": "Люксембург"},
  {"code": "bulgaria", "name": "Болгария"}
]
```

### `GET /api/buildings?country=<code>`

Возвращает `GeoJSON FeatureCollection` только для нежилых зданий (`use = 2`).

Поддерживаемые значения `country`:
- `luxembourg`
- `bulgaria`

Пример:

```bash
curl "http://127.0.0.1:8000/api/buildings?country=luxembourg"
```

## Ограничения текущего MVP

- нет клика по зданию
- нет правой панели с деталями
- нет endpoint по `unique_id`
- нет загрузки по `bbox`
- нет поиска и дополнительных фильтров
- нет PostGIS, vector tiles, nginx и SSL
- данные читаются напрямую из GeoPackage и кэшируются в памяти процесса

## Как работает загрузка данных

- backend определяет слой GeoPackage автоматически
- если слой один, он используется сразу
- если слоев несколько, выбирается полигональный слой зданий
- если выбор неоднозначен, API возвращает понятную ошибку
- повторный запрос по той же стране использует кэш, пока файл не изменился

## Пошаговый деплой на GitHub и VPS

### 1. Залить проект в пустой GitHub-репозиторий

```bash
git init
git add .
git commit -m "Initial DBSM MVP"
git branch -M main
git remote add origin <YOUR_GITHUB_REPOSITORY_URL>
git push -u origin main
```

### 2. Клонировать проект на VPS

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd dbsm
```

### 3. Положить данные на VPS

Скопируйте файлы:

- `dbsm-luxembourg-R2025.gpkg`
- `dbsm-bulgaria-R2025.gpkg`

в директорию:

- `data/`

Пример:

```bash
mkdir -p data
cp /path/to/dbsm-luxembourg-R2025.gpkg data/
cp /path/to/dbsm-bulgaria-R2025.gpkg data/
```

### 4. Запустить контейнер

```bash
docker compose up -d --build
```

### 5. Открыть приложение

Откройте в браузере:

- `http://<VPS_IP>:8000`

## Поведение ошибок

API и интерфейс показывают понятные сообщения, если:
- передана неизвестная страна
- отсутствует файл данных
- GeoPackage поврежден
- не найден подходящий слой
- в файле нет нежилых зданий

## Дальнейшее расширение

Текущая архитектура подготовлена для следующего шага:
- добавить click handler на клиенте
- подключить правую панель деталей
- ввести endpoint по `unique_id`
- заменить полную выгрузку на `bbox`-запросы без перестройки фронтенда целиком
