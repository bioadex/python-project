import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load the quarter-hourly DK1 price dataset
df = pd.read_csv(
    "DK1_Hourly_Price.csv",
    sep=";",
    decimal=",",
    header=None,
    usecols=[0, 1]
)

# Define column names
df.columns = [
    "TimeDK",
    "DayAheadPriceEUR"
]

df.head()

# not yet finished with this script 
