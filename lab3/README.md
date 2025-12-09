# Лабораторная работа 3: Kubernetes

## Структура проекта

```
lab3/
├── pg_configmap.yml          # ConfigMap для PostgreSQL (только POSTGRES_DB)
├── pg_secret.yml             # Secret для PostgreSQL (POSTGRES_USER, POSTGRES_PASSWORD)
├── pg_service.yml            # Service для PostgreSQL (NodePort)
├── pg_deployment.yml         # Deployment для PostgreSQL
├── nextcloud_configmap.yml   # ConfigMap для Nextcloud (NEXTCLOUD_UPDATE, ALLOW_EMPTY_PASSWORD)
├── nextcloud.yml             # Secret и Deployment для Nextcloud
├── nextcloud_service.yml     # Service для Nextcloud (NodePort)
├── fix_owner.sql             # SQL-скрипт для создания триггера изменения владельца таблиц (опционально)
├── change_all_owners.sql     # SQL-скрипт для изменения владельца всех таблиц (опционально)
└── README.md                 # Этот файл
```

## Развертывание

### Шаг 1: Развертывание PostgreSQL

```bash
# Создать ConfigMap
kubectl create -f pg_configmap.yml

# Создать Secret
kubectl create -f pg_secret.yml

# Создать Service
kubectl create -f pg_service.yml

# Создать Deployment
kubectl create -f pg_deployment.yml
```

### Шаг 2: Развертывание Nextcloud

```bash
# Создать ConfigMap для Nextcloud
kubectl create -f nextcloud_configmap.yml

# Создать Secret и Deployment для Nextcloud
kubectl create -f nextcloud.yml

# Создать Service для Nextcloud
kubectl create -f nextcloud_service.yml
```

### Шаг 3: Настройка прав доступа к базе данных

**Важно:** После создания PostgreSQL необходимо настроить права доступа, чтобы Nextcloud мог создавать таблицы:

```powershell
# Получить имя пода PostgreSQL
kubectl get pods -l app=postgres

# Настроить права доступа (замените <pod-name> на имя пода)
kubectl exec <pod-name> -- psql -U postgres -d nextclouddb -c "GRANT ALL ON SCHEMA public TO postgres; GRANT ALL ON SCHEMA public TO PUBLIC; ALTER SCHEMA public OWNER TO postgres; ALTER DATABASE nextclouddb SET search_path TO public;"

# Установить права по умолчанию для будущих объектов
kubectl exec <pod-name> -- psql -U postgres -d nextclouddb -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO postgres; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO postgres;"

# Создать триггер для автоматического изменения владельца новых таблиц на postgres
kubectl exec <pod-name> -- psql -U postgres -d nextclouddb -c "CREATE OR REPLACE FUNCTION public.change_table_owner() RETURNS event_trigger LANGUAGE plpgsql AS \$\$ DECLARE obj record; BEGIN FOR obj IN SELECT * FROM pg_event_trigger_ddl_commands() WHERE command_tag = 'CREATE TABLE' LOOP EXECUTE format('ALTER TABLE %s OWNER TO postgres', obj.object_identity); END LOOP; END; \$\$; DROP EVENT TRIGGER IF EXISTS set_table_owner_trigger; CREATE EVENT TRIGGER set_table_owner_trigger ON ddl_command_end WHEN TAG IN ('CREATE TABLE') EXECUTE FUNCTION public.change_table_owner();"
```

### Шаг 4: Доступ к Nextcloud

**Проверка установки:**

```powershell
# Проверить логи Nextcloud (дождаться "Nextcloud was successfully installed")
kubectl logs -f deployment/nextcloud
```

**Доступ к Nextcloud:**

**Через kubectl port-forward (рекомендуется):**

```powershell
# Запустить port-forward в отдельном окне терминала
kubectl port-forward deployment/nextcloud 8080:80
```

Затем откройте в браузере: **http://localhost:8080**

