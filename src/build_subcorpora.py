import pandas as pd

df = pd.read_csv('../data/raw/reviews_all.csv', encoding='utf-8-sig')

# Оставляем только три рабочих языка, остальное (шум классификатора) отбрасываем
main_langs = df[df['detected_lang'].isin(['ru', 'en', 'kk'])].copy()

print('Итоговое распределение:')
print(main_langs['detected_lang'].value_counts())
print(f'\nВсего отзывов в трёх подкорпусах: {len(main_langs)}')

# Сохраняем по отдельности
for lang_code, label in [('ru', 'russian'), ('en', 'english'), ('kk', 'kazakh')]:
    subset = main_langs[main_langs['detected_lang'] == lang_code]
    path = f'../data/raw/reviews_{label}.csv'
    subset.to_csv(path, index=False, encoding='utf-8-sig')
    word_count = subset['text'].astype(str).str.split().str.len().sum()
    print(f'{label}: {len(subset)} отзывов, {word_count} слов -> {path}')