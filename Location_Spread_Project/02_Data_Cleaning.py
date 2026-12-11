import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

df_de = pd.read_csv(
    "DE_Hourly_Price.csv",
    sep=";",
    decimal=","
)

df_dk1 = pd.read_csv(
    "DK1_Hourly_Price.csv",
    sep=";",
    decimal=","
)

#print(df_de)
#print(df_dk1)

#print("GERMANY DATASET")
#print("-" * 50)

#print("Shape:", df_de.shape)
#print("Columns:", df_de.columns.tolist())

#print(df_de.head())
#print(df_de.tail())

#df_de.info()

#print("DK1 DATASET")
#print("-" * 50)

#print("Shape:", df_dk1.shape)
#print("Columns:", df_dk1.columns.tolist())

#print(df_dk1.head())
#print(df_dk1.tail())

#df_dk1.info()

df_de["DateTime"] = pd.to_datetime(
    df_de["DateTime"],
    format="%d.%m.%Y %H:%M",
    errors="raise"
)

df_de["DE_Price"] = pd.to_numeric(
    df_de["DE_Price"]
    .astype(str)
    .str.strip()
    .str.replace(",", ".", regex=False),
    errors="coerce"
).astype("float64")

df_dk1["DateTime"] = pd.to_datetime(
    df_dk1["DateTime"],
    format="%d.%m.%Y %H:%M",
    errors="raise"
)

#print("Germany data types:")
#print(df_de.dtypes)

#print("\nDK1 data types:")
#print(df_dk1.dtypes)

#for name, df in [("Germany", df_de), ("DK1", df_dk1)]:

    #print(f"\n{name} DATA QUALITY REPORT")
    #print("-" * 50)

    #print("Total observations:", len(df))
    #print("Start date:", df["DateTime"].min())
    #print("End date:", df["DateTime"].max())

    #print("\nMissing values:")
    #print(df.isna().sum())

    #print("\nDuplicate timestamps:",
          #df["DateTime"].duplicated().sum())

#missing_de = df_de[df_de["DE_Price"].isna()]

#missing_per_month = (
    #missing_de
    #.groupby(missing_de["DateTime"].dt.to_period("M"))
    #.size()
#)

#print(missing_per_month)

#missing_per_month.plot(
    #kind="bar",
    #figsize=(16, 5),
    #color="steelblue"
#)

#plt.title("Missing German Electricity Prices per Month")
#plt.xlabel("Month")
#plt.ylabel("Missing Observations")
#plt.grid(axis="y", alpha=0.3)
#plt.tight_layout()
#plt.show()


# Germany timezone conversion
df_de["DateTime"] = (
    df_de["DateTime"]
    .dt.tz_localize(
        "Europe/Berlin",
        ambiguous="infer",
        nonexistent="raise"
    )
    .dt.tz_convert("UTC")
)

# Denmark DK1 timezone conversion
df_dk1["DateTime"] = (
    df_dk1["DateTime"]
    .dt.tz_localize(
        "Europe/Copenhagen",
        ambiguous="infer",
        nonexistent="raise"
    )
    .dt.tz_convert("UTC")
)


#print("Germany duplicate timestamps:",
      #df_de["DateTime"].duplicated().sum())

#print("DK1 duplicate timestamps:",
      #df_dk1["DateTime"].duplicated().sum())

#print("\nGermany data types:")
#print(df_de.dtypes)

#print("\nDK1 data types:")
#print(df_dk1.dtypes)

#for name, df in [("Germany", df_de), ("DK1", df_dk1)]:

    #time_diff = (
        #df["DateTime"]
        #.sort_values()
        #.diff()
        #.dropna()
    #)

    #print(f"\n{name} Time Interval Check")
    #print(time_diff.value_counts())

de_times = df_de["DateTime"].sort_values().reset_index(drop=True)

dk1_times = df_dk1["DateTime"].sort_values().reset_index(drop=True)

#print("Germany start:", de_times.min())
#print("Germany end:", de_times.max())

