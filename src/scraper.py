import os
import time
import pandas as pd
import fasttext
from google_play_scraper import reviews, Sort
from app_store_scraper import AppStore


# ==========================================
# НАСТРОЙКИ ПРИЛОЖЕНИЙ
# ==========================================

GOOGLE_PLAY_APPS = {
    'Kaspi_ru': {'package': 'kz.kaspi.mobile', 'lang': 'ru', 'country': 'kz'},
    'Kaspi_kk': {'package': 'kz.kaspi.mobile', 'lang': 'kk', 'country': 'kz'},
    'WhatsApp_ru': {'package': 'com.whatsapp', 'lang': 'ru', 'country': 'kz'},
    'Duolingo_en': {'package': 'com.duolingo', 'lang': 'en', 'country': 'us'},
    'PayPal_en': {'package': 'com.paypal.android.p2pmobile', 'lang': 'en', 'country': 'us'},
}

APP_STORE_APPS = {
    'Minecraft': {'app_name': 'minecraft-play-with-friends', 'app_id': '479516143', 'country': 'us'},
    'ClashRoyale': {'app_name': 'clash-royale', 'app_id': '1053012308', 'country': 'us'},
}

REVIEWS_COUNT = 10000

KAZAKH_SPECIFIC_LETTERS = set('әғқңөұүі') | {'\u04bb'}

# ==========================================
# ПУТИ — независимы от того, откуда запускается скрипт
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, '..', 'models', 'lid.176.bin')
OUTPUT_DIR = os.path.join(BASE_DIR, '..', 'data', 'raw')
os.makedirs(OUTPUT_DIR, exist_ok=True)

LANG_MODEL = fasttext.load_model(MODEL_PATH)


# ==========================================
# СБОР ОТЗЫВОВ
# ==========================================

def scrape_google_play():
    all_reviews = []
    for app_name, cfg in GOOGLE_PLAY_APPS.items():
        print(f'Google Play: {app_name}...')
        result, _ = reviews(
            cfg['package'],
            lang=cfg['lang'],
            country=cfg['country'],
            sort=Sort.NEWEST,
            count=REVIEWS_COUNT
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
        try:
            app = AppStore(country=cfg['country'], app_name=cfg['app_name'], app_id=cfg['app_id'])
            app.review(how_many=REVIEWS_COUNT)
            for r in app.reviews:
                all_reviews.append({
                    'app': app_name,
                    'platform': 'app_store',
                    'text': r['review'],
                    'rating': r['rating'],
                    'date': r['date']
                })
        except Exception as e:
            print(f'  App Store для {app_name} не сработал: {e}')
        time.sleep(1)
    return pd.DataFrame(all_reviews)


# ==========================================
# ОПРЕДЕЛЕНИЕ ЯЗЫКА
# ==========================================

def detect_language(text):
    text = str(text).replace('\n', ' ').strip()
    if len(text) < 3:
        return 'unknown'

    if any(ch in text.lower() for ch in KAZAKH_SPECIFIC_LETTERS):
        return 'kk'

    try:
        prediction = LANG_MODEL.predict(text, k=1)
        lang_code = prediction[0][0].replace('__label__', '')
        confidence = prediction[1][0]
        if confidence < 0.3:
            return 'unknown'
        return lang_code
    except Exception:
        return 'unknown'


def add_language_column(df):
    print('Определяю язык отзывов...')
    df['detected_lang'] = df['text'].apply(detect_language)
    return df


# ==========================================
# ОСНОВНОЙ ПАЙПЛАЙН
# ==========================================

if __name__ == '__main__':
    gp_df = scrape_google_play()
    as_df = scrape_app_store()
    combined = pd.concat([gp_df, as_df], ignore_index=True)

    combined = add_language_column(combined)

    combined.to_csv(os.path.join(OUTPUT_DIR, 'reviews_all.csv'), index=False, encoding='utf-8-sig')
    print(f'\nВсего собрано: {len(combined)} отзывов')

    print('\nРаспределение по определённому языку:')
    print(combined['detected_lang'].value_counts())

    for lang_code, label in [('kk', 'kazakh'), ('ru', 'russian'), ('en', 'english')]:
        subset = combined[combined['detected_lang'] == lang_code]
        if len(subset) > 0:
            path = os.path.join(OUTPUT_DIR, f'reviews_{label}.csv')
            subset.to_csv(path, index=False, encoding='utf-8-sig')
            print(f'{label}: {len(subset)} отзывов -> {path}')

    other = combined[~combined['detected_lang'].isin(['kk', 'ru', 'en'])]
    other.to_csv(os.path.join(OUTPUT_DIR, 'reviews_other_lang.csv'), index=False, encoding='utf-8-sig')
    print(f'Прочие/неопределённые: {len(other)} отзывов -> {os.path.join(OUTPUT_DIR, "reviews_other_lang.csv")}')