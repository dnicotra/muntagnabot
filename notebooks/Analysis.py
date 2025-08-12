import marimo

__generated_with = "0.14.16"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    from pathlib import Path
    import datetime
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.signal import correlate, correlation_lags

    DATA_PATH = Path("./output/data/")
    return DATA_PATH, datetime, pd


@app.cell
def _(DATA_PATH, datetime, pd):
    # Filename example: "20250805_124112.csv"
    data = [
        {
            "timestamp" : datetime.datetime.strptime(file.stem, "%Y%m%d_%H%M%S"),
            "dataframe": pd.read_csv(file, index_col=None),
        }
        for file in DATA_PATH.glob("*.csv")
    ]
    data = sorted(data, key=lambda x: x["timestamp"])
    return (data,)


@app.cell
def _(data):
    first = data[0]['dataframe']

    return


if __name__ == "__main__":
    app.run()
