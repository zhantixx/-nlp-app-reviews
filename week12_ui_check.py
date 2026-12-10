"""Проверка Streamlit-интерфейса и сохранение пяти скриншотов."""

import csv
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

from sentiment_model import analyze_review, load_model


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs" / "week12_nlp_app"
SCREENSHOTS = OUTPUT / "screenshots"
URL = "http://127.0.0.1:8501"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

CASES = [
    (1, "Положительный отзыв Kaspi", "В Kaspi быстро перевёл деньги и сразу увидел чек, пользоваться удобно."),
    (2, "Отрицательный отзыв Kaspi", "После обновления Kaspi зависает при оплате, перевод отправить не получается."),
    (3, "Положительный отзыв WhatsApp", "В WhatsApp звонки проходят чётко, сообщения доставляются мгновенно."),
    (4, "Отрицательный отзыв WhatsApp", "WhatsApp постоянно вылетает, уведомления не приходят и звонки обрываются."),
    (5, "Смешанный отзыв Kaspi", "Интерфейс Kaspi удобный, но после последнего обновления приложение иногда тормозит."),
]


def main():
    if not CHROME.exists():
        raise FileNotFoundError(f"Не найден Chrome: {CHROME}")
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(ROOT / "data" / "raw" / "reviews_russian.csv")
    known = set(raw["text"].dropna().astype(str).str.strip().str.casefold())
    tokenizer, model = load_model()
    records = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=str(CHROME), headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)
        try:
            page.goto(URL, wait_until="domcontentloaded", timeout=30_000)
            page.get_by_role("heading", name="Анализ отзывов").wait_for(timeout=30_000)

            for number, scenario, text in CASES:
                assert text.strip().casefold() not in known, f"Текст {number} уже есть в CSV"
                expected = analyze_review(text, tokenizer, model)
                page.get_by_label("Текст отзыва").fill(text)
                page.get_by_role("button", name="Анализировать").click()
                page.get_by_role("heading", name="Результат анализа").wait_for(timeout=90_000)
                page.get_by_text("Предсказанный класс").wait_for(timeout=30_000)
                page.get_by_text("Уверенность модели").wait_for(timeout=30_000)
                page.get_by_text(expected["Класс"], exact=True).first.wait_for(timeout=30_000)
                shown_confidence = f'{expected["Уверенность"]:.1%}'
                page.get_by_text(shown_confidence, exact=True).wait_for(timeout=30_000)
                screenshot_name = f"test_{number:02d}.png"
                page.screenshot(path=str(SCREENSHOTS / screenshot_name), full_page=True)
                records.append({
                    "№": number,
                    "Сценарий": scenario,
                    "Новый текст": text,
                    "Класс": expected["Класс"],
                    "Уверенность": round(expected["Уверенность"], 4),
                    "Вероятность положительного": round(expected["Вероятность положительного"], 4),
                    "Вероятность отрицательного": round(expected["Вероятность отрицательного"], 4),
                    "Скриншот": screenshot_name,
                })
                print(f"{number}/5 {scenario}: {expected['Класс']} ({shown_confidence})")
        finally:
            browser.close()

    with (OUTPUT / "control_tests.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print("Сохранено:", OUTPUT)


if __name__ == "__main__":
    main()
