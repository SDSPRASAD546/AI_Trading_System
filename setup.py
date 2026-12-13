import os
import requests
import json
import datetime
from pathlib import Path
from io import StringIO
import pandas as pd
from pandas.io.common import file_path_to_url
from telebot.apihelper import convert_gift_to_stars

from Fetch_Historical_Data import Fetch_Historical_Data
import time

class AppConfig():
    def __init__(self):
        self.today = ""
        self.from_day = ""
        self.History_Data_File_Path = ""
        self.Bhavcopy_Data_File_Path = ""
        self.historical_index_file_path = ""


class Setup:
    def __init__(self,config):
        self.config = config



    def authenticate(self):

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {os.getenv("UPSTOX_ACCESS_TOKEN")}'
        }

        return headers
    def get_holildays_list(self):
        for i in range(5):
            try:
                print(f"Trying to fetcch holidays list , attempt - {i}")
                url = 'https://api.upstox.com/v2/us/market/holidays'
                headers = self.authenticate()
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    holidays_data = json.loads(response.text)["data"]
                    holidays_df = pd.DataFrame(holidays_data)
                    holidays_df['date'] = pd.to_datetime(holidays_df['date'])
                    print("Holidays list successfully fetched")
                    # holidays_df.set_index('date', inplace=True)
                    return holidays_df

            except Exception as e:
                if i < 4:

                    print(f"something went wrong in get_holildays_list:  {e} Let me try again")
                else:
                    print("Failed to fetch holidays list after 5 attempts ")
                    return None


    def set_dates(self):
        holidays_df = self.get_holildays_list()
        if os.getenv('Test_Mode') == 'True':

            def is_trading_day(date):
                if date.weekday() < 5 and date not in holidays_df['date'].values:
                    return True
                return False

            today = datetime.datetime.now()
            while not is_trading_day(today):
                today -= datetime.timedelta(days = 1)

            os.environ['Today'] = today.strftime('%Y-%m-%d')

            from_day = today - datetime.timedelta(days=1)
            while not is_trading_day(from_day):
                from_day -= datetime.timedelta(days=1)
            os.environ['From_Day'] = from_day.strftime('%Y-%m-%d')

        else:
            self.today = datetime.datetime.now()
            self.from_date = self.today - datetime.timedelta(days=1)
            if self.ftoday.weekday() in [5, 6] or (holidays_df is not None and self.today in holidays_df['date'].values):
                print(f"Today is a holiday or weekend. No data will be fetched.")

    def check_history_file(self):
        pre_market_load = None
        try:
            history_path: str  = os.getenv('History_Data_File_Path')

            folder_path = Path(history_path)
            folder_path.parent.mkdir(parents=True, exist_ok=True)
            print(os.getenv("Today"), os.getenv("From_Date"))

            symbol_historical_file_path = folder_path / f'historical_data{os.getenv("Today")}.json'
            index_historical_file_path =  folder_path / f'historical_index_data{os.getenv("Today")}.json'

            if not os.path.exists(symbol_historical_file_path) and not os.path.exists(index_historical_file_path):
            #     with open(file_path, 'r') as f:
            #         data = json.load( f).read()
            #         key = data.keys(0).strip
            #         if not data.get(key, {}).get('candles', {}):
            #             print(f"historical_data{os.getenv('Today')}.json file is empty. Fetching data...")
            #             pre_market_load = Fetch_Historical_Data()
            #             pre_market_load.load_data_into_file()
            #             pre_market_load.load_nifty_index_data()
            #             print("Data fetched and saved successfully.")
            #         else
            #
            # else:
                print(f"historical_data{os.getenv('Today')}.json file is not found. Fetching data...")
                pre_market_load = Fetch_Historical_Data(config=self.config)
                pre_market_load.load_data_into_file()
                pre_market_load.load_nifty_index_data()


                print("Data fetched and saved successfully.")
                print(pre_market_load.nifty_df)
            else:

                self.config.historical_file_path = symbol_historical_file_path
                self.config.historical_index_file_path = index_historical_file_path

        except Exception as e:
            print(f"Something went wrong in Data folder creation: {e}")


    def get_nse_securities_bhavcopy(self):

        from_day = os.getenv('From_Day')

        if not from_day:
            raise ValueError("From_Day environment variable is missing")

        date_str = from_day.replace('-', '').strip()

        formatted_date = datetime.datetime.strptime(
            date_str, "%Y%m%d"
        ).strftime("%d%m%Y")

        print(f"Fetching Bhavcopy for: {formatted_date}")



        bhav_file_path = Path("Data/bhavcopy{date_str}.csv")

        if not bhav_file_path.exists():

            url = (
                "https://nsearchives.nseindia.com/products/content/"
                f"sec_bhavdata_full_{formatted_date}.csv"
            )

            headers = {
                "User-Agent": "Mozilla/5.0",
                "Accept": "text/csv,*/*"
            }

            for i in range(5):

                try:
                    print(f"Fetching Bhavcopy attempt {i + 1}/5")

                    resp = requests.get(
                        url,
                        headers=headers,
                        timeout=15
                    )

                    resp.raise_for_status()

                    if (
                            not resp.text.strip()
                            or "<html>" in resp.text[:500].lower()
                    ):
                        raise ValueError(
                            "NSE returned empty or HTML response"
                        )

                    df = pd.read_csv(StringIO(resp.text))

                    df.columns = df.columns.str.strip()

                    required_columns = {
                        'SYMBOL',
                        'SERIES',
                        'TTL_TRD_QNTY',
                        'DELIV_QTY',
                        'DELIV_PER'
                    }

                    if not required_columns.issubset(df.columns):
                        raise ValueError(
                            f"Unexpected CSV columns: {df.columns.tolist()}"
                        )

                    # Save only after successful validation
                    bhav_file_path.write_bytes(resp.content)

                    os.environ['Bhavcopy_File_Path'] = str(
                        bhav_file_path
                    )

                    print("Bhavcopy downloaded successfully")
                    break


                except Exception as e:

                    print(f"Attempt {i + 1} failed: {e}")

                    if i < 4:
                        time.sleep(5)
                    else:
                        print("Unable to fetch NSE Bhavcopy after 5 attempts.")
                        return None

        else:

            print(f"Bhavcopy already exists: {bhav_file_path}")

            os.environ['Bhavcopy_File_Path'] = str(
                bhav_file_path
            )


    def start(self):
        self.set_dates()
        self.check_history_file()
        self.get_nse_securities_bhavcopy()
