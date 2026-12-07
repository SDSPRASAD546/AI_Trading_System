import os
import requests
import json
import datetime
from pathlib import Path
from io import StringIO
import pandas as pd
from Fetch_Historical_Data import Fetch_Historical_Data
import time

class Setup:
    def __init__(self):
        pass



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
            today = datetime.datetime.now()
            from_date = today - datetime.timedelta(days=1)
            if today.weekday() in [5, 6] or (holidays_df is not None and today in holidays_df['date'].values):
                print(f"Today is a holiday or weekend. No data will be fetched.")

    def check_history_file(self):
        try:
            history_path = os.getenv('History_Data_File_Path')

            file_path = Path(history_path.strip())
            file_path.parent.mkdir(parents=True, exist_ok=True)
            print(f"History data folder created at {file_path}")
            if os.path.exists(f'Data/historical_data{os.getenv("Today")}.json'):
                with open('Data/historical_data.json', 'r') as f:
                    data = f.read()
                    if not data.strip():
                        print("historical_data.json file is empty. Fetching data...")
                        pre_market_load = Fetch_Historical_Data()
                        pre_market_load.load_data_into_file()
                        pre_market_load.load_nifty_index_data()
                        print("Data fetched and saved successfully.")
            else:
                print("historical_data.json file is not found. Fetching data...")
                pre_market_load = Fetch_Historical_Data()
                pre_market_load.load_data_into_file()
                pre_market_load.load_nifty_index_data()
                print("Data fetched and saved successfully.")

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

        file_path = Path('Data')
        file_path.mkdir(parents=True, exist_ok=True)

        bhav_file_path = file_path / f"bhavcopy{date_str}.csv"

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