import pandas as pd

results = []
for skip in range(0, 20):
    df = pd.read_excel('Cleaned_AISHE.xlsx', skiprows=skip, nrows=1)
    cols = [str(c) for c in df.columns]
    named = [c for c in cols if 'Unnamed' not in c]
    results.append(f'skip={skip}: named={len(named)}, first3={cols[:3]}')

with open('cols2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(results))

print("Done")
