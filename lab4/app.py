#!/usr/bin/env python3
"""
Flask приложение с поддержкой PostgreSQL для ЛР 4 (Kubernetes)
"""
from flask import Flask, request, Response
import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
import time

app = Flask(__name__)

app.config['JSON_AS_ASCII'] = False
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = True

def json_response(data, status_code=200):
    """Создает JSON ответ с правильной кодировкой Unicode"""
    response = Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        mimetype='application/json; charset=utf-8',
        status=status_code
    )
    return response

# Параметры подключения к БД из переменных окружения
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'postgres-service'),
    'port': os.environ.get('DB_PORT', '5432'),
    'database': os.environ.get('DB_NAME', 'flaskdb'),
    'user': os.environ.get('DB_USER', 'flaskuser'),
    'password': os.environ.get('DB_PASSWORD', 'flaskpass')
}

def get_db_connection():
    """Получить подключение к БД с повторными попытками"""
    max_retries = 5
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            return conn
        except psycopg2.OperationalError as e:
            if attempt < max_retries - 1:
                print(f"Не удалось подключиться к БД (попытка {attempt + 1}/{max_retries}): {e}")
                time.sleep(retry_delay)
            else:
                raise

@app.route('/')
def index():
    """Главная страница"""
    return json_response({
        'message': 'Добро пожаловать в Flask приложение с PostgreSQL в Kubernetes!',
        'version': '4.0.0',
        'database': DB_CONFIG['database'],
        'endpoints': {
            '/': 'Главная страница',
            '/messages': 'GET - получить все сообщения, POST - добавить сообщение',
            '/health': 'Проверка здоровья приложения и БД'
        }
    })

@app.route('/health')
def health():
    """Health check endpoint с проверкой БД"""
    db_status = 'unknown'
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('SELECT 1')
        cur.close()
        conn.close()
        db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'
    
    return json_response({
        'status': 'healthy' if db_status == 'connected' else 'degraded',
        'database': db_status,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/messages', methods=['GET'])
def get_messages():
    """Получить все сообщения из БД"""
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('SELECT id, text, created_at FROM messages ORDER BY created_at DESC')
        messages = cur.fetchall()
        cur.close()
        conn.close()
        
        # Преобразуем в список словарей
        result = [dict(msg) for msg in messages]
        for msg in result:
            if msg.get('created_at'):
                msg['timestamp'] = msg['created_at'].isoformat()
                del msg['created_at']
        
        return json_response({
            'count': len(result),
            'messages': result
        })
    except Exception as e:
        return json_response({'error': f'Ошибка при получении сообщений: {str(e)}'}, 500)

@app.route('/messages', methods=['POST'])
def add_message():
    """Добавить новое сообщение в БД"""
    data = request.get_json()
    if not data or 'text' not in data:
        return json_response({'error': 'Поле text обязательно'}, 400)
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            'INSERT INTO messages (text, created_at) VALUES (%s, %s) RETURNING id, text, created_at',
            (data['text'], datetime.now())
        )
        new_message = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        
        return json_response({
            'id': new_message[0],
            'text': new_message[1],
            'timestamp': new_message[2].isoformat()
        }, 201)
    except Exception as e:
        return json_response({'error': f'Ошибка при добавлении сообщения: {str(e)}'}, 500)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

