"""Сайт для анализа русскоязычных отзывов по тональности и темам."""

from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
from html import escape
import json

import pandas as pd
import streamlit as st

from review_topics import classify_topic
from sentiment_model import analyze_review, analyze_reviews_batch, load_model
from store_reviews import fetch_store_reviews

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "data" / "processed" / "reviews_russian_clean.csv"
LOCAL_API = "http://127.0.0.1:8766/latest-analysis"
TEXT_COLUMNS = ("Текст", "текст", "text", "review", "отзыв", "content")


@st.cache_resource(show_spinner=False)
def load_cached_model():
    return load_model()


@st.cache_data(show_spinner=False)
def load_project_data():
    data = pd.read_csv(DATASET, usecols=["app", "text"])
    data = data[data["app"].isin(["Kaspi_ru", "WhatsApp_ru"])].copy()
    data["Приложение"] = data["app"].map({"Kaspi_ru": "Kaspi", "WhatsApp_ru": "WhatsApp"})
    return data.rename(columns={"text": "Текст"})[["Приложение", "Текст"]].reset_index(drop=True)


def prepare_reviews(data, text_column, app_column=None):
    result = pd.DataFrame({"Текст": data[text_column].fillna("").astype(str).str.strip()})
    result["Приложение"] = data[app_column].fillna("Не указано").astype(str) if app_column else "Не указано"
    result = result[result["Текст"].str.len().between(1, 2000)].copy()
    return result[["Приложение", "Текст"]].reset_index(drop=True)


def analyze_many(data, progress):
    tokenizer, model = load_cached_model()
    records = []
    total = len(data)
    for start in range(0, total, 100):
        part = data.iloc[start:start + 100]
        predictions = analyze_reviews_batch(part["Текст"].tolist(), tokenizer, model)
        for row, prediction in zip(part.itertuples(index=False), predictions):
            records.append({
                "Приложение": row[0], "Текст": row[1],
                "Тональность": prediction["Класс"],
                "Тема": classify_topic(row[1]),
                "Уверенность": prediction["Уверенность"],
            })
        progress.progress(min(start + len(part), total) / total,
                          text=f"Обработано {min(start + len(part), total)} из {total}")
    return pd.DataFrame(records)


def fetch_page_reviews():
    with urlopen(LOCAL_API, timeout=8) as response:
        reviews = json.load(response).get("reviews", [])
    return pd.DataFrame([{
        "Приложение": "Открытая страница", "Текст": item["text"],
        "Тональность": "Положительный" if item["sentiment"] == "positive" else "Отрицательный",
        "Тема": item["topic"], "Уверенность": item["confidence"],
    } for item in reviews])


def bar_html(counts, color):
    maximum = max(counts.values) if len(counts) else 1
    rows = []
    for label, amount in counts.items():
        width = max(2, amount / maximum * 100)
        rows.append(
            f'<div class="chartRow"><div class="chartLabel">{escape(str(label))}</div>'
            f'<div class="chartTrack"><div class="chartFill" style="width:{width:.1f}%;background:{color}"></div></div>'
            f'<strong>{amount}</strong></div>'
        )
    return '<div class="chartBox">' + ''.join(rows) + '</div>'


def section_title_html(number: str, title: str, detail: str) -> str:
    return (
        f'<div class="sectionTitle"><span class="sectionNumber">{number}</span>'
        f'<div><h2>{escape(title)}</h2><p>{escape(detail)}</p></div></div>'
    )


def summary_html(total: int, positive: int) -> str:
    negative = total - positive
    return f'''<div class="summaryGrid">
      <div class="summaryCard"><span>Всего отзывов</span><strong>{total:,}</strong><small>Обработано моделью</small></div>
      <div class="summaryCard positive"><span>Положительных</span><strong>{positive:,}</strong><small>{positive / total:.0%} от всех отзывов</small></div>
      <div class="summaryCard negative"><span>Отрицательных</span><strong>{negative:,}</strong><small>{negative / total:.0%} от всех отзывов</small></div>
    </div>'''


def review_table_html(data: pd.DataFrame) -> str:
    rows = []
    for number, app, text, sentiment, topic, confidence in data.itertuples(index=False, name=None):
        tone_class = "good" if sentiment == "Положительный" else "bad"
        rows.append(
            f'<tr><td class="rowNumber">{number}</td><td>{escape(str(app))}</td>'
            f'<td class="reviewText">{escape(str(text))}</td>'
            f'<td><span class="toneBadge {tone_class}">{escape(str(sentiment))}</span></td>'
            f'<td><span class="topicBadge">{escape(str(topic))}</span></td>'
            f'<td>{escape(str(confidence))}</td></tr>'
        )
    return (
        '<div class="tableWrap"><table class="reviewsTable"><thead><tr>'
        '<th>№</th><th>Приложение</th><th>Текст отзыва</th><th>Тональность</th>'
        '<th>Тема</th><th>Уверенность</th></tr></thead><tbody>'
        + ''.join(rows) + '</tbody></table></div>'
    )


