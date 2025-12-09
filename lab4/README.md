# Лабораторная работа 4: More Kubernetes

## Не особо понял какие скриншоты нужно было добавить

## Архитектура

- **PostgreSQL Deployment**: База данных с использованием публичного образа `postgres:14`
- **Flask Deployment**: Веб-приложение с кастомным образом, собранным из Dockerfile
- **Init-контейнер**: Инициализация базы данных перед запуском Flask приложения
- **Volumes**: Используются для хранения данных PostgreSQL и логов Flask приложения
- **ConfigMap и Secret**: Хранение конфигурации и чувствительных данных
- **Services**: Обеспечивают сетевое взаимодействие между компонентами

## Структура проекта

```
lab4/
├── app.py                    # Flask приложение
├── requirements.txt          # Python зависимости
├── Dockerfile                # Dockerfile для кастомного образа Flask
├── init_db.sh                # Скрипт инициализации БД (используется в init-контейнере)
├── .dockerignore             # Исключения для Docker build
│
├── pg_configmap.yml          # ConfigMap для PostgreSQL
├── pg_secret.yml             # Secret для PostgreSQL
├── pg_service.yml            # Service для PostgreSQL
├── pg_deployment.yml         # Deployment для PostgreSQL (с volume)
│
├── flask_configmap.yml       # ConfigMap для Flask
├── flask_secret.yml          # Secret для Flask
├── flask_service.yml         # Service для Flask (NodePort)
├── flask_deployment.yml      # Deployment для Flask (с init-контейнером, volume, health probes, labels)
│
└── README.md                 # Этот файл
```

## Развертывание

### Предварительные требования

1. Minikube должен быть запущен (из ЛР 3)
2. `kubectl` настроен для работы с Minikube
3. Docker доступен для сборки образа

### Шаг 1: Сборка кастомного образа

Соберите Docker образ для Flask приложения:

```bash
cd lab4
docker build -t flask-app:lab4 .
```

Загрузите образ в Minikube:

```bash
minikube image load flask-app:lab4
```

### Шаг 2: Развертывание PostgreSQL

```bash
kubectl apply -f pg_configmap.yml
kubectl apply -f pg_secret.yml
kubectl apply -f pg_service.yml
kubectl apply -f pg_deployment.yml
```

### Шаг 3: Развертывание Flask приложения

```bash
kubectl apply -f flask_configmap.yml
kubectl apply -f flask_secret.yml
kubectl apply -f flask_service.yml
kubectl apply -f flask_deployment.yml
```

### Шаг 4: Доступ к приложению


#### Через port-forward

```bash
kubectl port-forward service/flask-service 5000:5000
```
Затем откройте в браузере: `http://localhost:5000`

### Шаг 5: Тестирование API

```bash
# Главная страница
curl http://localhost:5000/

# Health check
curl http://localhost:5000/health

# Получить все сообщения
curl http://localhost:5000/messages

# Добавить сообщение
curl -X POST http://localhost:5000/messages \
  -H "Content-Type: application/json" \
  -d '{"text": "Тестовое сообщение из Kubernetes!"}'
```

## Описание манифестов

### PostgreSQL

- **pg_configmap.yml**: Содержит `POSTGRES_DB` и `PGDATA`
- **pg_secret.yml**: Содержит `POSTGRES_USER` и `POSTGRES_PASSWORD`
- **pg_service.yml**: ClusterIP Service на порту 5432
- **pg_deployment.yml**: Deployment с volume `emptyDir` для хранения данных БД

### Flask

- **flask_configmap.yml**: Содержит конфигурацию подключения к БД и порт приложения
- **flask_secret.yml**: Содержит учетные данные для подключения к БД
- **flask_service.yml**: NodePort Service на порту 30080 для внешнего доступа
- **flask_deployment.yml**: 
  - Init-контейнер для инициализации БД
  - Основной контейнер с кастомным образом
  - Volume для логов
  - Liveness и Readiness probes
  - Дополнительные labels