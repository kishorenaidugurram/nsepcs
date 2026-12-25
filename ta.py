"""
Compatibility wrapper for 'ta' library using pandas_ta
"""
import pandas as pd
import pandas_ta

class RSIIndicator:
    def __init__(self, close, window=14):
        self._rsi = close.ta.rsi(length=window)

    def rsi(self):
        return self._rsi

class SMAIndicator:
    def __init__(self, close, window=20):
        self._sma = close.ta.sma(length=window)

    def sma_indicator(self):
        return self._sma

class EMAIndicator:
    def __init__(self, close, window=20):
        self._ema = close.ta.ema(length=window)

    def ema_indicator(self):
        return self._ema

class BollingerBands:
    def __init__(self, close, window=20, window_dev=2):
        bb = close.ta.bbands(length=window, std=window_dev)
        self._upper = bb[f'BBU_{window}_{window_dev}']
        self._middle = bb[f'BBM_{window}_{window_dev}']
        self._lower = bb[f'BBL_{window}_{window_dev}']

    def bollinger_hband(self):
        return self._upper

    def bollinger_mavg(self):
        return self._middle

    def bollinger_lband(self):
        return self._lower

class MACD:
    def __init__(self, close, window_slow=26, window_fast=12, window_sign=9):
        macd = close.ta.macd(fast=window_fast, slow=window_slow, signal=window_sign)
        self._macd = macd[f'MACD_{window_fast}_{window_slow}_{window_sign}']
        self._signal = macd[f'MACDs_{window_fast}_{window_slow}_{window_sign}']

    def macd(self):
        return self._macd

    def macd_signal(self):
        return self._signal

class ADXIndicator:
    def __init__(self, high, low, close, window=14):
        adx_df = high.to_frame('high').assign(low=low, close=close)
        adx = adx_df['close'].ta.adx(high=adx_df['high'], low=adx_df['low'], length=window)
        self._adx = adx[f'ADX_{window}']

    def adx(self):
        return self._adx

# Module namespaces for compatibility
class momentum:
    @staticmethod
    def RSIIndicator(close, window=14):
        return RSIIndicator(close, window)

class trend:
    @staticmethod
    def SMAIndicator(close, window=20):
        return SMAIndicator(close, window)

    @staticmethod
    def EMAIndicator(close, window=20):
        return EMAIndicator(close, window)

    @staticmethod
    def MACD(close, window_slow=26, window_fast=12, window_sign=9):
        return MACD(close, window_slow, window_fast, window_sign)

    @staticmethod
    def ADXIndicator(high, low, close, window=14):
        return ADXIndicator(high, low, close, window)

class volatility:
    @staticmethod
    def BollingerBands(close, window=20, window_dev=2):
        return BollingerBands(close, window, window_dev)
