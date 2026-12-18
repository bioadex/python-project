import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from functools import reduce

# ==========================================
# SESSION 3B - CONFIGURATION
# ==========================================

files = {
    "DE_Consumption": "DE_Consumption.csv",
    "DK1_Consumption": "DK1_Consumption.csv"
}

RENEWABLE_FILE = (
    "DE_DK1_Renewable_Generation_2023_2026.csv"
)

OUTPUT_FILE = (
    "DE_DK1_Fundamental_Residual_Load_2023_2026.csv"
)

def load_energy_data(file_path, column_name):

    df = pd.read_csv(
        file_path,
        sep=";",
        skiprows=1,
        header=None,
        names=["DateTime", "Timezone", "Value"],
        decimal=".",
        encoding="utf-8-sig"
    )

    # Convert timestamps to UTC
    df["DateTime"] = pd.to_datetime(
        df["DateTime"].astype(str).str.strip()
        + " "
        + df["Timezone"].astype(str).str.strip(),
        format="%Y-%m-%d %H:%M %z",
        utc=True,
        errors="raise"
    )

    # Convert consumption to numeric
    df["Value"] = pd.to_numeric(
        df["Value"],
        errors="coerce"
    )

    # Rename value column
    df = df.rename(
        columns={"Value": column_name}
    )

    # Keep required columns
    df = df[["DateTime", column_name]]

    # Sort chronologically
    df = df.sort_values("DateTime").reset_index(drop=True)

    return df

datasets = {}

for column_name, file_path in files.items():

    datasets[column_name] = load_energy_data(
        file_path,
        column_name
    )

    #print(f"\n{column_name}")
    #print("-" * 50)

    #print(datasets[column_name].head())

    #print("Shape:", datasets[column_name].shape)





df_renewable = pd.read_csv(
    RENEWABLE_FILE,
    sep=";",
    decimal=","
)

df_renewable["DateTime"] = pd.to_datetime(
    df_renewable["DateTime"],
    utc=True
)

#print("Renewable dataset:")
#print(df_renewable.head())

#print("\nDataset shape:", df_renewable.shape)


def validate_data(df, column_name):
    print(f"\n{column_name} DATA QUALITY REPORT")
    print("-" * 50)

    print("Total observations:", len(df))

    print("Start date:", df["DateTime"].min())

    print("End date:", df["DateTime"].max())

    print("Missing timestamps:",
          df["DateTime"].isna().sum())

    print("Missing consumption values:",
          df[column_name].isna().sum())

    print("Duplicate timestamps:",
          df["DateTime"].duplicated().sum())

    print("Negative consumption:",
          (df[column_name] < 0).sum())

    print("Zero consumption:",
          (df[column_name] == 0).sum())

    print("\nTime interval check:")

    print(
        df["DateTime"]
        .sort_values()
        .diff()
        .dropna()
        .value_counts()
    )

    print("\nDescriptive statistics:")

    print(df[column_name].describe().round(3))

    for column_name, df in datasets.items():
        validate_data(df, column_name)

df_renewable = pd.read_csv(
    RENEWABLE_FILE,
    sep=";",
    decimal=","
)

df_renewable["DateTime"] = pd.to_datetime(
    df_renewable["DateTime"],
    utc=True
)

#print("Renewable dataset:")
#print(df_renewable.head())

#print("\nDataset shape:", df_renewable.shape)

renewable_timestamps = (
    df_renewable["DateTime"]
    .sort_values()
    .reset_index(drop=True)
)

#print("\nTIMESTAMP ALIGNMENT REPORT")
#print("-" * 50)

for column_name, df in datasets.items():

    timestamps = (
        df["DateTime"]
        .sort_values()
        .reset_index(drop=True)
    )

    aligned = timestamps.equals(
        renewable_timestamps
    )

    #print(f"{column_name}: {aligned}")

# Validate before merging
for column_name, df in datasets.items():

    assert df["DateTime"].equals(
        renewable_timestamps
    ), f"{column_name}: Timestamps do not match"

    assert np.isfinite(df[column_name]).all(), (
        f"{column_name}: Missing or invalid values"
    )

    assert (df[column_name] > 0).all(), (
        f"{column_name}: Invalid consumption values"
    )

# Merge consumption datasets
df_consumption = reduce(
    lambda left, right: pd.merge(
        left,
        right,
        on="DateTime",
        how="outer",
        validate="one_to_one"
    ),
    datasets.values()
)

# Merge with renewable generation
df_fundamental = pd.merge(
    df_renewable,
    df_consumption,
    on="DateTime",
    how="outer",
    validate="one_to_one"
)

df_fundamental = df_fundamental.sort_values(
    "DateTime"
).reset_index(drop=True)

assert not df_fundamental.isna().any().any(), (
    "Missing values detected after merging"
)

#print("Merged fundamental dataset:")
#print(df_fundamental.head())

#print("\nDataset shape:", df_fundamental.shape)

df_fundamental["DE_Residual_Load"] = (
    df_fundamental["DE_Consumption"]
    - df_fundamental["DE_Renewable_Total"]
)

df_fundamental["DK1_Residual_Load"] = (
    df_fundamental["DK1_Consumption"]
    - df_fundamental["DK1_Renewable_Total"]
)

