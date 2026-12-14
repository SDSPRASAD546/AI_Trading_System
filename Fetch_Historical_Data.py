import datetime
import os
import time
from dataclasses import field
#from multiprocessing.connection import rebuild_pipe_connection
from pathlib import Path

import requests
import json
import pandas as pd

class Fetch_Historical_Data:

    def __init__(self,config):
        self.config = config

        self.today = self.config.today
        self.from_date = self.config.from_day
        self.df = pd.read_json("NSE.json")
        self.symbol_df = pd.read_json("https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz")
        self.instrument_keys = self.symbol_df.loc[(self.symbol_df['instrument_type'] == 'EQ')]
        self.nifty_df = None
    def authenticate(self):

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {os.getenv("UPSTOX_ACCESS_TOKEN")}'
        }

        return headers


    def write_data_into_file(self,file_path,symbol,response):
        existing_data = {}

        try:
            if os.path.exists(file_path):
                with open(file_path, "r") as f:
                    existing_data = json.load(f)

            data = json.loads(response.text)["data"]
            symbolized_data = {symbol: data}
            existing_data.update(symbolized_data)
            with open(file_path, "w") as f:
                f.write(json.dumps(existing_data, indent=4))

        except Exception as e:
            print(f"something went wrong in write_data_into_file: {e}")

    def load_data_into_file(self):
        response = None
        file_path = Path(f"Data/historical_data{self.config.today}.json")
        print(self.today,self.from_date)
        try:
            for i in range(5):  # range(len(self.instrument_keys)

                for j in range(5):
                    symbol = self.instrument_keys['name'].iloc[i]
                    instrument_key = self.instrument_keys['instrument_key'].iloc[i]
                    print(symbol, instrument_key)

                    url = f'https://api.upstox.com/v3/historical-candle/{instrument_key}/minutes/3/{self.today}/{self.from_date}'
                    headers = self.authenticate()
                    try:
                        print(f"try {j}...")
                        response = requests.get(url, headers=headers)
                        # Check the response status
                        if response.status_code == 200:
                            # Do something with the response data (e.g., print it)
                            print("response received seccessfully")
                            self.write_data_into_file(file_path,symbol,response)
                            print("Successfully loaded symbols historical data")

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
        file_path = Path(f"Data/historical_index_data{os.getenv('Today')}.json")
        print(file_path)

        #update historical_index_file_path
        self.config.historical_index_file_path = file_path
        print( "from load index data fnc",self.config.historical_index_file_path)
        try:
            for j in range(3):
                instrument_key = 'NSE_INDEX|Nifty 50'
                url = f'https://api.upstox.com/v3/historical-candle/{instrument_key}/minutes/3/{self.today}/{self.from_date}'
                headers = self.authenticate()
                try:
                    print(f" in index try {j}...")
                    response = requests.get(url, headers=headers)
                    # Check the response status
                    print(response.status_code)

                    if response.status_code == 200:
                        # Do something with the response data (e.g., print it)
                        self.write_data_into_file(file_path=file_path,symbol=instrument_key,response=response)
                        print("Successfully loaded symbols historical data")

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