**Вход в Nextcloud:**
- **Пользователь:** `any_name_you_want` (из манифеста)
- **Пароль:** `literally_any_password` (из Secret)

### Устранение проблем

**Если возникают ошибки прав доступа к базе данных:**

1. **Проблема:** `permission denied for table oc_migrations`
   - **Решение:** Выполните команды из "Шаг 3: Настройка прав доступа к базе данных"

2. **Проблема:** Таблицы создаются от имени другого пользователя
   - **Решение:** Триггер автоматически изменит владельца, но если проблема сохраняется:
   ```powershell
   # Изменить владельца всех существующих таблиц на postgres
   kubectl exec <pod-name> -- psql -U postgres -d nextclouddb -c "DO \$\$ DECLARE r RECORD; BEGIN FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public') LOOP EXECUTE 'ALTER TABLE public.' || quote_ident(r.tablename) || ' OWNER TO postgres'; END LOOP; END \$\$;"
   ```

3. **Проблема:** Ошибки миграций (столбцы уже существуют)
   - **Решение:** Очистите базу данных и начните заново:
   ```powershell
   kubectl exec <pod-name> -- psql -U postgres -d nextclouddb -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO postgres; GRANT ALL ON SCHEMA public TO PUBLIC; ALTER SCHEMA public OWNER TO postgres; ALTER DATABASE nextclouddb SET search_path TO public;"
   kubectl delete pod -l app=nextcloud
   ```

## Описание манифестов

### PostgreSQL

#### `pg_configmap.yml`
ConfigMap содержит только несекретные данные:
- `POSTGRES_DB`: имя базы данных (`nextclouddb`)

#### `pg_secret.yml`
Secret содержит секретные данные (учетные данные):
- `POSTGRES_USER`: имя пользователя БД
- `POSTGRES_PASSWORD`: пароль БД

#### `pg_service.yml`
Service типа NodePort для доступа к PostgreSQL:
- Порт: 5432
- Тип: NodePort (доступен через узел кластера)

#### `pg_deployment.yml`
Deployment для PostgreSQL:
- Реплики: 1
- Образ: `postgres:14`
- Ресурсы:
  - Limits: CPU 200m, Memory 256Mi
  - Requests: CPU 100m, Memory 128Mi
- Переменные окружения загружаются из ConfigMap и Secret

### Nextcloud

#### `nextcloud_configmap.yml`
ConfigMap содержит конфигурационные переменные:
- `NEXTCLOUD_UPDATE`: включить обновления
- `ALLOW_EMPTY_PASSWORD`: разрешить пустой пароль

#### `nextcloud.yml`
Содержит два ресурса:

1. **Secret** (`nextcloud-secret`):
   - `NEXTCLOUD_ADMIN_PASSWORD`: пароль администратора

2. **Deployment** (`nextcloud`):
   - Реплики: 1
   - Образ: `docker.io/nextcloud:stable-apache`
   - Ресурсы:
     - Limits: CPU 500m, Memory 256Mi
     - Requests: CPU 250m, Memory 128Mi
   - **Liveness Probe**: проверка пути `/status.php` каждые 10 секунд, начальная задержка 60 секунд
   - **Readiness Probe**: проверка пути `/status.php` каждые 5 секунд, начальная задержка 30 секунд
   - Оба probe используют заголовок `Host: 127.0.0.1` для корректной работы с Nextcloud
   - Переменные окружения из ConfigMap и Secret

#### `nextcloud_service.yml`
Service типа NodePort для доступа к Nextcloud:
- Порт: 80
- Тип: NodePort

## Рефакторинг манифестов

### Выполненные изменения:

1. **PostgreSQL:**
   - ✅ `POSTGRES_USER` и `POSTGRES_PASSWORD` перемещены из ConfigMap в Secret (`pg_secret.yml`)
   - ✅ ConfigMap (`pg_configmap.yml`) теперь содержит только `POSTGRES_DB`
   - ✅ Deployment обновлен для использования Secret через `secretRef`

