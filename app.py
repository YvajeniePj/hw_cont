#!/usr/bin/env python3
"""
Простое Flask приложение для демонстрации Docker практик
"""
from flask import Flask, jsonify, request, Response
import os
import json
from datetime import datetime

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

# Путь к файлу данных (будет монтироваться через volume)
DATA_FILE = '/data/messages.json'

def load_messages():
    """Загружает сообщения из файла"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_messages(messages):
    """Сохраняет сообщения в файл"""
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    """Главная страница"""
    return json_response({
        'message': 'Добро пожаловать в простое Flask приложение!',
        'version': '1.0.0',
        'endpoints': {
            '/': 'Главная страница',
            '/messages': 'GET - получить все сообщения, POST - добавить сообщение',
            '/health': 'Проверка здоровья приложения'
        }
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    return json_response({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/messages', methods=['GET'])
def get_messages():
    """Получить все сообщения"""
    messages = load_messages()
    return json_response({
        'count': len(messages),
        'messages': messages
    })

@app.route('/messages', methods=['POST'])
def add_message():
    """Добавить новое сообщение"""
    data = request.get_json()
    if not data or 'text' not in data:
        return json_response({'error': 'Поле text обязательно'}, 400)
    
    messages = load_messages()
    new_message = {
        'id': len(messages) + 1,
        'text': data['text'],
        'timestamp': datetime.now().isoformat()
    }
    messages.append(new_message)
    save_messages(messages)
    
    return json_response(new_message, 201)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

