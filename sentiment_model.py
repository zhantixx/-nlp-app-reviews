"""Локальный вывод выбранной на 4-й неделе модели тональности."""

from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_ROOT / "models" / "week11_rubert_tiny2_selected"
MAX_LENGTH = 128
LABELS = ("Отрицательный", "Положительный")


def load_model():
    """Загрузить сохранённые веса и токенизатор без обращения к интернету."""
    if not (MODEL_DIR / "model.safetensors").is_file():
        raise FileNotFoundError(f"Не найдена сохранённая модель: {MODEL_DIR}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR, local_files_only=True
    ).eval()
    return tokenizer, model


def analyze_review(text: str, tokenizer, model) -> dict:
    """Вернуть класс и вероятности для одного отзыва."""
    clean_text = " ".join(text.split())
    if not clean_text:
        raise ValueError("Введите текст отзыва.")

    encoded = tokenizer(
        clean_text,
        return_tensors="pt",
        truncation=True,
        max_length=MAX_LENGTH,
    )
    token_count = int(encoded["attention_mask"].sum().item())
    with torch.inference_mode():
        logits = model(**encoded).logits[0]
        probabilities = torch.softmax(logits, dim=-1).cpu().tolist()

    by_label = {
        model.config.id2label[index]: float(probability)
        for index, probability in enumerate(probabilities)
    }
    if set(by_label) != set(LABELS):
        raise ValueError(f"Неожиданные классы модели: {sorted(by_label)}")
    prediction = max(LABELS, key=by_label.get)
    return {
        "Класс": prediction,
        "Уверенность": by_label[prediction],
        "Вероятность отрицательного": by_label["Отрицательный"],
        "Вероятность положительного": by_label["Положительный"],
        "Токенов": token_count,
        "Достигнут предел токенов": token_count >= MAX_LENGTH,
    }


def analyze_reviews_batch(texts: list[str], tokenizer, model, batch_size: int = 24) -> list[dict]:
    """Вычислить тональность нескольких отзывов за один проход по пакетам."""
    if not texts:
        return []
    clean_texts = [" ".join(text.split()) for text in texts]
    if any(not text for text in clean_texts):
        raise ValueError("Пустой отзыв в пакете.")
    if set(model.config.id2label.values()) != set(LABELS):
        raise ValueError("Неожиданные классы модели.")
    results = []
    for start in range(0, len(clean_texts), batch_size):
        encoded = tokenizer(
            clean_texts[start:start + batch_size],
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=MAX_LENGTH,
        )
        with torch.inference_mode():
            probabilities = torch.softmax(model(**encoded).logits, dim=-1).cpu().tolist()
        for row, mask in zip(probabilities, encoded["attention_mask"]):
            by_label = {
                model.config.id2label[index]: float(value)
                for index, value in enumerate(row)
            }
            prediction = max(LABELS, key=by_label.get)
            token_count = int(mask.sum().item())
            results.append({
                "Класс": prediction,
                "Уверенность": by_label[prediction],
                "Вероятность отрицательного": by_label["Отрицательный"],
                "Вероятность положительного": by_label["Положительный"],
                "Токенов": token_count,
                "Достигнут предел токенов": token_count >= MAX_LENGTH,
            })
    return results
