# Лабораторная работа 2: Docker Compose

## Структура проекта

```
lab2/
├── Dockerfile              # Dockerfile для Flask приложения (из ЛР 1)
├── Dockerfile.init         # Dockerfile для init сервиса
├── docker-compose.yml      # Основной файл Docker Compose
├── .env                    # Переменные окружения
├── app.py                  # Flask приложение с поддержкой PostgreSQL
├── requirements.txt        # Python зависимости
├── init_db.sh              # Скрипт инициализации БД
├── .dockerignore           # Исключаемые файлы
└── README.md              # Этот файл
```

## Запуск проекта

```bash
cd lab2
docker-compose up --build
```

## Описание сервисов

### 1. init-db (Init сервис)

**Назначение:** Одноразовый сервис для инициализации базы данных PostgreSQL.

**Характеристики:**
- **Тип:** Одноразовый запуск (`restart: "no"`)
- **Dockerfile:** `Dockerfile.init`
- **Container name:** `flask-init-db`
- **Зависимости:** Зависит от `postgres` с условием `service_healthy`
- **Функции:**
  - Ожидает готовности PostgreSQL
  - Создает базу данных если её нет
  - Создает таблицу `messages` с необходимыми индексами
  - Вставляет тестовое сообщение

**Использованные возможности:**
- ✅ `depends_on` с условием `service_healthy`
- ✅ `command`/`entrypoint` (через Dockerfile)
- ✅ Переменные окружения из `.env`

### 2. postgres (База данных)

**Назначение:** PostgreSQL база данных для хранения сообщений.

**Характеристики:**
- **Image:** `postgres:14`
- **Container name:** `flask-postgres`
- **Volumes:** `postgres-data:/var/lib/postgresql/data` (персистентное хранилище)
- **Healthcheck:** Проверка готовности через `pg_isready`
- **Порты:** Внутренний порт 5432 (не пробрасывается наружу)

**Использованные возможности:**
- ✅ `volume` для персистентного хранения данных
- ✅ `healthcheck` для проверки готовности БД
- ✅ Переменные окружения из `.env`

### 3. flask-app (Flask приложение)

**Назначение:** REST API приложение для работы с сообщениями.

**Характеристики:**
- **Build:** Собирается из `Dockerfile` (из ЛР 1)
- **Image name:** `flask-app:lab2` (автоматически присваивается при сборке)
- **Container name:** `flask-app-lab2`
- **Ports:** `5000:5000` (пробрасывание порта наружу)
- **Volumes:** `app-logs:/app/logs` (для логов)
- **Зависимости:** 
  - Зависит от `postgres` с условием `service_healthy`
  - Зависит от `init-db` с условием `service_completed_successfully`
- **Healthcheck:** Проверка через HTTP endpoint `/health`

**Использованные возможности:**
- ✅ Автоматическая сборка образа из `Dockerfile` с присваиванием имени
- ✅ Жесткое именование контейнера (`flask-app-lab2`)
- ✅ `depends_on` с условиями для обоих зависимых сервисов
- ✅ `volume` для логов
- ✅ Пробрасывание порта наружу (`5000:5000`)
- ✅ `command` для запуска приложения
- ✅ `healthcheck` для проверки работоспособности
- ✅ Переменные окружения из `.env`

## Сеть

Все сервисы подключены к одной явно указанной сети:
- **Network name:** `flask-network`
- **Driver:** `bridge`
- **Использование:** Все сервисы используют эту сеть для взаимодействия

## Volumes

1. **postgres-data:** Хранит данные PostgreSQL
2. **app-logs:** Хранит логи Flask приложения

## Переменные окружения (.env)

Все переменные окружения вынесены в файл `.env`:

```env
# База данных
DB_HOST=postgres
DB_PORT=5432
DB_NAME=flaskdb
DB_USER=flaskuser
DB_PASSWORD=flaskpass123

# Приложение
APP_PORT=5000
```

## Использование API

После запуска приложение доступно на http://localhost:5000

### Примеры запросов

```bash
# Проверка здоровья
curl http://localhost:5000/health

# Получить все сообщения
curl http://localhost:5000/messages

# Добавить сообщение
curl -X POST http://localhost:5000/messages \
  -H "Content-Type: application/json" \
  -d '{"text": "Привет из API!"}'
```

## Ответы на вопросы

### 1. Можно ли ограничивать ресурсы (например, память или CPU) для сервисов в docker-compose.yml? Если нет, то почему, если да, то как?

**Ответ:** Да, можно ограничивать ресурсы для сервисов в `docker-compose.yml`.

В секции сервиса можно добавить блок `deploy` с ограничениями ресурсов:

```yaml
services:
  flask-app:
    # ... другие настройки
    deploy:
      resources:
        limits:
          cpus: '0.5'      # Ограничение CPU (0.5 ядра)
          memory: 512M      # Ограничение памяти (512 МБ)
        reservations:
          cpus: '0.25'     # Гарантированное CPU (0.25 ядра)
          memory: 256M      # Гарантированная память (256 МБ)
```


### 2. Как можно запустить только определенный сервис из docker-compose.yml, не запуская остальные?

**Ответ:** 

```bash
docker-compose up flask-app
```


