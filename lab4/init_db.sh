#!/bin/bash
# Скрипт инициализации базы данных PostgreSQL для init-контейнера

set -e

echo "Ожидание готовности PostgreSQL..."

# Ждем пока PostgreSQL станет доступен
until PGPASSWORD="${DB_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "postgres" -c '\q' 2>/dev/null; do
    echo "PostgreSQL недоступен - ожидание..."
    sleep 2
done

echo "PostgreSQL доступен!"

# Создаем базу данных если её нет
PGPASSWORD="${DB_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "postgres" <<-EOSQL
    SELECT 'CREATE DATABASE ${DB_NAME}'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}')\gexec
EOSQL

echo "База данных ${DB_NAME} готова!"

# Создаем таблицу messages
PGPASSWORD="${DB_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" <<-EOSQL
    CREATE TABLE IF NOT EXISTS messages (
        id SERIAL PRIMARY KEY,
        text TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);
    
    GRANT ALL PRIVILEGES ON TABLE messages TO ${DB_USER};
    GRANT USAGE, SELECT ON SEQUENCE messages_id_seq TO ${DB_USER};
EOSQL

echo "Таблица messages создана!"

# Вставляем тестовое сообщение (если таблица пустая)
PGPASSWORD="${DB_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" <<-EOSQL
    INSERT INTO messages (text, created_at) 
    SELECT 'Привет из init-контейнера Kubernetes!', CURRENT_TIMESTAMP
    WHERE NOT EXISTS (SELECT 1 FROM messages LIMIT 1);
EOSQL

echo "Инициализация базы данных завершена успешно!"

