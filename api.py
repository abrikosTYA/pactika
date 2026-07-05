import requests

API_URL = "http://localhost:9090/api"

def fetch_books_from_api():
    try:
        response = requests.post(
            API_URL, data="0",
            headers={'Content-Type': 'text/plain; charset=utf-8'},
            timeout=3
        )
        if response.status_code == 200:
            text = response.text.strip()
            if text == "База данных пуста":
                return []
            books = []
            for line in text.split('\n'):
                if ',' in line:
                    parts = [p.strip() for p in line.split(',')]
                    title = ", ".join(parts[:-1])
                    qty = int(parts[-1])
                    books.append({"title": title, "quantity": qty})
            return books
        else:
            return None
    except requests.exceptions.ConnectionError:
        return None

def modify_books_via_api(action, title, quantity):
    try:
        payload = f"{action}, {title}, {quantity}"
        resp = requests.post(
            API_URL,
            data=payload.encode('utf-8'),
            headers={'Content-Type': 'text/plain; charset=utf-8'},
            timeout=3
        )
        return resp.status_code, resp.text
    except requests.exceptions.ConnectionError:
        return None, None