import pandas as pd

# Scan AISHE for actual data header
for skip in range(20, 200):
    df = pd.read_excel('Cleaned_AISHE.xlsx', skiprows=skip, nrows=1)
    cols = [str(c) for c in df.columns]
    named = [c for c in cols if 'Unnamed' not in c]
    if len(named) >= 5:
        with open('aishe_header.txt', 'w', encoding='utf-8') as f:
            f.write(f'skip={skip}\n')
            f.write(str(list(df.columns)) + '\n')
            # read a few rows
            df2 = pd.read_excel('Cleaned_AISHE.xlsx', skiprows=skip, nrows=5)
            f.write(str(df2.to_string()))
        print(f"Found at skip={skip}")
        break
else:
    print("Not found in first 200 rows")

# Check all NIRF files
import os, glob
nirf_files = sorted(glob.glob('NIRF*.csv') + glob.glob('NIRF*.CSV'))
with open('nirf_info.txt', 'w', encoding='utf-8') as f:
    for fn in nirf_files:
        df = pd.read_csv(fn)
        cols = [c for c in df.columns if 'Unnamed' not in c]
        f.write(f'\n{fn}: {df.shape}, cols={cols}\n')
print("NIRF done")
