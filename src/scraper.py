import time
import pandas as pd
from langdetect import detect, DetectorFactory
from google_play_scraper import reviews, Sort
from app_store_scraper import AppStore

# Фиксируем seed, чтобы langdetect давал одинаковый результат при повторном запуске
DetectorFactory.seed = 0

GOOGLE_PLAY_APPS = {
    'Kaspi': {'package': 'kz.kaspi.mobile', 'lang': 'ru', 'country': 'kz'},
    'WhatsApp': {'package': 'com.whatsapp', 'lang': 'en', 'country': 'us'},
}

APP_STORE_APPS = {
    'Minecraft': {'app_name': 'minecraft-play-with-friends', 'app_id': '479516143', 'country': 'us'},
    'ClashRoyale': {'app_name': 'clash-royale', 'app_id': '1053012308', 'country': 'us'},
}


def safe_detect(text):
    """Определяет язык текста, возвращает 'unknown' если не получилось."""
    try:
        text = str(text).strip()
        if len(text) < 3:
            return 'unknown'
        return detect(text)
    except Exception:
        return 'unknown'


def scrape_google_play():
    all_reviews = []
    for app_name, cfg in GOOGLE_PLAY_APPS.items():
        print(f'Google Play: {app_name}...')
        result, _ = reviews(
            cfg['package'],
            lang=cfg['lang'],
            country=cfg['country'],
            sort=Sort.NEWEST,
            count=2000
        )
        for r in result:
            all_reviews.append({
                'app': app_name,
                'platform': 'google_play',
                'text': r['content'],
                'rating': r['score'],
                'date': r['at']
            })
        time.sleep(1)
    return pd.DataFrame(all_reviews)


def scrape_app_store():
    all_reviews = []
    for app_name, cfg in APP_STORE_APPS.items():
        print(f'App Store: {app_name}...')
        app = AppStore(country=cfg['country'], app_name=cfg['app_name'], app_id=cfg['app_id'])
        app.review(how_many=2000)
        for r in app.reviews:
            all_reviews.append({
                'app': app_name,
                'platform': 'app_store',
                'text': r['review'],
                'rating': r['rating'],
                'date': r['date']
            })
        time.sleep(1)
    return pd.DataFrame(all_reviews)


def add_language_column(df):
    print('Определяю язык отзывов (может занять пару минут)...')
    df['detected_lang'] = df['text'].apply(safe_detect)
    return df


if __name__ == '__main__':
    # 1. Собираем данные
    gp_df = scrape_google_play()
    as_df = scrape_app_store()
    combined = pd.concat([gp_df, as_df], ignore_index=True)

    # 2. Определяем язык каждого отзыва
    combined = add_language_column(combined)

    # 3. Сохраняем общий файл (обязательно utf-8-sig, чтобы Excel не ломал кириллицу/казахский)
    combined.to_csv('data/raw/reviews_all.csv', index=False, encoding='utf-8-sig')
    print(f'\nВсего собрано: {len(combined)} отзывов')

    # 4. Статистика по языкам
    print('\nРаспределение по определённому языку:')
    print(combined['detected_lang'].value_counts())

    # 5. Сохраняем отдельные файлы по ключевым языкам
    for lang_code, label in [('kk', 'kazakh'), ('ru', 'russian'), ('en', 'english')]:
        subset = combined[combined['detected_lang'] == lang_code]
        if len(subset) > 0:
            path = f'data/raw/reviews_{label}.csv'
            subset.to_csv(path, index=False, encoding='utf-8-sig')
            print(f'{label}: {len(subset)} отзывов -> {path}')

    # 6. Остальное (unknown + другие языки) — для контроля
    other = combined[~combined['detected_lang'].isin(['kk', 'ru', 'en'])]
    other.to_csv('data/raw/reviews_other_lang.csv', index=False, encoding='utf-8-sig')
    print(f'Прочие/неопределённые: {len(other)} отзывов -> data/raw/reviews_other_lang.csv')