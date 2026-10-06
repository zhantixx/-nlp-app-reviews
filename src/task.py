import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA


def prepare_sentiment_labels(df, neutral_rating=3):
    """Размечает тональность по рейтингу, исключая нейтральные отзывы."""
    df = df[df['rating'] != neutral_rating].copy()
    df['sentiment'] = df['rating'].apply(lambda r: 'positive' if r >= 4 else 'negative')
    return df


def train_sentiment_classifier(X, y):
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred)
    return clf, accuracy, report


def visualize_embeddings_tsne(model, words, title='t-SNE visualization'):
    """Визуализирует вектора заданных слов в 2D через t-SNE."""
    vectors = []
    valid_words = []
    for w in words:
        try:
            vectors.append(model.wv[w])
            valid_words.append(w)
        except KeyError:
            continue

    vectors = np.array(vectors)
    tsne = TSNE(n_components=2, random_state=42, perplexity=min(30, len(vectors) - 1))
    coords = tsne.fit_transform(vectors)
    return valid_words, coords


def find_similar_documents(query_vector, doc_vectors, df, top_n=5):
    """Находит наиболее похожие документы по косинусному сходству."""
    similarities = []
    for i, vec in enumerate(doc_vectors):
        norm_product = np.linalg.norm(query_vector) * np.linalg.norm(vec)
        if norm_product == 0:
            sim = 0
        else:
            sim = np.dot(query_vector, vec) / norm_product
        similarities.append(sim)
    top_indices = np.argsort(similarities)[::-1][:top_n]
    return df.iloc[top_indices][['text', 'rating']], [similarities[i] for i in top_indices]