st.set_page_config(page_title="PikirLens — анализ отзывов", page_icon="💬", layout="wide")
st.markdown(f"<style>{(ROOT / 'site_style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
st.markdown("""
<div class="hero">
  <div class="heroContent">
    <div class="brandLine"><span class="brandMark">✦</span> PIKIRLENS · АНАЛИТИКА ОТЗЫВОВ</div>
    <h1>Анализ отзывов <em>приложения</em></h1>
    <p>Добавьте ссылку из Google Play или App Store, загрузите CSV или выберите отзывы из датасета.</p>
  </div>
</div>
""", unsafe_allow_html=True)

all_tab, single_tab = st.tabs(["Все отзывы", "Один отзыв"])
with all_tab:
    with st.container(border=True):
        st.markdown(section_title_html("01", "Выберите источник отзывов", "Вставьте ссылку на приложение или используйте свои данные"), unsafe_allow_html=True)
        source = st.radio("Источник отзывов", ["Ссылка на приложение", "Датасет проекта", "Открытая страница", "Загрузить CSV"], horizontal=True, label_visibility="collapsed")
        data = None
        if source == "Ссылка на приложение":
            store_url = st.text_input(
                "Ссылка на приложение",
                placeholder="https://play.google.com/store/apps/details?id=kz.kaspi.mobile",
            )
            apple_link = (urlparse(store_url.strip()).hostname or "").lower() == "apps.apple.com"
            store_country = "Казахстан"
            store_left, store_right = st.columns(2)
            with store_left:
                store_count = st.number_input("Сколько последних отзывов запросить", min_value=1,
                                              max_value=500 if apple_link else 2000, value=200, step=100)
            with store_right:
                if apple_link:
                    apple_region = urlparse(store_url.strip()).path.strip("/").split("/")[0].upper()
                    st.text_input("Страна App Store из ссылки", value=apple_region, disabled=True)
                else:
                    store_country = st.selectbox("Страна Google Play", ["Казахстан", "Россия"])
            st.caption("Поддерживаются ссылки Google Play и App Store. Сайт запрашивает последние доступные отзывы и оставляет русскоязычные; их может быть меньше указанного числа.")
            if st.button("Получить и анализировать отзывы", type="primary"):
                try:
                    with st.spinner("Получаем отзывы из магазина…"):
                        data, fetched, market = fetch_store_reviews(store_url, store_count,
                                                                      "kz" if store_country == "Казахстан" else "ru")
                    if data.empty:
                        if fetched == 0:
                            st.warning(f"{market}: в выбранной стране публичные отзывы не найдены. Для App Store попробуйте ссылку с другим кодом страны, например /ru/.")
                        else:
                            st.warning(f"{market}: получено {fetched} отзывов, но русскоязычных текстов для анализа не найдено.")
                    else:
                        st.caption(f"{market}: получено {fetched}. Для анализа: {len(data)} русскоязычных отзывов.")
                        progress = st.progress(0, text="Загружаем модель…")
                        result = analyze_many(data, progress)
                        progress.empty()
                        st.session_state["analysis"] = result
                        st.session_state["analysis_source"] = source
                        st.session_state["store_url"] = store_url
                except ValueError as exc:
                    st.warning(str(exc))
                except Exception as exc:
                    st.error(f"Не удалось получить или проанализировать отзывы: {exc}")
        elif source == "Открытая страница":
            st.info("Откройте страницу с отзывами, соберите их через расширение PikirLens, затем нажмите кнопку ниже. Локальный сервер должен работать.")
            if st.button("Загрузить отзывы со страницы", type="primary"):
                try:
                    data = fetch_page_reviews()
                    if data.empty:
                        st.warning("Расширение ещё не передало отзывы. Нажмите в нём «Собрать и разделить отзывы».")
                    else:
                        st.session_state["analysis"] = data
                        st.session_state["analysis_source"] = source
                except Exception as exc:
                    st.error(f"Не удалось получить отзывы от локального сервера: {exc}")
        elif source == "Датасет проекта":
            try:
                data = load_project_data()
                st.caption(f"В проекте {len(data):,} русскоязычных отзывов Kaspi и WhatsApp. Полный анализ может занять несколько минут.")
                amount = st.number_input("Сколько отзывов проанализировать", min_value=1, max_value=len(data),
                                         value=min(200, len(data)), step=100)
                data = data.head(amount)
            except Exception as exc:
                st.error(f"Не удалось открыть датасет: {exc}")
        else:
            uploaded = st.file_uploader("CSV с отзывами", type="csv")
            if uploaded is not None:
                try:
                    raw = uploaded.getvalue()
                    try:
                        frame = pd.read_csv(BytesIO(raw), encoding="utf-8-sig")
                    except UnicodeDecodeError:
                        frame = pd.read_csv(BytesIO(raw), encoding="cp1251")
                    default = next((col for col in TEXT_COLUMNS if col in frame.columns), frame.columns[0])
                    text_column = st.selectbox("Столбец с текстом отзыва", frame.columns.tolist(),
                                               index=frame.columns.get_loc(default))
                    app_column = st.selectbox("Столбец с названием приложения",
                                               ["Не указан"] + [col for col in frame.columns if col != text_column])
                    data = prepare_reviews(frame, text_column, None if app_column == "Не указан" else app_column)
                    st.caption(f"Для анализа подготовлено {len(data)} непустых отзывов длиной до 2000 символов.")
                except Exception as exc:
                    st.error(f"Не удалось прочитать CSV: {exc}")
        if source in ("Датасет проекта", "Загрузить CSV") and data is not None and not data.empty:
            if st.button("Анализировать отзывы", type="primary"):
                try:
                    progress = st.progress(0, text="Загружаем модель…")
                    result = analyze_many(data, progress)
                    progress.empty()
                    st.session_state["analysis"] = result
                    st.session_state["analysis_source"] = source
                except Exception as exc:
                    st.error(f"Не удалось выполнить анализ: {exc}")

    results = st.session_state.get("analysis") if st.session_state.get("analysis_source") == source else None
    if source == "Ссылка на приложение" and st.session_state.get("store_url") != store_url:
        results = None
    if results is not None and not results.empty:
        st.markdown(section_title_html("02", "Обзор отзывов", "Краткая картина по обработанным текстам"), unsafe_allow_html=True)
        positive = int((results["Тональность"] == "Положительный").sum())
        st.markdown(summary_html(len(results), positive), unsafe_allow_html=True)
        left, right = st.columns(2)
        with left:
            st.markdown('<div class="chartHeading peach"><i></i> Тональность</div>', unsafe_allow_html=True)
            st.markdown(bar_html(results["Тональность"].value_counts(), "#f2a374"), unsafe_allow_html=True)
        with right:
            st.markdown('<div class="chartHeading"><i></i> Темы отзывов</div>', unsafe_allow_html=True)
            st.markdown(bar_html(results["Тема"].value_counts(), "#6bc4a9"), unsafe_allow_html=True)
        st.markdown(section_title_html("03", "Список отзывов", "Найдите нужную тему или конкретное слово"), unsafe_allow_html=True)
        filter_one, filter_two, filter_three = st.columns([1, 1, 1.3])
        with filter_one:
            sentiment = st.selectbox("Тональность", ["Все"] + sorted(results["Тональность"].unique().tolist()))
        with filter_two:
            topic = st.selectbox("Тема", ["Все"] + sorted(results["Тема"].unique().tolist()))
        with filter_three:
            search = st.text_input("Поиск по тексту", placeholder="Например: оплата")
        shown = results
        if sentiment != "Все":
            shown = shown[shown["Тональность"] == sentiment]
        if topic != "Все":
            shown = shown[shown["Тема"] == topic]
        if search:
            shown = shown[shown["Текст"].str.contains(search, case=False, regex=False, na=False)]
        page_count = max(1, (len(shown) + 99) // 100)
        page = st.number_input("Страница таблицы", min_value=1, max_value=page_count, value=1)
        display = shown.iloc[(page - 1) * 100:page * 100].copy().reset_index(drop=True)
        display.insert(0, "№", (page - 1) * 100 + display.index + 1)
        display["Уверенность"] = display["Уверенность"].map(lambda value: f"{value:.1%}")
        st.markdown(f'<div class="listMeta"><span>Показано: {len(display)} из {len(shown)} после фильтров</span><span>Всего: {len(results)}</span></div>', unsafe_allow_html=True)
        st.markdown(review_table_html(display), unsafe_allow_html=True)
        st.download_button("Скачать результаты CSV", data=results.to_csv(index=False).encode("utf-8-sig"),
                           file_name="pikir_lens_reviews.csv", mime="text/csv")
        st.caption("Тональность определяет BERT. Тема назначается по ключевым словам; один отзыв получает одну основную тему.")

with single_tab:
    with st.container(border=True):
        st.markdown(section_title_html("01", "Проверить один отзыв", "Введите текст и посмотрите прогноз BERT"), unsafe_allow_html=True)
        with st.form("review_form"):
            review = st.text_area("Текст отзыва", placeholder="Например: Приложение удобное, всё работает быстро.",
                                  height=140, max_chars=2000)
            submitted = st.form_submit_button("Анализировать", type="primary", use_container_width=True)
        if submitted:
            if not review.strip():
                st.warning("Введите текст отзыва.")
            else:
                try:
                    tokenizer, model = load_cached_model()
                    result = analyze_review(review, tokenizer, model)
                    st.subheader("Результат анализа")
                    if result["Класс"] == "Положительный":
                        st.success("Положительный отзыв")
                    else:
                        st.error("Отрицательный отзыв")
                    left, right = st.columns(2)
                    left.metric("Уверенность модели", f"{result['Уверенность']:.1%}")
                    right.metric("Основная тема", classify_topic(review))
                    st.write(f"Положительный — {result['Вероятность положительного']:.1%}")
                    st.progress(result["Вероятность положительного"])
                    st.write(f"Отрицательный — {result['Вероятность отрицательного']:.1%}")
                    st.progress(result["Вероятность отрицательного"])
                    if result["Достигнут предел токенов"]:
                        st.info("Длинный текст мог быть сокращён до первых 128 токенов.")
                except Exception as exc:
                    st.error(f"Не удалось выполнить анализ: {exc}")
