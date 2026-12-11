import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from functools import reduce

# ==========================================
# SESSION 3A - CONFIGURATION
# ==========================================

files = {
    "DE_Onshore_Wind": "DE_Onshore_Wind.csv",
    "DE_Offshore_Wind": "DE_Offshore_Wind.csv",
    "DE_Solar": "DE_Solar.csv",

    "DK1_Onshore_Wind": "DK1_Onshore_Wind.csv",
    "DK1_Offshore_Wind": "DK1_Offshore_Wind.csv",
    "DK1_Solar": "DK1_Solar.csv"
}

def load_renewable_data(file_path, column_name):

    # Load CSV and correct the header structure
    df = pd.read_csv(
        file_path,
        sep=";",
        skiprows=1,
        header=None,
        names=["DateTime", "Timezone", "Value"],
        decimal=".",
        encoding="utf-8-sig"
    )

    # Combine DateTime and timezone offset
    df["DateTime"] = pd.to_datetime(
        df["DateTime"].astype(str).str.strip()
        + " "
        + df["Timezone"].astype(str).str.strip(),
        format="%Y-%m-%d %H:%M %z",
        utc=True,
        errors="raise"
    )

    # Convert generation values to numeric
    df["Value"] = pd.to_numeric(
        df["Value"],
        errors="coerce"
    )

    # Rename generation column
    df = df.rename(
        columns={"Value": column_name}
    )

    # Keep required columns
    df = df[["DateTime", column_name]]

    # Sort chronologically
    df = df.sort_values("DateTime").reset_index(drop=True)

    return df

# Dictionary to store processed datasets
datasets = {}

for column_name, file_path in files.items():

    datasets[column_name] = load_renewable_data(
        file_path,
        column_name
    )

    print(f"\n{column_name}")
    print("-" * 50)

    print(datasets[column_name].head())
    print("Shape:", datasets[column_name].shape)


def validate_data(df, column_name):

    print(f"\n{column_name} DATA QUALITY REPORT")
    print("-" * 50)

    print("Total observations:", len(df))

    print("Start date:", df["DateTime"].min())
    print("End date:", df["DateTime"].max())

    print("Missing timestamps:",
          df["DateTime"].isna().sum())

    print("Missing generation values:",
          df[column_name].isna().sum())

    print("Duplicate timestamps:",
          df["DateTime"].duplicated().sum())

    print("Negative generation values:",
          (df[column_name] < 0).sum())

    print("Zero generation values:",
          (df[column_name] == 0).sum())

    print("\nTime interval check:")

    time_diff = (
        df["DateTime"]
        .sort_values()
        .diff()
        .dropna()
    )

    print(time_diff.value_counts())

    print("\nDescriptive statistics:")
    print(df[column_name].describe().round(3))

for column_name, df in datasets.items():

    validate_data(df, column_name)

# Verify alignment with our electricity price dataset


df_prices = pd.read_csv(
    "DE_DK1_Location_Spread_2023_2026.csv",
    sep=";",
    decimal=","
)

df_prices["DateTime"] = pd.to_datetime(
    df_prices["DateTime"],
    utc=True
)

price_timestamps = (
    df_prices["DateTime"]
    .sort_values()
    .reset_index(drop=True)
)

print("TIMESTAMP ALIGNMENT REPORT")
print("-" * 50)

for column_name, df in datasets.items():

    timestamps = (
        df["DateTime"]
        .sort_values()
        .reset_index(drop=True)
    )

    aligned = timestamps.equals(price_timestamps)

    print(f"{column_name}: {aligned}")

# Merge all six renewable datasets

from functools import reduce

df_renewable = reduce(
    lambda left, right: pd.merge(
        left,
        right,
        on="DateTime",
        how="outer",
        validate="one_to_one"
    ),
    datasets.values()
)

df_renewable = df_renewable.sort_values(
    "DateTime"
).reset_index(drop=True)

# Validate the merged dataset
print("MERGED RENEWABLE DATASET")
print("-" * 50)

print(df_renewable.head().to_string(index=False))

print("\nDataset shape:", df_renewable.shape)

print("\nColumn names:")
print(df_renewable.columns.tolist())

