"""Локальный HTTP-сервер-заглушка внешних сервисов (RandomUser, ExchangeRate).

Запросы приложения проходят весь путь: requests -> сокет -> HTTP-сервер заглушки -> разбор ответа.
Так проверяется именно взаимодействие по HTTP (таймаут, коды ответов, формат JSON), а не вызов mock-функции.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class StubServer:
    def __init__(self):
        self.routes = {}          # путь -> (код, тело | callable)
        self.requests = []        # журнал полученных запросов
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                outer.requests.append(self.path)
                code, body = outer.routes.get(self.path.split('?')[0], (404, {'error': 'not found'}))
                payload = body() if callable(body) else body
                raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):   # тишина в выводе pytest
                pass

        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self):
        return f'http://127.0.0.1:{self.httpd.server_address[1]}'

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