#print("DK1 start:", dk1_times.min())
#print("DK1 end:", dk1_times.max())

#print("Timestamps perfectly aligned:",
      #de_times.equals(dk1_times))

missing_de = df_de[df_de["DE_Price"].isna()].copy()

missing_de["Month"] = (
    missing_de["DateTime"]
    .dt.tz_convert("Europe/Berlin")
    .dt.strftime("%Y-%m")
)

missing_per_month = missing_de.groupby("Month").size()

#print("Missing German prices per month:")
#print(missing_per_month)

#print("\nTotal missing prices:", len(missing_de))

df_de = df_de.sort_values("DateTime").reset_index(drop=True)

# Preserve original prices
df_de["DE_Price_Original"] = df_de["DE_Price"].copy()

# Identify missing observations
df_de["Price_Imputed"] = df_de["DE_Price"].isna()

#print("Missing prices before interpolation:",
      #df_de["DE_Price"].isna().sum())

df_de["DE_Price"] = df_de["DE_Price"].interpolate(
    method="linear",
    limit_area="inside"
)

#print("Missing prices after interpolation:",
      #df_de["DE_Price"].isna().sum())

# Final Data Quality Check

#print("Total observations:", len(df_de))

#print("Missing prices:",
      #df_de["DE_Price"].isna().sum())

#print("Estimated prices:",
      #df_de["Price_Imputed"].sum())

#print("Actual prices:",
      #(~df_de["Price_Imputed"]).sum())

#print("Duplicate timestamps:",
      #df_de["DateTime"].duplicated().sum())

# Merge DE and DK1 datasets
assert df_de["DateTime"].sort_values().reset_index(drop=True).equals(
    df_dk1["DateTime"].sort_values().reset_index(drop=True)
), "Delivery timestamps do not match"

df_master = pd.merge(
    df_de,
    df_dk1,
    on="DateTime",
    how="inner",
    validate="one_to_one"
)

df_master = df_master.sort_values(
    "DateTime"
).reset_index(drop=True)

#print(df_master.head())
#print(df_master.shape)

# Calculate our first location spread

df_master["Location_Spread"] = (
    df_master["DE_Price"] - df_master["DK1_Price"]
)

#print(df_master.head(10))

# Save our master dataset

#df_master.to_csv(
    #"DE_DK1_Location_Spread_2023_2026.csv",
    #sep=";",
    #decimal=",",
    #index=False
#)

#print("Master dataset saved successfully.")

df_actual = df_master[
    ~df_master["Price_Imputed"]
].copy()

stats_summary = df_actual[
    [
        "DE_Price",
        "DK1_Price",
        "Location_Spread"
    ]
].describe().round(2)

#print("DESCRIPTIVE STATISTICS")
#print("-" * 50)

#print(stats_summary)

#print("\nPRICE CORRELATION")
#print("-" * 50)

correlation = df_actual[
    ["DE_Price", "DK1_Price"]
].corr()

#print(correlation)

spread = df_actual["Location_Spread"]

#print("\nLOCATION SPREAD STATISTICS")
#print("-" * 50)

#print("Average spread:", round(spread.mean(), 2))
#print("Median spread:", round(spread.median(), 2))
#print("Maximum spread:", round(spread.max(), 2))
#print("Minimum spread:", round(spread.min(), 2))
#print("Standard deviation:", round(spread.std(), 2))

#print("Positive spread (%):",
      #round((spread > 0.01).mean() * 100, 2))

#print("Negative spread (%):",
      #round((spread < -0.01).mean() * 100, 2))

#print("Near-zero spread (%):",
      #round((spread.abs() <= 0.01).mean() * 100, 2))



#plt.figure(figsize=(18, 6))

#plt.plot(
    #df_master["DateTime"],
    #df_master["Location_Spread"].where(
        #~df_master["Price_Imputed"]
    #),
    #color="steelblue",
    #linewidth=0.6,
    #label="DE - DK1 Location Spread"
#)

#plt.axhline(
    #y=0,
    #color="black",
    #linestyle="--"
