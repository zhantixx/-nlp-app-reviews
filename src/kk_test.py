import pandas as pd
kk_df = pd.read_csv('../data/raw/reviews_kazakh.csv', encoding='utf-8-sig')
print(kk_df['text'].tolist())