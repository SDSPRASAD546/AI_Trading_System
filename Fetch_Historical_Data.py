import datetime
import os
import time

import requests
import json
import pandas as pd

class Fetch_Historical_Data:

    def __init__(self):
        self.today = os.getenv('Today').strip()
        self.from_date = os.getenv('From_Day').strip()
        self.df = pd.read_json("NSE.json")
        self.symbol_df = pd.read_json("https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz")
        self.instrument_keys = self.symbol_df.loc[(self.symbol_df['instrument_type'] == 'EQ') | (self.symbol_df['instrument_type'] == 'NSE_INDEX|Nifty 50')]
        self.nifty_df = None
    def authenticate(self):

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {os.getenv("UPSTOX_ACCESS_TOKEN")}'
        }

        return headers




    def load_data_into_file(self):
        try:
            print(self.today,self.from_date)
            for i in range(5):  # range(len(self.instrument_keys)

                for j in range(5):
                    symbol = self.instrument_keys['name'].iloc[i]
                    instrument_key = self.instrument_keys['instrument_key'].iloc[i]
                    print(symbol, instrument_key)

                    url = f'https://api.upstox.com/v3/historical-candle/{instrument_key}/minutes/3/{self.today}/{self.from_date}'
                    headers = self.authenticate()
                    existing_data = {}

                    try:

                        print(f"try {j}...")
                        response = requests.get(url, headers=headers)
                        # Check the response status

                        if response.status_code == 200:
                            # Do something with the response data (e.g., print it)
                            print("response received seccessfully")
                            if os.path.exists("Data/historical_data.json"):
                                with open("Data/historical_data.json", "r") as f:
                                    existing_data = json.load(f)

                            data = json.loads(response.text)["data"]
                            symbolized_data = {symbol: data}
                            existing_data.update(symbolized_data)
                            with open("Data/historical_data.json", "w") as f:
                                f.write(json.dumps(existing_data, indent=4))
                            time.sleep(1)
                            break
                    except Exception as e:
                        if j < 4:
                            print(f"Error occurred: {e}. Retrying in 5 seconds...")
                            time.sleep(5)

                        else:

                            # Print an error message if the request was not successful
                            print(f"Error: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"something went wrong in load_data_into_file: {e}")

    def load_nifty_index_data(self):
        try:
            for j in range(3):
                instrument_key = 'NSE_INDEX|Nifty 50'
                url = f'https://api.upstox.com/v3/historical-candle/{instrument_key}/minutes/3/{self.today}/{self.from_date}'
                headers = self.authenticate()
                try:
                    print(f" in index try {j}...")
                    response = requests.get(url, headers=headers)
                    # Check the response status
                    if response.status_code == 200:
                        # Do something with the response data (e.g., print it)
                        data = json.loads(response.text)["data"]
                        self.nifty_df = pd.DataFrame(data, columns=["timestamp", "open", "high", "low", "close", "volume"])
                        self.nifty_df['symbol'] = 'NSE_INDEX|Nifty 50'
                        self.nifty_df["timestamp"] = pd.to_datetime(self.nifty_df["timestamp"], unit='ms')
                        self.nifty_df.set_index("timestamp", inplace=True)
                        print(self.nifty_df)
                        break
                    else:
                        raise ValueError
                except Exception as e:
                    if j < 2:
                        print(f"Error occurred: {e}. Retrying in 5 seconds...")
                        time.sleep(5)

                    else:

                        # Print an error message if the request was not successful
                        print(f"Retried 3 times and Error: {response.status_code} - {response.text}")

                        break
        except Exception as e:
            print(f"something went wrong in load_nifty_index_data: {e}")








