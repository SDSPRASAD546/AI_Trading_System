import requests

import pandas as pd

# Set Pandas to display all rows and columns
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)



df = pd.read_json('E:\\Trading_Bot\\AI_Stock_System\\NSE.json')
df.head()


url = f'https://api.upstox.com/v3/historical-candle/NSE_INDEX|Nifty 50/minutes/3/2026-12-07/2026-12-04'

headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'Authorization': 'Bearer {eyJ0eXAiOiJKV1QiLCJrZXlfaWQiOiJza192MS4wIiwiYWxnIjoiSFMyNTYifQ.eyJzdWIiOiI1RUE5S0YiLCJqdGkiOiI2YjAyZTI1ZjZkNTgxZDAyM2JhNjk1ZjAiLCJpc011bHRpQ2xpZW50IjpmYWxzZSwiaXNQbHVzUGxhbiI6ZmFsc2UsImlhdCI6MTc5NTM1MTEzNSwiaXNzIjoidWRhcGktZ2F0ZXdheS1zZXJ2aWNlIiwiZXhwIjoxNzk1Mzg0ODAwfQ.T-TcRvbeS9nyx64rk0TLyU-MTZFrkiDJN-GlitelNUA}'
}

response = requests.get(url, headers=headers)

# Check the response status
if response.status_code == 200:
    # Do something with the response data (e.g., print it)
    print(response.json())
else:
    # Print an error message if the request was not successful
    print(f"Error: {response.status_code} - {response.text}")
