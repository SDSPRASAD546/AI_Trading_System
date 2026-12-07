import pandas as pd
import requests
from io import StringIO

date_str = "04122026"  # DDMMYYYY format (use latest trading day)
url = f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{date_str}.csv"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

resp = requests.get(url, headers=headers)
resp.raise_for_status()

df = pd.read_csv(StringIO(resp.text))
df.columns = df.columns.str.strip()
df["SYMBOL"] = df["SYMBOL"].str.strip()
df["SERIES"] = df["SERIES"].str.strip()

# Filter for a specific symbol
symbol_data = df[(df["SYMBOL"] == "RELIANCE") & (df["SERIES"] == "EQ")]
print(symbol_data[["SYMBOL", "CLOSE_PRICE", "TTL_TRD_QNTY", "DELIV_QTY", "DELIV_PER"]])

# from datetime import datetime,timedelta
# yesterday = datetime.now() - timedelta(days=1)
# print(yesterday.weekday())
