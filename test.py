import nltk, spacy, gensim, sklearn
nlp = spacy.load("ru_core_news_sm")
print("OK:", nlp("Привет, мир!"))