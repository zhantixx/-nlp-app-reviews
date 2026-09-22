import re
import string
from nltk.corpus import stopwords

RU_STOPWORDS = set(stopwords.words('russian'))
EN_STOPWORDS = set(stopwords.words('english'))


KK_STOPWORDS = {
    'және', 'мен', 'бен', 'пен', 'де', 'да', 'та', 'те',
    'бұл', 'осы', 'сол', 'ол', 'мына', 'әр', 'барлық',
    'үшін', 'туралы', 'кейін', 'алдында', 'арқылы',
    'мен', 'сен', 'ол', 'біз', 'сіз', 'олар',
    'бір', 'екі', 'емес', 'ғана', 'тек', 'әлі', 'енді',
    'қазір', 'өте', 'келесі', 'сондықтан', 'бірақ', 'немесе',
    'ма', 'ме', 'ба', 'бе', 'па', 'пе', 'ау', 'ей'
}

STOPWORDS_BY_LANG = {
    'ru': RU_STOPWORDS,
    'en': EN_STOPWORDS,
    'kk': KK_STOPWORDS,
}




def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'http\S+|www\.\S+', '', text)      # ссылки
    text = re.sub(r'[^\w\s]', ' ', text)                # пунктуация -> пробел
    text = re.sub(r'\d+', '', text)                     # цифры
    text = re.sub(r'\s+', ' ', text).strip()             # лишние пробелы
    return text


def tokenize(text):
    return text.split()


def remove_stopwords(tokens, lang):
    stopwords_set = STOPWORDS_BY_LANG.get(lang, set())
    return [t for t in tokens if t not in stopwords_set and len(t) > 1]


def preprocess_pipeline(text, lang):
    cleaned = clean_text(text)
    tokens = tokenize(cleaned)
    tokens = remove_stopwords(tokens, lang)
    return tokens