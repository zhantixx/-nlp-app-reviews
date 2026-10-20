import argparse
import ast
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
from gensim.models import FastText, Word2Vec
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.embeddings import build_document_vectors, document_vector
from src.preprocessing import preprocess_pipeline
from src.task import prepare_sentiment_labels

HOST = "127.0.0.1"
PORT = 8765

STATE = {}


def _load_model(model_name):
    if model_name in STATE:
        return STATE[model_name]

    if model_name == "fasttext":
        model = FastText.load(str(ROOT / "models" / "ru_fasttext.model"))
    else:
        model_name = "word2vec"
        model = Word2Vec.load(str(ROOT / "models" / "ru_word2vec.model"))

    STATE[model_name] = model
    return model


def _bootstrap(model_name="word2vec"):
    cache_key = f"pipeline:{model_name}"
    if cache_key in STATE:
        return STATE[cache_key]

    df = pd.read_csv(ROOT / "data" / "processed" / "reviews_russian_clean.csv", encoding="utf-8-sig")
    df["tokens"] = df["tokens"].apply(ast.literal_eval)

    sentiment_df = prepare_sentiment_labels(df)
    model = _load_model(model_name)
    vectors = build_document_vectors(sentiment_df, model)
    labels = sentiment_df["sentiment"].values

    x_train, _, y_train, _ = train_test_split(
        vectors,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )
    classifier = LogisticRegression(max_iter=1000)
    classifier.fit(x_train, y_train)

    STATE[cache_key] = {
        "df": df,
        "sentiment_df": sentiment_df,
        "model": model,
        "doc_vectors": build_document_vectors(df, model),
        "classifier": classifier,
    }
    return STATE[cache_key]


def analyze_text(text, model_name="word2vec", top_n=5):
    pipeline = _bootstrap(model_name)
    tokens = preprocess_pipeline(text, "ru")
    query_vector = document_vector(tokens, pipeline["model"])

    probabilities = pipeline["classifier"].predict_proba([query_vector])[0]
    classes = pipeline["classifier"].classes_
    sentiment = classes[int(np.argmax(probabilities))]
    scores = {cls: float(probabilities[i]) for i, cls in enumerate(classes)}

    similarities = cosine_similarity([query_vector], pipeline["doc_vectors"])[0]
    top_indices = np.argsort(similarities)[::-1][:top_n]
    similar = []
    for idx in top_indices:
        row = pipeline["df"].iloc[int(idx)]
        similar.append(
            {
                "score": float(similarities[int(idx)]),
                "text": str(row["text"]),
                "rating": int(row["rating"]),
                "app": str(row["app"]),
            }
        )

    return {
        "model": model_name,
        "tokens": tokens,
        "sentiment": sentiment,
        "scores": scores,
        "similar": similar,
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json({"ok": True})

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            self._send_json({"ok": True, "service": "nlp-app-reviews"})
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/analyze":
            self._send_json({"error": "Not found"}, status=404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            text = str(payload.get("text", "")).strip()
            model_name = str(payload.get("model", "word2vec")).lower()
            top_n = int(payload.get("top_n", 5))

            if not text:
                self._send_json({"error": "Text is empty"}, status=400)
                return

            result = analyze_text(text, model_name=model_name, top_n=top_n)
            self._send_json(result)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=500)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description="Local API for the browser extension.")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--model", choices=["word2vec", "fasttext"], default="word2vec")
    parser.add_argument("--smoke", action="store_true", help="Run a quick prediction and exit.")
    args = parser.parse_args()

    if args.smoke:
        result = analyze_text("добавьте темный режим", model_name=args.model, top_n=3)
        print(json.dumps(result, ensure_ascii=False, indent=2)[:2000])
        return

    _bootstrap(args.model)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Server is running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()

