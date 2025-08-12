import matplotlib.pyplot as plt
import pandas as pd
import io
from processing import G2Y_VALUE, Y2R_VALUE

def make_plot_to_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(df['x_calibrated'], df['y_calibrated'], color='black')
    ax.axhspan(0.00001, G2Y_VALUE, color='green', alpha=0.4)
    ax.axhspan(G2Y_VALUE, Y2R_VALUE, color='yellow', alpha=0.4)
    ax.axhspan(Y2R_VALUE, 1000000, color='red', alpha=0.4)
    ax.set_xlabel('Ionnu e Ura')
    ax.set_ylabel('mV')
    ax.set_ylim(df['y_calibrated'].min()*0.9, df['y_calibrated'].max()*1.1)
    ax.semilogy()
    fig.savefig(buf, format='png')
    buf.seek(0)
    return buf.read()