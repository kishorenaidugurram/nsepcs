"""
Wrapper module for ta package using pandas and pandas_ta
This allows the app to work without the original ta package
"""
import pandas as pd
import numpy as np
import pandas_ta

class RSIIndicator:
    def __init__(self, close, window=14):
        self.rsi_val = pd.Series(close).ta.rsi(length=window)

    def rsi(self):
        return self.rsi_val

class SMAIndicator:
    def __init__(self, close, window=20):
        self.sma_val = pd.Series(close).ta.sma(length=window)

    def sma_indicator(self):
        return self.sma_val

class EMAIndicator:
    def __init__(self, close, window=20):
        self.ema_val = pd.Series(close).ta.ema(length=window)

    def ema_indicator(self):
        return self.ema_val

class BollingerBands:
    def __init__(self, close, window=20, num_std=2):
        df = pd.DataFrame({'close': close})
        df.ta.bbands(length=window, std=num_std, append=True)

        # Extract the bands
        col_names = df.columns
        bb_cols = [c for c in col_names if 'BBL' in c or 'BBM' in c or 'BBU' in c]

        if len(bb_cols) >= 3:
            # Sort to get L, M, U in order
            bb_cols.sort()
            self.bb_lower = df[bb_cols[0]].values
            self.bb_middle = df[bb_cols[1]].values
            self.bb_upper = df[bb_cols[2]].values
        else:
            # Fallback calculation
            sma = pd.Series(close).ta.sma(length=window)
            std = pd.Series(close).rolling(window).std()
            self.bb_middle = sma
            self.bb_upper = sma + (num_std * std)
            self.bb_lower = sma - (num_std * std)

    def bollinger_hband(self):
        return self.bb_upper

    def bollinger_lband(self):
        return self.bb_lower

    def bollinger_mavg(self):
        return self.bb_middle

class MACD:
    def __init__(self, close, fast=12, slow=26, signal=9):
        s = pd.Series(close)
        df = pd.DataFrame({'close': close})
        df.ta.macd(fast=fast, slow=slow, signal=signal, append=True)

        col_names = df.columns
        macd_col = [c for c in col_names if 'MACD_' in c and 'SIGNAL' not in c and 'HIST' not in c]
        signal_col = [c for c in col_names if 'SIGNAL' in c]
        hist_col = [c for c in col_names if 'HIST' in c]

        self.macd_val = df[macd_col[0]].values if macd_col else s.ewm(span=fast).mean() - s.ewm(span=slow).mean()
        self.signal_val = df[signal_col[0]].values if signal_col else pd.Series(self.macd_val).ewm(span=signal).mean().values
        self.hist_val = df[hist_col[0]].values if hist_col else self.macd_val - self.signal_val

    def macd(self):
        return self.macd_val

    def macd_signal(self):
        return self.signal_val

    def macd_diff(self):
        return self.hist_val

class ADXIndicator:
    def __init__(self, high, low, close, window=14):
        df = pd.DataFrame({'high': high, 'low': low, 'close': close})
        df.ta.adx(length=window, append=True)

        col_names = df.columns
        adx_col = [c for c in col_names if 'ADX' in c]

        self.adx_val = df[adx_col[0]].values if adx_col else self._calculate_adx(high, low, close, window)

    def _calculate_adx(self, high, low, close, window=14):
        # Simple ADX calculation
        high = pd.Series(high)
        low = pd.Series(low)
        close = pd.Series(close)

        plus_dm = high.diff().clip(lower=0)
        minus_dm = -low.diff().clip(upper=0)
        plus_dm[plus_dm < minus_dm] = 0
        minus_dm[minus_dm < plus_dm] = 0

        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)

        plus_di = 100 * plus_dm.rolling(window).sum() / tr.rolling(window).sum()
        minus_di = 100 * minus_dm.rolling(window).sum() / tr.rolling(window).sum()

        di_diff = (plus_di - minus_di).abs()
        di_sum = plus_di + minus_di
        di_ratio = di_diff / di_sum.replace(0, np.nan)

        adx = 100 * di_ratio.ewm(span=window).mean()
        return adx.fillna(0).values

    def adx(self):
        return self.adx_val

class AverageTrueRange:
    def __init__(self, high, low, close, window=14):
        df = pd.DataFrame({'high': high, 'low': low, 'close': close})
        df.ta.atr(length=window, append=True)

        col_names = df.columns
        atr_col = [c for c in col_names if 'ATR' in c]

        self.atr_val = df[atr_col[0]].values if atr_col else self._calculate_atr(high, low, close, window)

    def _calculate_atr(self, high, low, close, window=14):
        high = pd.Series(high)
        low = pd.Series(low)
        close = pd.Series(close)

        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)

        return tr.rolling(window).mean().values

    def average_true_range(self):
        return self.atr_val

class StochasticOscillator:
    def __init__(self, high, low, close, k_window=14, d_window=3):
        df = pd.DataFrame({'high': high, 'low': low, 'close': close})
        df.ta.stoch(k=k_window, d=d_window, append=True)

        col_names = df.columns
        stoch_k_col = [c for c in col_names if 'STOCHk' in c or 'STOCH_K' in c]

        self.stoch_k = df[stoch_k_col[0]].values if stoch_k_col else self._calculate_stoch(high, low, close, k_window)

    def _calculate_stoch(self, high, low, close, window=14):
        high = pd.Series(high)
        low = pd.Series(low)
        close = pd.Series(close)

        low_min = low.rolling(window).min()
        high_max = high.rolling(window).max()

        stoch_k = 100 * (close - low_min) / (high_max - low_min)
        return stoch_k.fillna(0).values

    def stoch(self):
        return self.stoch_k

class WilliamsRIndicator:
    def __init__(self, high, low, close, window=14):
        df = pd.DataFrame({'high': high, 'low': low, 'close': close})
        df.ta.willr(length=window, append=True)

        col_names = df.columns
        willr_col = [c for c in col_names if 'WILLR' in c]

        self.willr_val = df[willr_col[0]].values if willr_col else self._calculate_willr(high, low, close, window)

    def _calculate_willr(self, high, low, close, window=14):
        high = pd.Series(high)
        low = pd.Series(low)
        close = pd.Series(close)

        high_max = high.rolling(window).max()
        low_min = low.rolling(window).min()

        willr = -100 * (high_max - close) / (high_max - low_min)
        return willr.fillna(0).values

    def williams_r(self):
        return self.willr_val

# Namespace classes for organization
class momentum:
    @staticmethod
    def RSIIndicator(close, window=14):
        return RSIIndicator(close, window)

    @staticmethod
    def StochasticOscillator(high, low, close, k_window=14, d_window=3):
        return StochasticOscillator(high, low, close, k_window, d_window)

    @staticmethod
    def WilliamsRIndicator(high, low, close, window=14):
        return WilliamsRIndicator(high, low, close, window)

class trend:
    @staticmethod
    def SMAIndicator(close, window=20):
        return SMAIndicator(close, window)

    @staticmethod
    def EMAIndicator(close, window=20):
        return EMAIndicator(close, window)

    @staticmethod
    def MACD(close, fast=12, slow=26, signal=9):
        return MACD(close, fast, slow, signal)

    @staticmethod
    def ADXIndicator(high, low, close, window=14):
        return ADXIndicator(high, low, close, window)

class volatility:
    @staticmethod
    def BollingerBands(close, window=20, num_std=2):
        return BollingerBands(close, window, num_std)

    @staticmethod
    def AverageTrueRange(high, low, close, window=14):
        return AverageTrueRange(high, low, close, window)
