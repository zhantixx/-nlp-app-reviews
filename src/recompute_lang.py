import pandas as pd
from scraper import detect_language

df = pd.read_csv('../data/raw/reviews_all.csv', encoding='utf-8-sig')
df['detected_lang'] = df['text'].apply(detect_language)
df.to_csv('../data/raw/reviews_all.csv', index=False, encoding='utf-8-sig')

print(df['detected_lang'].value_counts())

for lang_code, label in [('kk', 'kazakh'), ('ru', 'russian'), ('en', 'english')]:
    subset = df[df['detected_lang'] == lang_code]
    subset.to_csv(f'../data/raw/reviews_{label}.csv', index=False, encoding='utf-8-sig')
    print(f'{label}: {len(subset)}')