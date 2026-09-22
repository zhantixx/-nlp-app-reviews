import spacy
import re
from nltk.stem import PorterStemmer, SnowballStemmer

nlp_ru = spacy.load('ru_core_news_sm')
nlp_en = spacy.load('en_core_web_sm')

porter = PorterStemmer()
snowball_ru = SnowballStemmer('russian')


def lemmatize_spacy(text, lang):
    if lang == 'ru':
        doc = nlp_ru(text)
    elif lang == 'en':
        doc = nlp_en(text)
    else:
        return None
    return [token.lemma_ for token in doc if not token.is_space]


def pos_tags_spacy(text, lang):
    if lang == 'ru':
        doc = nlp_ru(text)
    elif lang == 'en':
        doc = nlp_en(text)
    else:
        return None
    return [(token.text, token.pos_, token.morph.get('Case'), token.morph.get('Number')) for token in doc]



def stem_nltk(tokens, lang):
    if lang == 'ru':
        return [snowball_ru.stem(t) for t in tokens]
    elif lang == 'en':
        return [porter.stem(t) for t in tokens]
    else:
        return None



KAZAKH_SUFFIXES = [
    'лармен', 'лерімен', 'дармен', 'дерімен',
    'ларда', 'лерде', 'дарда', 'дерде',
    'дан', 'ден', 'тан', 'тен', 'нан', 'нен',
    'ға', 'ге', 'қа', 'ке', 'на', 'не',
    'ны', 'ні', 'ды', 'ді', 'ты', 'ті',
    'лар', 'лер', 'дар', 'дер', 'тар', 'тер',
    'ым', 'ім', 'м',
    'ың', 'ің',
    'сы', 'сі',
]

def stem_kazakh_simple(word):
    for suffix in sorted(KAZAKH_SUFFIXES, key=len, reverse=True):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)]
    return word


def stem_kazakh(tokens):
    return [stem_kazakh_simple(t) for t in tokens]