print("\nMERGED DATA QUALITY REPORT")
print("-" * 50)

print("Total observations:", len(df_renewable))

print("Start date:", df_renewable["DateTime"].min())

print("End date:", df_renewable["DateTime"].max())

print("\nMissing values:")
print(df_renewable.isna().sum())

print("\nDuplicate timestamps:",
      df_renewable["DateTime"].duplicated().sum())

print("\nData types:")
print(df_renewable.dtypes)

# Calculate total wind and solar generation

# Total German wind generation
df_renewable["DE_Wind_Total"] = (
    df_renewable["DE_Onshore_Wind"]
    + df_renewable["DE_Offshore_Wind"]
)

# Total Danish wind generation
df_renewable["DK1_Wind_Total"] = (
    df_renewable["DK1_Onshore_Wind"]
    + df_renewable["DK1_Offshore_Wind"]
)

# Total German wind and solar generation
df_renewable["DE_Renewable_Total"] = (
    df_renewable["DE_Wind_Total"]
    + df_renewable["DE_Solar"]
)

# Total Danish wind and solar generation
df_renewable["DK1_Renewable_Total"] = (
    df_renewable["DK1_Wind_Total"]
    + df_renewable["DK1_Solar"]
)

print(df_renewable.head().to_string(index=False))

print("\nDataset shape:", df_renewable.shape)

# Plot monthly German and DK1 generation

df_monthly = (
    df_renewable
    .set_index("DateTime")
    .tz_convert("Europe/Berlin")
    .resample("MS")
    .mean()
)

print(df_monthly.head())

fig, ax = plt.subplots(figsize=(18, 7))

ax.plot(
    df_monthly.index,
    df_monthly["DE_Onshore_Wind"],
    color="steelblue",
    linewidth=2,
    label="Onshore Wind"
)

ax.plot(
    df_monthly.index,
    df_monthly["DE_Offshore_Wind"],
    color="green",
    linewidth=2,
    label="Offshore Wind"
)

ax.plot(
    df_monthly.index,
    df_monthly["DE_Solar"],
    color="orange",
    linewidth=2,
    label="Solar"
)

ax.set_title(
    "Germany Monthly Average Renewable Generation",
    fontsize=16,
    fontweight="bold"
)

ax.set_xlabel("DateTime")
ax.set_ylabel("Generation (MW)")

ax.xaxis.set_major_locator(
    mdates.MonthLocator(interval=3)
)

ax.xaxis.set_major_formatter(
    mdates.DateFormatter("%m.%Y")
)

plt.xticks(rotation=45)

ax.legend()
ax.grid(alpha=0.3)

plt.tight_layout()
plt.show()

fig, ax = plt.subplots(figsize=(18, 7))

ax.plot(
    df_monthly.index,
    df_monthly["DK1_Onshore_Wind"],
    color="steelblue",
    linewidth=2,
    label="Onshore Wind"
)

ax.plot(
    df_monthly.index,
    df_monthly["DK1_Offshore_Wind"],
    color="green",
    linewidth=2,
    label="Offshore Wind"
)

ax.plot(
    df_monthly.index,
    df_monthly["DK1_Solar"],
    color="orange",
    linewidth=2,
    label="Solar"
)

ax.set_title(
    "DK1 Monthly Average Renewable Generation",
    fontsize=16,
    fontweight="bold"
)

ax.set_xlabel("DateTime")
ax.set_ylabel("Generation (MW)")

ax.xaxis.set_major_locator(
    mdates.MonthLocator(interval=3)
)

ax.xaxis.set_major_formatter(
    mdates.DateFormatter("%m.%Y")
)

plt.xticks(rotation=45)

ax.legend()
ax.grid(alpha=0.3)

plt.tight_layout()
plt.show()

# Compare DE and DK1 Renewable Generation Pattern this stage is optional



# Save the renewable master dataset

df_renewable.to_csv(
    "DE_DK1_Renewable_Generation_2023_2026.csv",
    sep=";",
    decimal=",",
    index=False
)

print("Renewable master dataset saved successfully.")

print("Dataset shape:", df_renewable.shape)