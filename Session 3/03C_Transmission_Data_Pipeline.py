import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from functools import reduce

# ==========================================
# SESSION 3C - CONFIGURATION
# ==========================================

files = {
    "DE_DK1_Physical_Flow":
        "DE_DK1_Physical_Flow.csv",

    "DK1_DE_Physical_Flow":
        "DK1_DE_Physical_Flow.csv",

    "DE_DK1_Scheduled_Exchange":
        "DE_DK1_Exchange_Day_Ahead_Schedule.csv",

    "DK1_DE_Scheduled_Exchange":
        "DK1_DE_Exchange_Day_Ahead_Schedule.csv",

    "DE_DK1_DA_Capacity":
        "DE_DK1_Exchange_Day-Ahead_Capacity.csv",

    "DK1_DE_DA_Capacity":
        "DK1_DE_Exchange_Day_Ahead_Capacity.csv"
}

FUNDAMENTAL_FILE = (
    "DE_DK1_Fundamental_Residual_Load_2023_2026.csv"
)

OUTPUT_FILE = (
    "DE_DK1_Transmission_2023_2026.csv"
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

    # Convert values to numeric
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

#def validate_data(df, column_name):

    #print(f"\n{column_name} DATA QUALITY REPORT")
    #print("-" * 60)

    #print("Total observations:", len(df))

    #print("Start date:", df["DateTime"].min())
    #print("End date:", df["DateTime"].max())

    #print("Missing timestamps:",
          #df["DateTime"].isna().sum())

    #print("Missing values:",
          #df[column_name].isna().sum())

    #print("Duplicate timestamps:",
          #df["DateTime"].duplicated().sum())

    #print("Infinite values:",
          #np.isinf(df[column_name]).sum())

    #print("Positive values:",
          #(df[column_name] > 0).sum())

    #print("Negative values:",
          #(df[column_name] < 0).sum())

    #print("Zero values:",
          #(df[column_name] == 0).sum())

    #print("\nTime interval check:")

    #print(
        #df["DateTime"]
        #.sort_values()
        #.diff()
        #.dropna()
        #.value_counts()
    #)

    #print("\nDescriptive statistics:")

    #print(df[column_name].describe().round(3))


#for column_name, df in datasets.items():

    #validate_data(df, column_name)

df_fundamental = pd.read_csv(
    FUNDAMENTAL_FILE,
    sep=";",
    decimal=","
)

df_fundamental["DateTime"] = pd.to_datetime(
    df_fundamental["DateTime"],
    utc=True
)

fundamental_timestamps = (
    df_fundamental["DateTime"]
    .sort_values()
    .reset_index(drop=True)
)

#print("\nTIMESTAMP ALIGNMENT REPORT")
#print("-" * 60)

for column_name, df in datasets.items():

    timestamps = (
        df["DateTime"]
        .sort_values()
        .reset_index(drop=True)
    )

    aligned = timestamps.equals(
        fundamental_timestamps
    )

    #print(f"{column_name}: {aligned}")

# Validate before merging
for column_name, df in datasets.items():

    assert df["DateTime"].equals(
        fundamental_timestamps
    ), f"{column_name}: Timestamp mismatch"

    assert not df["DateTime"].duplicated().any(), (
        f"{column_name}: Duplicate timestamps"
    )

    assert np.isfinite(df[column_name]).all(), (
        f"{column_name}: Missing or invalid values"
    )

# Merge all six datasets
df_transmission = reduce(
    lambda left, right: pd.merge(
        left,
        right,
        on="DateTime",
        how="outer",
        validate="one_to_one"
    ),
    datasets.values()
)

df_transmission = (
    df_transmission
    .sort_values("DateTime")
    .reset_index(drop=True)
)

#print("\nMERGED TRANSMISSION DATASET")
#print("-" * 60)

#print(df_transmission.head().to_string(index=False))

#print("\nDataset shape:", df_transmission.shape)

#print("\nMissing values:")
#print(df_transmission.isna().sum())

physical_match = np.isclose(
    df_transmission["DE_DK1_Physical_Flow"],
    -df_transmission["DK1_DE_Physical_Flow"],
    atol=0.01,
    rtol=0
)

scheduled_match = np.isclose(
    df_transmission["DE_DK1_Scheduled_Exchange"],
    -df_transmission["DK1_DE_Scheduled_Exchange"],
    atol=0.01,
    rtol=0
)

#print("\nDIRECTIONAL FLOW CONSISTENCY REPORT")
#print("-" * 60)

#print("Physical flows are exact opposites:",
      #physical_match.all())

#print("Physical flow consistency percentage:",
      #round(physical_match.mean() * 100, 4))

#print("Physical flow mismatches:",
      #(~physical_match).sum())

#print("\nScheduled exchanges are exact opposites:",
      #scheduled_match.all())

#print("Scheduled exchange consistency percentage:",
      #round(scheduled_match.mean() * 100, 4))

#print("Scheduled exchange mismatches:",
      #(~scheduled_match).sum())

# ==========================================
# STEP 12 - TRANSMISSION MASTER DATASET
# ==========================================

df_transmission["Net_Physical_Flow"] = (
    df_transmission["DE_DK1_Physical_Flow"]
)

df_transmission["Net_Scheduled_Exchange"] = (
    df_transmission["DE_DK1_Scheduled_Exchange"]
)

df_transmission["Capacity_Asymmetry"] = (
    df_transmission["DE_DK1_DA_Capacity"]
    - df_transmission["DK1_DE_DA_Capacity"]
)

df_transmission["Physical_Scheduled_Difference"] = (
    df_transmission["Net_Physical_Flow"]
    - df_transmission["Net_Scheduled_Exchange"]
)

df_transmission["Nordic_Flow_Based_Regime"] = (
    df_transmission["DateTime"]
    >= pd.Timestamp(
        "2024-10-30",
        tz="Europe/Copenhagen"
    ).tz_convert("UTC")
).astype(int)

#print(df_transmission.head().to_string(index=False))

df_transmission_master = df_transmission.drop(
    columns=[
        "DE_DK1_Physical_Flow",
        "DK1_DE_Physical_Flow",
        "DE_DK1_Scheduled_Exchange",
        "DK1_DE_Scheduled_Exchange"
    ]
).copy()

#print("\nTRANSMISSION MASTER DATASET")
#print("-" * 60)

#print(df_transmission_master.head())

#print("\nDataset shape:",
      #df_transmission_master.shape)


# ==========================================
# STEP 13 - TRANSMISSION AGGREGATION
# ==========================================

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

transmission_columns = [
    "Net_Physical_Flow",
    "Net_Scheduled_Exchange",
    "DE_DK1_DA_Capacity",
    "DK1_DE_DA_Capacity"
]

df_plot = (
    df_transmission_master
    .set_index("DateTime")
    .sort_index()
    .tz_convert("Europe/Berlin")
)

# Yearly average transmission
df_yearly = (
    df_plot[transmission_columns]
    .resample("YS")
    .mean()
)

# Monthly average transmission
df_monthly = (
    df_plot[transmission_columns]
    .resample("MS")
    .mean()
)

#print("\nYEARLY TRANSMISSION STATISTICS")
#print("-" * 60)

#print(df_yearly.round(2).to_string())

#print("\nMONTHLY TRANSMISSION STATISTICS")
#print("-" * 60)

#print(df_monthly.head(12).round(2).to_string())

# ==========================================
# STEP 15 - MONTHLY TRANSMISSION PLOT
# ==========================================

#fig, ax = plt.subplots(figsize=(20, 8))

#ax.plot(
    #df_monthly.index,
    #df_monthly["Net_Physical_Flow"],
    #color="steelblue",
    #linewidth=2,
    #label="Net Physical Flow"
#)

#ax.plot(
    #df_monthly.index,
    #df_monthly["Net_Scheduled_Exchange"],
    #color="green",
    #linewidth=2,
    #label="Net Scheduled Exchange"
#)

#ax.plot(
    #df_monthly.index,
    #df_monthly["DE_DK1_DA_Capacity"],
    #color="orange",
    #linestyle="--",
    #linewidth=2,
    #label="DE to DK1 Capacity"
#)

#ax.plot(
    #df_monthly.index,
    #-df_monthly["DK1_DE_DA_Capacity"],
    #color="red",
    #linestyle="--",
    #linewidth=2,
    #label="DK1 to DE Capacity"
#)

# Shade the directional capacity range
#ax.fill_between(
    #df_monthly.index,
    #-df_monthly["DK1_DE_DA_Capacity"],
    #df_monthly["DE_DK1_DA_Capacity"],
    #color="gray",
    #alpha=0.08
#)

#ax.axhline(
    #0,
    #color="black",
    #linewidth=1
#)

# Nordic market regime change
#ax.axvline(
    #pd.Timestamp(
        #"2024-10-30",
        #tz="Europe/Berlin"
    #),
    #color="purple",
    #linestyle=":",
    #linewidth=2,
    #label="Nordic Flow-Based Coupling"
#)

#ax.set_title(
    #"DE-DK1 Monthly Average Electricity Transmission",
    #fontsize=16,
    #fontweight="bold"
#)

#ax.set_xlabel("DateTime")
#ax.set_ylabel("Average Power (MW)")

#ax.xaxis.set_major_locator(
    #mdates.MonthLocator(
        #interval=2,
        #tz="Europe/Berlin"
    #)
#)

#ax.xaxis.set_major_formatter(
    #mdates.DateFormatter(
        #"%m.%Y",
        #tz="Europe/Berlin"
    #)
#)

#plt.xticks(rotation=45)

#ax.legend()
#ax.grid(alpha=0.3)

#plt.tight_layout()

#plt.savefig(
    #"DE_DK1_Monthly_Transmission.png",
    #dpi=300,
    #bbox_inches="tight"
#)

#plt.show()

# ==========================================
# STEP 16 - YEARLY ELECTRICITY EXCHANGE
# ==========================================

df_energy = df_plot.copy()

# Positive flow: DE exports to DK1
df_energy["DE_Exports_TWh"] = (
    df_energy["Net_Physical_Flow"]
    .clip(lower=0) / 1_000_000
)

# Negative flow: DK1 exports to DE
df_energy["DK1_Exports_TWh"] = (
    -df_energy["Net_Physical_Flow"]
    .clip(upper=0) / 1_000_000
)

df_yearly_energy = (
    df_energy[
        ["DE_Exports_TWh", "DK1_Exports_TWh"]
    ]
    .resample("YS")
    .sum()
)

df_yearly_energy["Net_Exchange_TWh"] = (
    df_yearly_energy["DE_Exports_TWh"]
    - df_yearly_energy["DK1_Exports_TWh"]
)

#print("\nYEARLY ELECTRICITY EXCHANGE (TWh)")
#print("-" * 60)

#print(df_yearly_energy.round(3).to_string())

df_yearly_energy_plot = df_yearly_energy.copy()

df_yearly_energy_plot.index = (
    df_yearly_energy_plot.index.strftime("%Y")
)

ax = df_yearly_energy_plot.plot(
    kind="bar",
    figsize=(14, 7),
    color=["steelblue", "orange", "green"],
    width=0.7
)

ax.set_title(
    "DE-DK1 Yearly Electricity Exchange (TWh)",
    fontsize=16,
    fontweight="bold"
)

ax.set_xlabel("Year")
ax.set_ylabel("Electricity Exchange (TWh)")

ax.axhline(0, color="black")

#plt.xticks(rotation=0)
#plt.grid(axis="y", alpha=0.3)
#plt.legend()
#plt.tight_layout()

#plt.savefig(
    #"DE_DK1_Yearly_Electricity_Exchange_TWh.png",
    #dpi=300,
    #bbox_inches="tight"
#)

#plt.show()

# ==========================================
# STEP 17 - FINAL DATA QUALITY AND SAVE
# ==========================================

print("\nFINAL TRANSMISSION DATA QUALITY REPORT")
print("-" * 60)

print("Dataset shape:",
      df_transmission_master.shape)

print("\nMissing values:")
print(df_transmission_master.isna().sum())

print("\nDuplicate timestamps:",
      df_transmission_master["DateTime"]
      .duplicated().sum())

print("\nTime interval check:")

print(
    df_transmission_master["DateTime"]
    .diff()
    .dropna()
    .value_counts()
)

# Validate hourly observations
assert len(df_transmission_master) == 34320

assert not df_transmission_master[
    "DateTime"
].duplicated().any()

assert df_transmission_master[
    "DateTime"
].equals(fundamental_timestamps)

# Validate the four core transmission variables
assert np.isfinite(
    df_transmission_master[transmission_columns]
).all().all()

# Save transmission master dataset
#df_transmission_master.to_csv(
    #"DE_DK1_Transmission_2023_2026.csv",
    #sep=";",
    #decimal=",",
    #index=False
#)

print("\nTransmission master dataset saved successfully.")

df_monthly.to_csv(
    "DE_DK1_Monthly_Transmission_2023_2026.csv",
    sep=";",
    decimal=","
)

df_yearly.to_csv(
    "DE_DK1_Yearly_Transmission_2023_2026.csv",
    sep=";",
    decimal=","
)

df_yearly_energy.to_csv(
    "DE_DK1_Yearly_Electricity_Exchange_TWh.csv",
    sep=";",
    decimal=","
)

print("All transmission datasets saved successfully.")
