import datetime

import pandas
import os
import json
#import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from io import StringIO
import requests
from pathlib import Path
from Fetch_Historical_Data import Fetch_Historical_Data



class Premarket_TechnicalIndicators:
    def __init__(self,config):
        self.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'io']
        self.mdf = pd.DataFrame() #Master Data Frame
        self.index_mdf = pd.DataFrame()
        self.config = config


    def wilder_smoother(self, series, period=14):
        return series.ewm(alpha=1 / period, adjust=False).mean()

    def moving_average(self, window=7):
        self.mdf['sma'] = self.mdf.groupby('symbol')['close'].transform(lambda x: x.rolling(window=window).mean())

    def exponential_moving_average(self, span=9):
        self.mdf['9_ema'] = self.mdf.groupby('symbol')['close'].transform(lambda x : x.ewm(span=span, adjust=False).mean())

    def relative_strength_index(self,group_data, period=14):
        symbol = group_data.name
        group = pd.DataFrame(group_data).copy()
        delta = group['close'].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        group['RSI'] = rsi
        group['symbol'] = symbol
        return group

    #create Master Data Frame
    def create_MDF(self):

        rawdata = {}
        index_rawdata = {}
        all_data = []
        i_all_data = []
        try:
            if os.path.exists(f"Data/historical_data{self.config.today}.json"):
                with open(f"Data/historical_data{self.config.today}.json", "r") as f:
                   rawdata = json.load(f)


            else:
                print(f"historical_data{self.config.today}.json file does not exist. --> from technical indicators (createMDF) ")


            if os.path.exists(self.config.historical_index_file_path):
                with open(self.config.historical_index_file_path, "r") as file:
                    index_rawdata = json.load(file)
            else:
                print("historical_index_file_path is not found")
        except Exception as e:
            print(f"Error reading historical_data{self.config.today}.json: {e}")

        for symbol,candle_Data in rawdata.items():
            data = candle_Data['candles']
            temp_df = pd.DataFrame(data, columns=self.columns)
            temp_df.insert(0, 'symbol', symbol)
            temp_df['time_frame'] = 5
            temp_df['timestamp'] = pd.to_datetime(temp_df['timestamp'])
            all_data.append(temp_df)

        self.mdf = pd.concat(all_data, ignore_index=True)

        self.mdf = self.mdf.sort_values(
            by=['symbol', 'timestamp']
        ).reset_index(drop=True)
        for i_symbol,i_candle_Data in index_rawdata.items():
            i_data = i_candle_Data['candles']
            i_temp_df = pd.DataFrame(i_data, columns=self.columns)
            i_temp_df.insert(0, 'symbol', i_symbol)
            i_temp_df['time_frame'] = 5
            i_temp_df['timestamp'] = pd.to_datetime(i_temp_df['timestamp'])
            i_all_data.append(i_temp_df)

        self.index_mdf = pd.concat(i_all_data, ignore_index=True)

        self.index_mdf = self.index_mdf.sort_values(
            by=['symbol', 'timestamp']
        ).reset_index(drop=True)

        return self.mdf,self.index_mdf



    def ADX (self,group_data ,period=14):
        symbol = group_data.name
        group = pd.DataFrame(group_data).copy()
        upmove = group['high'].diff()
        downmove = -group['low'].diff()
        group['updm'] = upmove.where((upmove > downmove) & (upmove > 0), 0)
        group['downdm'] = downmove.where((downmove > upmove) & (downmove > 0), 0)
        previous_close = group['close'].shift(1)
        group['tr'] = pd.concat([group['high'] - group['low'], (group['high'] - previous_close).abs(), (group['low'] - previous_close).abs()], axis=1).max(axis=1)

        group['ATR'] = self.wilder_smoother(group['tr'], period)
        group['+dms'] = self.wilder_smoother(group['updm'], period)
        group['-dms'] = self.wilder_smoother(group['downdm'], period)
        group['+di'] = 100 * (group['+dms'] / group['ATR'])
        group['-di'] = 100 * (group['-dms'] / group['ATR'])
        denominator = group['+di'] + group['-di']
        group['DX'] = 100 * (group['+di'] - group['-di']).abs() / denominator.replace(0, np.nan)
        group['ADX'] = self.wilder_smoother(group['DX'],period)
        group['symbol'] = symbol
        return group.drop(columns=['updm', 'downdm', 'tr', '+dms', '-dms', '+di', '-di', 'DX'], inplace=False)

    def super_trend(self,grouped_data,multipler=3):
        symbol = grouped_data.name
        group = pd.DataFrame(grouped_data).copy()
        group['HL'] = (group['high'] + group['low']) / 2

        group['TR'] = pd.concat([
            group['high'] - group['low'],
            (group['high'] - group['close'].shift(1)).abs(),
            (group['low'] - group['close'].shift(1)).abs()
        ], axis=1).max(axis=1)

        # Wilder's ATR
        group['ATR_ST'] = group['TR'].ewm(
            alpha=1 / 10,
            adjust=False,
            min_periods=10
        ).mean()

        #base upper band and lower band
        # group['bub'] = group['HL'] + (multipler * group['ATR']) #here i am using ATR from ADX function which is 14 insted of 10
        # group['blb'] = group['HL'] - (multipler * group['ATR'])
        group['bub'] = group['HL'] + (3 * group['ATR_ST'])
        group['blb'] = group['HL'] - (3 * group['ATR_ST'])
        if 'fub' not in group.columns or group['fub'].isna().all():
            group['fub'] = group['bub']
        else:
            group['fub'] = group['bub'].where(((group['bub'] < group['fub'].shift(1)) | (group['close'].shift(1) > group['fub'].shift(1))),group['fub'].shift(1))

        if 'flb' not in group.columns or group['flb'].isna().all():
            group['flb'] = group['blb']
        else:
            group['flb'] = group['blb'].where(((group['blb'] > group['flb'].shift(1)) | (group['close'].shift(1) < group['flb'].shift(1))),group['flb'].shift(1))

        group['supertrend'] = group['flb'].where(group['close'] > group['flb'], group['fub'])

        group['symbol'] = symbol
        return group.drop(columns=['HL', 'bub', 'blb','fub','flb'], inplace=False)

    def caluculate_macd(self):
        self.mdf['12_ema'] = self.mdf.groupby('symbol')['close'].transform(
            lambda x: x.ewm(span=12, adjust=False).mean())
        self.mdf['26_ema'] = self.mdf.groupby('symbol')['close'].transform(
            lambda x: x.ewm(span=26, adjust=False).mean())
        self.mdf['macd_line_diff'] = self.mdf['12_ema'] - self.mdf['26_ema']
        self.mdf['macd_signal_line'] = self.mdf.groupby('symbol')['macd_line_diff'].transform(
            lambda x: x.ewm(span=9, adjust=False).mean())
        self.mdf['macd_histogram'] = self.mdf['macd_line_diff'] - self.mdf['macd_signal_line']
        self.mdf.drop(columns=['12_ema', '26_ema'], inplace=True)



    def load_bhavcopy_data(self, bhav_path):

        if not bhav_path:
            return {}
        try:
            bhavcopy_df = pd.read_csv(bhav_path)
            bhavcopy_df.columns = bhavcopy_df.columns.str.strip()
            bhavcopy_df["SYMBOL"] = bhavcopy_df["SYMBOL"].str.strip()
            bhavcopy_df["SERIES"] = bhavcopy_df["SERIES"].str.strip()
            bhavcopy_df['TTL_TRD_QNTY'] = pd.to_numeric(bhavcopy_df['TTL_TRD_QNTY'], errors='coerce')
            bhavcopy_df['DELIV_QTY'] = pd.to_numeric(bhavcopy_df['DELIV_QTY'], errors='coerce')
            bhavcopy_df['delivery_percentage'] = (bhavcopy_df['DELIV_QTY'] / bhavcopy_df['TTL_TRD_QNTY'].replace(0, float('nan'))) * 100

            return bhavcopy_df.set_index('SYMBOL')['delivery_percentage'].to_dict()
        except Exception as e:
            print(f"Error loading bhavcopy data: {e}")
            return {}
    # Volumn check calculation
    def caluculate_volume_check(self,group,dic_lookup, window=20):
        symbol = group.name
        group['volume_sma'] = group['volume'].transform(lambda x: x.rolling(window=window).mean())
        group['relative_volume'] = group['volume'] / group['volume_sma']
        group['symbol'] = symbol
        group['Day_volume_delivery_percentage'] = dic_lookup.get(symbol, np.nan)
        return group

    def Accumulation_and_Distribution(self,group):
        symbol = group.name
        group = group.copy()
        #step 1
        group['signed_volume'] = np.where(group['close'] > group['open'], group['volume'], np.where(group['close'] < group['open'], -group['volume'], 0))
        group['OBV'] = group['signed_volume'].cumsum()

        #step 2
        group['MFM'] = ((group['close'] - group['low']) - (group['high'] - group['close'])) / (group['high'] - group['low'])

        #step 3
        group['MFV'] = group['MFM'] * group['volume']

        #step 4
        if 'AD' not in group.columns or group['AD'].isna().all():
            group['AD'] = 0
        group['AD'] = group['MFV'].fillna(0) + group['AD'].shift(1).fillna(0)
        group['symbol'] = symbol
        return group.drop(columns=['signed_volume'], inplace=False)
    def cmf_20(self,group):
        symbol = group.name
        group = group.copy()
        group['CMF_20'] = group['MFV'].fillna(0).rolling(window=20).sum() / group['volume'].fillna(0).rolling(window=20).sum()
        group['symbol'] = symbol
        return group.drop(columns=['MFM', 'MFV'], inplace=False)

    def ATR_Ratio(self,group):
        symbol = group.name
        group = pd.DataFrame(group).copy()
        group['ATR_Ratio'] = (group['ATR'] / group['close'])
        group['symbol'] = symbol
        return group

    def boilinger_bands(self,group, window=20, num_std_dev=2):
        symbol = group.name
        group = pd.DataFrame(group).copy()
        group['MA'] = group['close'].rolling(window=window).mean()
        group['STD'] = ((group['close'] - group['MA']).pow(2).rolling(window=20).mean().pow(0.5))
        group['Upper_Band'] = group['MA'] + (num_std_dev * group['STD'])
        group['Lower_Band'] = group['MA'] - (num_std_dev * group['STD'])
        group['symbol'] = symbol
        return group.drop(columns=['MA', 'STD'], inplace=False)

    def rank_leaders_and_laggers(self, group):
        symbol = group.name
        group = group.copy()
        nifty = self.index_mdf.copy()


        group["timestamp"] = pd.to_datetime(group["timestamp"])
        nifty["timestamp"] = pd.to_datetime(nifty["timestamp"])

        # Use the same calendar date for each stock and Nifty candle
        group["date"] = group["timestamp"].dt.date
        nifty["date"] = nifty["timestamp"].dt.date


        stock_daily_close = (group.sort_values("timestamp").groupby("date")["close"].last())
        nifty_daily_close = (nifty.sort_values("timestamp").groupby("date")["close"].last())

        print(nifty_daily_close)
        nifty_daily_returns = {days: nifty_daily_close.pct_change(periods=days) * 100 for days in (1, 5, 10, 20) }

        group = group.sort_values("timestamp")

        for days in (1, 5, 10, 20):
            stock_return_col = f"return_in_last_{days}D"
            index_return_col = f"index_return_in_last_{days}D"

            stock_returns = stock_daily_close.pct_change(periods=days) * 100
            group[stock_return_col] = group["date"].map(stock_returns)
            group[index_return_col] = group["date"].map(nifty_daily_returns[days])

        group["relative_strength_20D"] = ( group["return_in_last_20D"] - group["index_return_in_last_20D"])
        group["symbol"] = symbol

        return group

    def start_technical_indicators_analysis(self):

        self.mdf,self.index_mdf = self.create_MDF()

        self.moving_average()
        self.exponential_moving_average()

        self.mdf = (self.mdf.groupby('symbol',group_keys= False).apply(self.relative_strength_index))
        print("print",self.mdf.columns)

        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.ADX,period=14))
        #Rate of change technical indicator
        self.mdf['ROC'] = self.mdf.groupby('symbol')['close'].transform(lambda x: ((x - x.shift(10)) / x.shift(10)) * 100)
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.super_trend,multipler=3))
        self.caluculate_macd()
        bhav_path = os.getenv('Bhavcopy_File_Path').strip() # for Delivery percentage calculation
        dic_lookup = self.load_bhavcopy_data(bhav_path)
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.caluculate_volume_check,dic_lookup , window=20))
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.Accumulation_and_Distribution))
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.cmf_20))
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.ATR_Ratio))
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.boilinger_bands, window=20, num_std_dev=2))
        self.mdf = (self.mdf.groupby('symbol', group_keys=False).apply(self.rank_leaders_and_laggers))


    def display_df(self):
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 200)
        pd.set_option('display.max_rows', 50)
        pd.set_option('display.float_format', '{:.2f}'.format)
        pd.set_option("display.precision", 8)

        print(self.mdf.groupby('symbol').tail(1))
# class Show_Technical_Anlaysis:
#     def __init__(self, mdf):
#         self.mdf = mdf
#     def show_ema(self):
#         print(self.mdf.groupby('symbol').tail(1))
#         plt.figure(figsize=(12, 6))
#         #for symbol in self.mdf['symbol'].unique():
#         symbol_data = self.mdf[self.mdf['symbol'] == 'ENVIRO INFRA ENGINEERS L']
#         #plt.plot(symbol_data['timestamp'], symbol_data['close'], label=f'ENVIRO INFRA ENGINEERS L Close Price', marker = '*')
#         plt.plot(symbol_data['timestamp'], symbol_data['ROC'], label=f'ENVIRO INFRA ENGINEERS L 9 EMA', linestyle='--', marker = '.')
#
#         plt.title('Close Price and 9 EMA for Symbols')
#         plt.xlabel('Timestamp')
#         plt.ylabel('Price')
#         plt.legend()
#         plt.grid()
#         plt.show()
