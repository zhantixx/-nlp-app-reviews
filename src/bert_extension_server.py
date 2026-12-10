"""Локальный HTTP API для расширения PikirLens и модели BERT 4-й недели."""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sentiment_model import analyze_review, analyze_reviews_batch, load_model  # noqa: E402
from review_topics import classify_topic  # noqa: E402

HOST = "127.0.0.1"
PORT = 8766
MAX_REQUEST_BYTES = 20_000_000
MAX_TEXT_CHARS = 2_000
MAX_BATCH_REVIEWS = 100
MAX_SNAPSHOT_REVIEWS = 20_000
INFERENCE_LOCK = Lock()
SNAPSHOT_LOCK = Lock()
LATEST_ANALYSIS = []
MODEL = None
TOKENIZER = None


def get_model():
    global MODEL, TOKENIZER
    if MODEL is None:
        TOKENIZER, MODEL = load_model()
    return TOKENIZER, MODEL


def analyze_text(text):
    tokenizer, model = get_model()
    with INFERENCE_LOCK:
        result = analyze_review(text, tokenizer, model)
    return {
        "sentiment": "positive" if result["Класс"] == "Положительный" else "negative",
        "confidence": result["Уверенность"],
        "scores": {
            "positive": result["Вероятность положительного"],
            "negative": result["Вероятность отрицательного"],
        },
        "token_count": result["Токенов"],
        "truncated": result["Достигнут предел токенов"],
        "model": "cointegrated/rubert-tiny2, 4-я неделя",
    }


def analyze_batch(reviews):
    tokenizer, model = get_model()
    with INFERENCE_LOCK:
        predictions = analyze_reviews_batch([item["text"] for item in reviews], tokenizer, model)
    return [{
        "id": item["id"],
        "text": item["text"],
        "topic": classify_topic(item["text"]),
        "sentiment": "positive" if result["Класс"] == "Положительный" else "negative",
        "confidence": result["Уверенность"],
        "scores": {
            "positive": result["Вероятность положительного"],
            "negative": result["Вероятность отрицательного"],
        },
        "truncated": result["Достигнут предел токенов"],
    } for item, result in zip(reviews, predictions)]


class Handler(BaseHTTPRequestHandler):
    def _cors_origin(self):
        origin = self.headers.get("Origin", "")
        if origin.startswith(("chrome-extension://", "edge-extension://")) or origin == "http://127.0.0.1:8767":
            return origin
        return None

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        allowed_origin = self._cors_origin()
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        if self._cors_origin():
            self._send_json({"ok": True})
        else:
            self._send_json({"error": "Origin не разрешён"}, status=403)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            self._send_json({"ok": True, "model": "BERT, 4-я неделя"})
        elif path == "/latest-analysis":
            with SNAPSHOT_LOCK:
                self._send_json({"reviews": LATEST_ANALYSIS})
        else:
            self._send_json({"error": "Маршрут не найден"}, status=404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ("/analyze", "/analyze-batch", "/save-analysis"):
            self._send_json({"error": "Маршрут не найден"}, status=404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST_BYTES:
                self._send_json({"error": "Слишком большой запрос"}, status=413)
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                self._send_json({"error": "Ожидается JSON-объект"}, status=400)
                return
            if path == "/save-analysis":
                reviews = payload.get("reviews")
                if not isinstance(reviews, list) or not 1 <= len(reviews) <= MAX_SNAPSHOT_REVIEWS:
                    self._send_json({"error": "Передайте от 1 до 20000 результатов"}, status=400)
                    return
                if any(
                    not isinstance(item, dict)
                    or not isinstance(item.get("text"), str)
                    or len(item["text"]) > MAX_TEXT_CHARS
                    or item.get("sentiment") not in ("positive", "negative")
                    or not isinstance(item.get("topic"), str)
                    or not isinstance(item.get("confidence"), (int, float))
                    for item in reviews
                ):
                    self._send_json({"error": "Некорректный результат в списке"}, status=400)
                    return
                global LATEST_ANALYSIS
                with SNAPSHOT_LOCK:
                    LATEST_ANALYSIS = reviews
                self._send_json({"ok": True, "count": len(reviews)})
                return
            if path == "/analyze-batch":
                reviews = payload.get("reviews")
                if not isinstance(reviews, list) or not 1 <= len(reviews) <= MAX_BATCH_REVIEWS:
                    self._send_json({"error": "Передайте от 1 до 100 отзывов"}, status=400)
                    return
                if any(
                    not isinstance(item, dict)
                    or not isinstance(item.get("id"), (str, int))
                    or not isinstance(item.get("text"), str)
                    or not item["text"].strip()
                    or len(item["text"]) > MAX_TEXT_CHARS
                    for item in reviews
                ):
                    self._send_json({"error": "Некорректный отзыв в пакете (максимум 2000 символов)"}, status=400)
                    return
                self._send_json({"reviews": analyze_batch(reviews)})
                return
            text = payload.get("text", "")
            if not isinstance(text, str) or not text.strip():
                self._send_json({"error": "Введите текст отзыва"}, status=400)
                return
            if len(text) > MAX_TEXT_CHARS:
                self._send_json({"error": "Максимальная длина — 2000 символов"}, status=400)
                return
            self._send_json(analyze_text(text))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self._send_json({"error": "Некорректный запрос"}, status=400)
        except Exception as exc:
            self._send_json({"error": f"Ошибка модели: {exc}"}, status=500)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description="Локальный BERT API для PikirLens")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.smoke:
        print(json.dumps(analyze_text("Приложение работает отлично"), ensure_ascii=False, indent=2))
        return
    get_model()
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"BERT API: http://{HOST}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
