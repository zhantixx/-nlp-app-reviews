import ast
import numpy as np
import pandas as pd
from collections import Counter
from scipy.stats import spearmanr
from gensim.models import Word2Vec, FastText

def load_sentences(df):
    """Готовит корпус в формате, который ждёт gensim: список списков токенов."""
    if isinstance(df['tokens'].iloc[0], str):
        df['tokens'] = df['tokens'].apply(ast.literal_eval)
    return df['tokens'].tolist()


def train_word2vec(sentences, vector_size=100, window=5, min_count=3, sg=1):
    model = Word2Vec(
        sentences=sentences,
        vector_size=vector_size,
        window=window,
        min_count=min_count,
        sg=sg,
        workers=4,
        epochs=20
    )
    return model


def train_fasttext(sentences, vector_size=100, window=5, min_count=3, sg=1):
    model = FastText(
        sentences=sentences,
        vector_size=vector_size,
        window=window,
        min_count=min_count,
        sg=sg,
        workers=4,
        epochs=20,
        min_n=3,
        max_n=6
    )
    return model


def most_similar_safe(model, word, topn=10):
    try:
        return model.wv.most_similar(word, topn=topn)
    except KeyError:
        return None


def document_vector(tokens, model):
    """Returns the mean embedding vector for one tokenized document."""
    vectors = []
    for token in tokens:
        try:
            vectors.append(model.wv[token])
        except KeyError:
            continue

    if not vectors:
        return np.zeros(model.vector_size)

    return np.mean(vectors, axis=0)


def build_document_vectors(df, model, token_column='tokens'):
    """Builds one averaged embedding vector per row of a dataframe."""
    tokens_series = df[token_column]
    if len(tokens_series) and isinstance(tokens_series.iloc[0], str):
        tokens_series = tokens_series.apply(ast.literal_eval)

    return np.vstack([document_vector(tokens, model) for tokens in tokens_series])


def get_top_vocabulary(sentences, top_n=200, min_len=3):
    all_words = [w for sent in sentences for w in sent if len(w) >= min_len]
    counter = Counter(all_words)
    return [w for w, c in counter.most_common(top_n)]


def compute_cooccurrence_similarity(sentences, vocab, window=5):
    vocab_set = set(vocab)
    cooc_counts = Counter()
    word_counts = Counter()

    for sent in sentences:
        sent_filtered = [w for w in sent if w in vocab_set]
        word_counts.update(sent_filtered)
        for i, w1 in enumerate(sent_filtered):
            for w2 in sent_filtered[max(0, i - window):i + window + 1]:
                if w1 != w2:
                    pair = tuple(sorted([w1, w2]))
                    cooc_counts[pair] += 1

    total = sum(word_counts.values())
    pmi_scores = {}
    for (w1, w2), cooc in cooc_counts.items():
        p_w1 = word_counts[w1] / total
        p_w2 = word_counts[w2] / total
        p_w1w2 = cooc / total
        pmi = np.log(p_w1w2 / (p_w1 * p_w2) + 1e-10)
        pmi_scores[(w1, w2)] = pmi

    return pmi_scores


def evaluate_against_corpus(model, pmi_scores, is_glove=False):
    model_scores = []
    corpus_scores = []

    for (w1, w2), pmi in pmi_scores.items():
        try:
            if is_glove:
                sim = model.similarity(w1, w2)
            else:
                sim = model.wv.similarity(w1, w2)
            model_scores.append(sim)
            corpus_scores.append(pmi)
        except KeyError:
            continue

    if len(model_scores) < 10:
        return None, len(model_scores)

    correlation, _ = spearmanr(model_scores, corpus_scores)
    return correlation, len(model_scores)


def evaluate_vocab_coverage(model, vocab, is_glove=False, is_fasttext=False):
    if is_fasttext:
        return len(vocab), len(vocab)

    found = 0
    for w in vocab:
        if is_glove:
            if w in model.key_to_index:
                found += 1
        else:
            if w in model.wv.key_to_index:
                found += 1
    return found, len(vocab)
def build_pairs_comparison_table(sentences, vocab, w2v_model, ft_model, glove_model=None, top_n=20):
    """
    Строит наглядную таблицу: пары слов + их похожесть по каждой модели + оценка из корпуса (PMI).
    Берёт top_n пар с наибольшим PMI (наиболее связанные по данным корпуса слова).
    """
    pmi_scores = compute_cooccurrence_similarity(sentences, vocab)

    # Сортируем пары по PMI — самые сильные связи по мнению корпуса наверху
    sorted_pairs = sorted(pmi_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    rows = []
    for (w1, w2), pmi in sorted_pairs:
        row = {'Слово 1': w1, 'Слово 2': w2, 'PMI (корпус)': round(pmi, 2)}

        try:
            row['Word2Vec'] = round(w2v_model.wv.similarity(w1, w2), 3)
        except KeyError:
            row['Word2Vec'] = 'нет слова'

        try:
            row['fastText'] = round(ft_model.wv.similarity(w1, w2), 3)
        except KeyError:
            row['fastText'] = 'нет слова'

        if glove_model is not None:
            try:
                row['GloVe'] = round(glove_model.similarity(w1, w2), 3)
            except KeyError:
                row['GloVe'] = 'нет слова'

        rows.append(row)

    return pd.DataFrame(rows)