#)

#plt.title(
    #"DE-LU vs DK1 Historical Location Spread (2023-2026)"
#)

#plt.xlabel("Date")
#plt.ylabel("Location Spread (EUR/MWh)")

#plt.gca().xaxis.set_major_locator(
    #mdates.MonthLocator(interval=3)
#)

#plt.gca().xaxis.set_major_formatter(
    #mdates.DateFormatter("%m.%Y")
#)

#plt.xticks(rotation=45)
#plt.legend()
#plt.grid(alpha=0.3)
#plt.tight_layout()
#plt.show()

df_master.to_csv(
    "DE_DK1_Location_Spread_2023_2026.csv",
    sep=";",
    decimal=",",
    index=False
)

#print("Master dataset saved successfully.")
#print("Dataset shape:", df_master.shape)

# Exclude estimated German prices for monthly analysis
#df_actual = df_master.copy()

#df_actual.loc[
    #df_actual["Price_Imputed"],
    #["DE_Price", "DK1_Price", "Location_Spread"]
#] = float("nan")

# Calculate monthly average prices in local delivery time
#df_monthly = (
    #df_actual
    #.set_index("DateTime")
    #.tz_convert("Europe/Berlin")
    #[["DE_Price", "DK1_Price", "Location_Spread"]]
    #.resample("MS")
    #.mean()
#)

# Plot monthly averages
#ax = df_monthly.plot(
    #figsize=(18, 7),
    #color=["steelblue", "orange", "green"],
    #linewidth=2,
    #marker="o",
    #markersize=4
#)

#ax.axhline(0, color="black", linestyle="--")

#ax.set_title(
    #"Monthly Average Electricity Prices and Location Spread",
    #fontsize=16,
    #fontweight="bold"
#)

#ax.set_xlabel("DateTime")
#ax.set_ylabel("Price (EUR/MWh)")

#ax.xaxis.set_major_locator(
    #mdates.MonthLocator(interval=3)
#)

#ax.xaxis.set_major_formatter(
    #mdates.DateFormatter("%m.%Y")
#)

#plt.xticks(rotation=45)
#plt.legend()
#plt.grid(alpha=0.3)
#plt.tight_layout()
#plt.show()

#plt.savefig(
    #"DE_DK1_Price_and_Location_Spread.png",
    #dpi=300,
    #bbox_inches="tight"
#)

df_master = df_master.sort_values("DateTime")

# Create figure
fig, ax = plt.subplots(figsize=(20, 8))

# Germany electricity price
ax.plot(
    df_master["DateTime"],
    df_master["DE_Price"],
    color="steelblue",
    linewidth=0.8,
    alpha=0.8,
    label="DE-LU Price"
)

# DK1 electricity price
ax.plot(
    df_master["DateTime"],
    df_master["DK1_Price"],
    color="orange",
    linewidth=0.8,
    alpha=0.8,
    label="DK1 Price"
)

# Location spread
ax.plot(
    df_master["DateTime"],
    df_master["Location_Spread"],
    color="green",
    linewidth=0.8,
    alpha=0.8,
    label="DE-DK1 Location Spread"
)

# Zero price reference line
ax.axhline(
    y=0,
    color="black",
    linestyle="--",
    linewidth=1
)

# Chart title and axis labels
ax.set_title(
    "DE-LU vs DK1 Day-Ahead Prices and Location Spread (2023-2026)",
    fontsize=16,
    fontweight="bold"
)

ax.set_xlabel("DateTime (UTC)", fontsize=12)
ax.set_ylabel("Price (EUR/MWh)", fontsize=12)

# Display dates every three months
ax.xaxis.set_major_locator(
    mdates.MonthLocator(interval=3)
)

ax.xaxis.set_major_formatter(
    mdates.DateFormatter("%m.%Y")
)

plt.xticks(rotation=45)

ax.legend(loc="upper right", fontsize=11)
ax.grid(alpha=0.3)

plt.tight_layout()
plt.show()