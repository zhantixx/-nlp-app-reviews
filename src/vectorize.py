from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer


def build_bow(texts, max_features=1000):
    vectorizer = CountVectorizer(max_features=max_features)
    matrix = vectorizer.fit_transform(texts)
    return matrix, vectorizer


def build_tfidf(texts, max_features=1000):
    vectorizer = TfidfVectorizer(max_features=max_features)
    matrix = vectorizer.fit_transform(texts)
    return matrix, vectorizer


def top_words_bow(matrix, vectorizer, n=20):
    sums = matrix.sum(axis=0).A1
    words_freq = list(zip(vectorizer.get_feature_names_out(), sums))
    return sorted(words_freq, key=lambda x: x[1], reverse=True)[:n]


def top_words_tfidf(matrix, vectorizer, n=20):
    sums = matrix.sum(axis=0).A1
    words_score = list(zip(vectorizer.get_feature_names_out(), sums))
    return sorted(words_score, key=lambda x: x[1], reverse=True)[:n]