2. **Nextcloud:**
   - ✅ `NEXTCLOUD_UPDATE` и `ALLOW_EMPTY_PASSWORD` перемещены из Deployment в ConfigMap (`nextcloud_configmap.yml`)
   - ✅ Deployment обновлен для использования ConfigMap через `configMapKeyRef`
   - ✅ Добавлены **Liveness Probe** и **Readiness Probe**

### Преимущества рефакторинга:

- **Безопасность:** Секретные данные (пароли) хранятся в Secret, а не в ConfigMap
- **Управление конфигурацией:** Конфигурационные переменные вынесены в ConfigMap для удобства управления
- **Надежность:** Health probes обеспечивают автоматическое обнаружение и восстановление неработающих подов

## Ответы на вопросы

### Вопрос 1: Важен ли порядок выполнения манифестов? Почему?

**Ответ:** Да, порядок выполнения манифестов важен, но не критичен для всех типов ресурсов.

**Почему:**

1. **Зависимости между ресурсами:**
   - Deployment может ссылаться на ConfigMap и Secret через `configMapRef` и `secretRef`
   - Если создать Deployment до создания ConfigMap/Secret, поды не смогут запуститься, так как Kubernetes не найдет необходимые ресурсы
   - Service может быть создан в любое время, так как он использует селекторы для поиска подов

2. **Рекомендуемый порядок:**
   ```
   ConfigMap → Secret → Service → Deployment
   ```
   - Сначала создаются источники данных (ConfigMap, Secret)
   - Затем создается Service (может быть создан до Deployment)
   - В конце создается Deployment, который использует все предыдущие ресурсы

3. **Что произойдет при неправильном порядке:**
   - Если Deployment создан до ConfigMap/Secret: поды будут в состоянии `Pending` или `Error`, так как не смогут загрузить переменные окружения
   - Kubernetes будет пытаться перезапустить поды, пока не найдет необходимые ресурсы
   - После создания недостающих ресурсов, поды автоматически перезапустятся и заработают
---

### Вопрос 2: Что произойдет, если отскейлить количество реплик postgres-deployment в 0, затем обратно в 1, после чего попробовать снова зайти на Nextcloud?

**Ответ:** При масштабировании `postgres-deployment` до 0 реплик, а затем обратно до 1, произойдет следующее:

1. **Масштабирование до 0:**
   - Все поды PostgreSQL будут остановлены и удалены
   - База данных станет недоступной
   - Service `postgres-service` не будет иметь активных endpoints (поды отсутствуют)

2. **Поведение Nextcloud:**
   - Nextcloud **продолжит работать**, но **не сможет подключиться к базе данных**
   - При попытке доступа к Nextcloud:
     - Страница может не загрузиться или показать ошибку подключения к БД
     - Nextcloud будет пытаться переподключиться к БД, но безуспешно
     - Логи Nextcloud покажут ошибки подключения к PostgreSQL

3. **Масштабирование обратно до 1:**
   - Kubernetes создаст новый под PostgreSQL
   - **Важно:** Это будет **новый под с пустой базой данных**
   - Старые данные будут **потеряны**, так как:
     - Поды в Kubernetes являются **эпиhemeral** (временными)
     - Данные хранятся внутри пода, а не в PersistentVolume (в нашем случае)
     - При удалении пода данные удаляются вместе с ним

4. **Поведение Nextcloud после восстановления:**
   - Nextcloud сможет подключиться к новой базе данных
   - Но база данных будет **пустой**, так как это новый экземпляр PostgreSQL
   - Nextcloud может:
     - Показать ошибку о том, что база данных не инициализирована
     - Потребовать повторную установку/инициализацию
     - Или показать пустой интерфейс без данных

**Вывод:** Масштабирование до 0 и обратно приведет к **потере всех данных** в базе данных, так как создается новый экземпляр PostgreSQL с пустой БД. Nextcloud сможет подключиться, но потребуется повторная инициализация.
