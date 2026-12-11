import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df_de_raw = pd.read_csv(
    "DE_Hourly_Price.csv",
    sep=";",
    dtype=str,
    keep_default_na=False
)

missing_de = df_de_raw[df_de_raw["DE_Price"].isna()].copy()

missing_per_year = (
    missing_de
    .groupby(missing_de["DateTime"].dt.year)
    .size()
)

print("Missing prices per year:")
print(missing_per_year)

