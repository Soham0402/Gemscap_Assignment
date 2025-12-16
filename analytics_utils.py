import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

def compute_hedge_ratio(df, target_sym, reference_sym):
    """Calculates hedge ratio via OLS regression [cite: 15]"""
    y = df[target_sym]
    x = df[reference_sym]
    x_const = sm.add_constant(x)
    model = sm.OLS(y, x_const).fit()
    
    hedge_ratio = model.params[reference_sym]
    spread = y - (hedge_ratio * x)
    z_score = (spread - spread.mean()) / spread.std()
    
    return hedge_ratio, spread, z_score

def run_backtest(z_score, entry_threshold=2.0):
    """
    Mini mean-reversion backtest: 
    - Entry: z > 2 or z < -2
    - Exit: z crosses 0 
    """
    signals = pd.Series(0, index=z_score.index)
    position = 0
    
    for i in range(1, len(z_score)):
        curr_z = z_score.iloc[i]
        # Entry Logic
        if position == 0:
            if curr_z > entry_threshold:
                position = -1 # Short the spread
            elif curr_z < -entry_threshold:
                position = 1  # Long the spread
        # Exit Logic (Mean Reversion)
        elif position == 1 and curr_z >= 0:
            position = 0
        elif position == -1 and curr_z <= 0:
            position = 0
            
        signals.iloc[i] = position
    return signals

def compute_rolling_corr(df, s1, s2, window=30):
    """Calculates rolling correlation between two time-series"""
    # Using pandas rolling.corr() for dynamic window analysis
    return df[s1].rolling(window=window).corr(df[s2])

def run_adf_test(series):
    """Checks for stationarity (p-value < 0.05 indicates mean-reversion)"""
    result = adfuller(series.dropna())
    return {"test_stat": result[0], "p_value": result[1]}