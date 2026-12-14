"""Запуск локального веб-приложения. Используются только стандартные библиотеки."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from consultation import replay
from webui import home, consultation_page, rules_page, operator_page, shell, e
from operator_advice import score_advice, clock_advice

ROOT = Path(__file__).parent
PORT = 8000

class Handler(BaseHTTPRequestHandler):
    def send(self, body, status=200, content_type="text/html; charset=utf-8"):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def error(self, exc):
        self.send(shell("Ошибка", f'<h1>Не удалось обработать запрос</h1><p>{e(exc)}</p><a href="/">Вернуться к консультациям</a>'), 400)

    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path == "/":
                self.send(home())
            elif url.path == "/style.css":
                self.send((ROOT/"web"/"style.css").read_text(encoding="utf-8"),content_type="text/css; charset=utf-8")
            elif url.path == "/operator":
                self.send(operator_page())
            elif url.path == "/rules":
                self.send(rules_page())
            elif url.path == "/consult":
                topic = parse_qs(url.query).get("topic", [""])[0]
                self.send(consultation_page(topic, {}))
            else:
                self.send("Страница не найдена",404)
        except (ValueError, KeyError) as exc:
            self.error(exc)

    def do_POST(self):
        if self.path not in ("/consult","/operator/score","/operator/clock"):
            self.send("Страница не найдена",404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 10000:
                raise ValueError("Неверный размер запроса.")
            form = parse_qs(self.rfile.read(size).decode("utf-8"))
            if self.path.startswith("/operator/"):
                v = {k: vals[0] for k,vals in form.items()}
                if self.path == "/operator/score":
                    self.send(operator_page(score=score_advice(*(v[k] for k in ("red","blue","referee","side","chair"))), values=v))
                else:
                    self.send(operator_page(clock=clock_advice(*(v[k] for k in ("remaining","running","signal"))), values=v))
                return
            topic = form.get("topic", [""])[0]
            pairs = [tuple(x.split(":",1)) for x in form.get("a", [])]
            answers = replay(topic,pairs)
            if form.get("action") == ["back"]:
                if answers:
                    answers.popitem()
            else:
                question = form.get("question", [""])[0]
                choice = form.get("answer", [""])[0]
                answers = replay(topic, pairs + [(question,choice)])
            self.send(consultation_page(topic,answers))
        except (ValueError, KeyError) as exc:
            self.error(exc)

def main():
    with ThreadingHTTPServer(("127.0.0.1",PORT),Handler) as server:
        print(f"MATFLOW Советник: http://127.0.0.1:{PORT}")
        print("Для остановки нажмите Ctrl+C.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
