import requests
import os
import pandas as pd
import json


def authenticate():
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f'Bearer {os.getenv("UPSTOX_ACCESS_TOKEN")}'
    }

    return headers
def get_holildays_list():
    try:
        url = 'https://api.upstox.com/v2/us/market/holidays'
        headers = authenticate()
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            holidays_data = json.loads(response.text)["data"]
            holidays_df = pd.DataFrame(holidays_data)
            holidays_df['date'] = pd.to_datetime(holidays_df['date'])
            print(holidays_df)
            # holidays_df.set_index('date', inplace=True)
            return holidays_df
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"something went wrong in get_holildays_list: {e}")
        return None

get_holildays_list()