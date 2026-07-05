import sqlite3
import argparse  # Модуль для работы с флагами командной строки
from flask import Flask, request, render_template_string

app = Flask(__name__)
DB_NAME = "books.db"

# Флаг, который определит режим работы приложения
TEST_MODE = False

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Склад Книг — Тестовая панель</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #f4f4f9; color: #333; }
        h1, h2 { color: #222; }
        .container { display: flex; gap: 40px; }
        .section { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #007BFF; color: white; }
        tr:hover { background-color: #f1f1f1; }
        .empty { color: #666; font-style: italic; text-align: center; }
        .form-group { margin-bottom: 15px; }
        label { display: block; font-weight: bold; margin-bottom: 5px; }
        input, select { width: 100%; padding: 8px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; }
        button { background-color: #28a745; color: white; border: none; padding: 10px 15px; border-radius: 4px; cursor: pointer; font-size: 14px; width: 100%; }
        button:hover { background-color: #218838; }
        #response-output { margin-top: 15px; padding: 10px; background: #e9ecef; border-radius: 4px; font-family: monospace; white-space: pre-wrap; font-size: 13px; border-left: 4px solid #6c757d; }
    </style>
</head>
<body>
    <h1>Управление складом книг (ТЕСТОВЫЙ РЕЖИМ)</h1>
    <div class="container">
        <div class="section" style="flex: 2;">
            <h2>Текущие остатки</h2>
            <table>
                <thead>
                    <tr>
                        <th>Наименование книги</th>
                        <th>Количество (шт.)</th>
                    </tr>
                </thead>
                <tbody>
                    {% if books %}
                        {% for title, quantity in books %}
                        <tr>
                            <td><strong>{{ title }}</strong></td>
                            <td>{{ quantity }}</td>
                        </tr>
                        {% endfor %}
                    {% else %}
                        <tr>
                            <td colspan="2" class="empty">На складе пока нет книг</td>
                        </tr>
                    {% endif %}
                </tbody>
            </table>
        </div>
        <div class="section" style="flex: 1;">
            <h2>Тестовый стенд API</h2>
            <div class="form-group">
                <label for="test-action">Действие:</label>
                <select id="test-action" onchange="toggleInputs()">
                    <option value="1">1 — Добавить книгу</option>
                    <option value="2">2 — Удалить/Уменьшить</option>
                    <option value="0">0 — Показать все (в формате API)</option>
                </select>
            </div>
            <div id="fields-to-hide">
                <div class="form-group">
                    <label for="test-title">Наименование книги:</label>
                    <input type="text" id="test-title" placeholder="Например: Чистый Код">
                </div>
                <div class="form-group">
                    <label for="test-qty">Количество:</label>
                    <input type="number" id="test-qty" value="1" min="1">
                </div>
            </div>
            <button onclick="sendTestRequest()">Отправить POST-запрос</button>
            <h3 style="margin-top: 20px; font-size: 14px;">Ответ сервера:</h3>
            <div id="response-output">Здесь появится ответ...</div>
        </div>
    </div>
    <script>
        function toggleInputs() {
            const action = document.getElementById('test-action').value;
            document.getElementById('fields-to-hide').style.display = action === '0' ? 'none' : 'block';
        }
        async function sendTestRequest() {
            const action = document.getElementById('test-action').value;
            const title = document.getElementById('test-title').value.trim();
            const qty = document.getElementById('test-qty').value.trim();
            const output = document.getElementById('response-output');
            let rawBody = action;
            if (action !== '0') {
                if (!title || !qty) { alert("Заполните поля!"); return; }
                rawBody = `${action}, ${title}, ${qty}`;
            }
            try {
                const response = await fetch('/api', {
                    method: 'POST',
                    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
                    body: rawBody
                });
                const textResult = await response.text();
                output.innerText = `[Код ${response.status}]\\n${textResult}`;
                if (response.ok) { setTimeout(() => location.reload(), 1200); }
            } catch (err) { output.innerText = "Ошибка: " + err.message; }
        }
    </script>
</body>
</html>
"""

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                quantity INTEGER NOT NULL
            )
        ''')
        conn.commit()

# Главный маршрут доступен ТОЛЬКО если включен тестовый режим
@app.route('/', methods=['GET'])
def index():
    if not TEST_MODE:
        return "Not Found", 404
        
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT title, quantity FROM books")
        books = cursor.fetchall()
    return render_template_string(HTML_TEMPLATE, books=books)

@app.route('/api', methods=['POST'])
def handle_request():
    try:
        raw_data = request.data.decode('utf-8').strip()
        if not raw_data:
            return "Ошибка: Пустой запрос", 400

        parts = [p.strip() for p in raw_data.split(',')]
        action = parts[0]

        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()

            # 0 --- ПОКАЗАТЬ ВСЕ КНИГИ
            if action == '0':
                cursor.execute("SELECT title, quantity FROM books")
                books = cursor.fetchall()
                if not books:
                    return "База данных пуста", 200
                response_lines = [f"{b[0]}, {b[1]}" for b in books]
                return "\n".join(response_lines), 200

            # 1 --- ДОБАВИТЬ КНИГУ
            elif action == '1':
                if len(parts) < 3:
                    return "Ошибка: Неверный формат", 400
                title = parts[1]
                quantity = int(parts[2])

                if quantity <= 0:
                    return "Ошибка: Количество должно быть > 0", 400

                cursor.execute("""
                    INSERT INTO books (title, quantity) VALUES (?, ?)
                    ON CONFLICT(title) DO UPDATE SET quantity = quantity + excluded.quantity
                """, (title, quantity))
                conn.commit()
                return f"Успешно: Книга '{title}' добавлена ({quantity} шт.)", 201

            # 2 --- УДАЛИТЬ КНИГУ
            elif action == '2':
                if len(parts) < 3:
                    return "Ошибка: Неверный формат", 400
                title = parts[1]
                quantity_to_remove = int(parts[2])

                if quantity_to_remove <= 0:
                    return "Ошибка: Количество должно быть > 0", 400

                cursor.execute("SELECT quantity FROM books WHERE title = ?", (title,))
                row = cursor.fetchone()
                
                if not row:
                    return f"Ошибка: Книги '{title}' нет на складе", 400
                
                current_quantity = row[0]
                
                if current_quantity < quantity_to_remove:
                    return f"Ошибка: Нельзя удалить {quantity_to_remove} шт. Есть только {current_quantity} шт.", 400
                
                if current_quantity == quantity_to_remove:
                    cursor.execute("DELETE FROM books WHERE title = ?", (title,))
                    msg = f"Успешно: Книга '{title}' полностью удалена"
                else:
                    cursor.execute("UPDATE books SET quantity = quantity - ? WHERE title = ?", (quantity_to_remove, title))
                    msg = f"Успешно: Книга '{title}' уменьшена на {quantity_to_remove} шт."
                
                conn.commit()
                return msg, 200

            else:
                return f"Ошибка: Неизвестное действие '{action}'", 400

    except ValueError:
        return "Ошибка: Количество должно быть числом", 400
    except Exception as e:
        return f"Ошибка сервера: {str(e)}", 500

if __name__ == '__main__':
    # Настраиваем разбор флагов командной строки
    parser = argparse.ArgumentParser(description="Запуск склада книг")
    parser.add_argument('--test', action='store_true', help='Включить режим тестирования с веб-страницей')
    args = parser.parse_args()

    init_db()

    if args.test:
        TEST_MODE = True
        print("=== ЗАПУСК В РЕЖИМЕ ТЕСТИРОВАНИЯ ===")
        print("Веб-интерфейс доступен по адресу: http://localhost:9090/")
    else:
        print("=== ЗАПУСК В РАБОЧЕМ РЕЖИМЕ ===")
        print("Принимаются только POST-запросы на http://localhost:9090/api")

    app.run(host='0.0.0.0', port=9090, debug=False)