#print(df_fundamental[
    #[
        #"DateTime",
        #DE_Residual_Load",
        #"DK1_Residual_Load"
  # ]
#].head())

for market in ["DE", "DK1"]:

    df_fundamental[f"{market}_Renewable_Penetration"] = (
        df_fundamental[f"{market}_Renewable_Total"]
        / df_fundamental[f"{market}_Consumption"]
    ) * 100

# ==========================================
# STEP 10 - RELATIVE RESIDUAL LOAD
# ==========================================

df_fundamental["DE_Relative_Residual_Load"] = (
    df_fundamental["DE_Residual_Load"]
    / df_fundamental["DE_Consumption"]
) * 100

df_fundamental["DK1_Relative_Residual_Load"] = (
    df_fundamental["DK1_Residual_Load"]
    / df_fundamental["DK1_Consumption"]
) * 100

# ==========================================
# STEP 11 - RESIDUAL LOAD DIFFERENCES
# ==========================================

# Absolute residual load difference (MW)
df_fundamental["Residual_Load_Difference"] = (
    df_fundamental["DE_Residual_Load"]
    - df_fundamental["DK1_Residual_Load"]
)

# Relative residual load difference (percentage points)
df_fundamental["Relative_Residual_Load_Difference"] = (
    df_fundamental["DE_Relative_Residual_Load"]
    - df_fundamental["DK1_Relative_Residual_Load"]
)

# Verify results
print(df_fundamental[
    [
        "DateTime",
        "DE_Relative_Residual_Load",
        "DK1_Relative_Residual_Load",
        "Residual_Load_Difference",
        "Relative_Residual_Load_Difference"
    ]
].head().round(3).to_string(index=False))

# Descriptive Statistics

fundamental_columns = [
    "DE_Consumption",
    "DK1_Consumption",
    "DE_Residual_Load",
    "DK1_Residual_Load",
    "DE_Renewable_Penetration",
    "DK1_Renewable_Penetration",
    "DE_Relative_Residual_Load",
    "DK1_Relative_Residual_Load",
    "Residual_Load_Difference",
    "Relative_Residual_Load_Difference"
]

stats_summary = df_fundamental[
    fundamental_columns
].describe().round(2)

#print("\nFUNDAMENTAL MARKET STATISTICS")
#print("-" * 60)

#print(stats_summary.T.to_string())

print("\nNEGATIVE RESIDUAL LOAD ANALYSIS")
print("-" * 50)

for market in ["DE", "DK1"]:

    residual = df_fundamental[
        f"{market}_Residual_Load"
    ]

    print(f"\nMarket: {market}")

    print("Negative residual load hours:",
          (residual < 0).sum())

    print("Negative residual load percentage:",
          round((residual < 0).mean() * 100, 2))

    print("Maximum renewable penetration:",
          round(
              df_fundamental[
                  f"{market}_Renewable_Penetration"
              ].max(), 2
          ), "%")

df_monthly = (
    df_fundamental
    .set_index("DateTime")
    .tz_convert("Europe/Berlin")
    .resample("MS")
    .mean()
)

def plot_residual_load(df, market):

    fig, ax = plt.subplots(figsize=(18, 7))

    ax.plot(
        df.index,
        df[f"{market}_Consumption"],
        color="steelblue",
        linewidth=2,
        label="Electricity Consumption"
    )

    ax.plot(
        df.index,
        df[f"{market}_Renewable_Total"],
        color="green",
        linewidth=2,
        label="Wind and Solar Generation"
    )

    ax.plot(
        df.index,
        df[f"{market}_Residual_Load"],
        color="orange",
        linewidth=2,
        label="Residual Load"
    )

    ax.axhline(0, color="black", linestyle="--")

    ax.set_title(
        f"{market} Monthly Consumption and Residual Load",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("DateTime")
    ax.set_ylabel("Power (MW)")

    ax.xaxis.set_major_locator(
        mdates.MonthLocator(
            interval=3,
            tz="Europe/Berlin"
        )
    )

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter(
            "%m.%Y",
            tz="Europe/Berlin"
        )
    )

    plt.xticks(rotation=45)
    ax.legend()
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()

# Generate Germany chart
#plot_residual_load(df_monthly, "DE")

# Generate DK1 chart
#plot_residual_load(df_monthly, "DK1")

print("\nFINAL DATA QUALITY REPORT")
print("-" * 50)

print("Dataset shape:", df_fundamental.shape)

print("\nMissing values:")
print(df_fundamental.isna().sum())

print("\nDuplicate timestamps:",
      df_fundamental["DateTime"].duplicated().sum())

# Final validation
assert df_fundamental.shape == (34320, 21)
assert not df_fundamental.isna().any().any()
assert not df_fundamental["DateTime"].duplicated().any()
assert np.isfinite(
    df_fundamental.select_dtypes(include="number")
).all().all()

# Save dataset
df_fundamental.to_csv(
    "DE_DK1_Fundamental_Residual_Load_2023_2026.csv",
    sep=";",
    decimal=",",
    index=False
)

print("\nFundamental master dataset saved successfully.")

