"""Загрузка русскоязычных отзывов по ссылке магазина приложений."""

import re
from urllib.parse import parse_qs, urlparse

import pandas as pd
from google_play_scraper import Sort, reviews
from langdetect import DetectorFactory, LangDetectException, detect
import requests


PLAY_HOSTS = {"play.google.com"}
APPLE_HOSTS = {"apps.apple.com"}
PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$")
APPLE_ID_RE = re.compile(r"/id(\d+)(?:/|$)")
CYRILLIC_RE = re.compile(r"[а-яё]", re.IGNORECASE)
DetectorFactory.seed = 0


def parse_google_play_url(url: str) -> str:
    """Принять только публичную страницу приложения Google Play."""
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in PLAY_HOSTS:
        raise ValueError("Вставьте ссылку вида https://play.google.com/store/apps/details?id=...")
    if parsed.path.rstrip("/") != "/store/apps/details":
        raise ValueError("Нужна ссылка на страницу приложения в Google Play.")
    package = parse_qs(parsed.query).get("id", [""])[0]
    if not PACKAGE_RE.fullmatch(package):
        raise ValueError("В ссылке не найден корректный идентификатор приложения.")
    return package


def parse_app_store_url(url: str) -> tuple[str, str]:
    """Вернуть страну и числовой ID из ссылки App Store."""
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in APPLE_HOSTS:
        raise ValueError("Вставьте ссылку вида https://apps.apple.com/ru/app/.../id310633997")
    parts = parsed.path.strip("/").split("/")
    match = APPLE_ID_RE.search(parsed.path)
    if len(parts) < 3 or not re.fullmatch(r"[a-z]{2}", parts[0].lower()) or parts[1] != "app" or not match:
        raise ValueError("Нужна ссылка на страницу приложения в App Store.")
    return parts[0].lower(), match.group(1)


def is_russian_review(text: str) -> bool:
    """Отсеять отзывы на других языках перед русскоязычной моделью."""
    if len(CYRILLIC_RE.findall(text)) < 3:
        return False
    try:
        return detect(text) == "ru"
    except LangDetectException:
        return False


def fetch_google_play_reviews(url: str, count: int, country: str = "kz") -> tuple[pd.DataFrame, int]:
    package = parse_google_play_url(url)
    if not 1 <= count <= 2000:
        raise ValueError("Можно запросить от 1 до 2000 последних отзывов.")
    if country not in {"kz", "ru"}:
        raise ValueError("Поддерживаются Казахстан и Россия.")
    items, _ = reviews(package, lang="ru", country=country, sort=Sort.NEWEST, count=count)
    seen = set()
    records = []
    for item in items:
        text = " ".join(str(item.get("content") or "").split())
        if not 1 <= len(text) <= 2000 or text in seen or not is_russian_review(text):
            continue
        seen.add(text)
        records.append({"Приложение": package, "Текст": text})
    return pd.DataFrame(records, columns=["Приложение", "Текст"]), len(items)


def fetch_app_store_reviews(url: str, count: int) -> tuple[pd.DataFrame, int]:
    country, app_id = parse_app_store_url(url)
    if not 1 <= count <= 500:
        raise ValueError("Для App Store можно запросить от 1 до 500 последних отзывов.")
    items = []
    for page in range(1, min(10, (count + 49) // 50) + 1):
        feed_url = (
            f"https://itunes.apple.com/{country}/rss/customerreviews/"
            f"page={page}/id={app_id}/sortby=mostrecent/json"
        )
        response = requests.get(feed_url, timeout=20, headers={"User-Agent": "PikirLens/1.0"})
        response.raise_for_status()
        page_items = response.json().get("feed", {}).get("entry", [])
        if not page_items:
            break
        if isinstance(page_items, dict):
            page_items = [page_items]
        items.extend(page_items)
        if len(items) >= count:
            break
    items = items[:count]
    seen = set()
    records = []
    for item in items:
        text = " ".join(str(item.get("content", {}).get("label") or "").split())
        if not 1 <= len(text) <= 2000 or text in seen or not is_russian_review(text):
            continue
        seen.add(text)
        records.append({"Приложение": app_id, "Текст": text})
    return pd.DataFrame(records, columns=["Приложение", "Текст"]), len(items)


def fetch_store_reviews(url: str, count: int, country: str = "kz") -> tuple[pd.DataFrame, int, str]:
    host = (urlparse(url.strip()).hostname or "").lower()
    if host in PLAY_HOSTS:
        data, fetched = fetch_google_play_reviews(url, count, country)
        return data, fetched, "Google Play"
    if host in APPLE_HOSTS:
        data, fetched = fetch_app_store_reviews(url, count)
        return data, fetched, "App Store"
    raise ValueError("Поддерживаются ссылки Google Play и App Store.")
