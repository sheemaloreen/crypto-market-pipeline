import requests
import os
import pandas as pd
import oracledb
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()

# --- Extract from CoinGecko ---
api_key = os.getenv("COINGECKO_API_KEY")
url = "https://api.coingecko.com/api/v3/coins/markets"
params = {
    "x_cg_demo_api_key": api_key,
    "vs_currency": "usd",
    "order": "market_cap_desc",
    "per_page": 25,
    "page": 1,
    "price_change_percentage": "24h"
}

response = requests.get(url, params=params)
data = response.json()

df = pd.DataFrame(data)
df = df[[
    "id", "symbol", "name", "current_price",
    "market_cap", "total_volume", "price_change_percentage_24h"
]]
df["snapshot_date"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")

print(df.head(10))
print(f"Total coins pulled: {len(df)}")

# --- Local CSV backup ---
os.makedirs("data", exist_ok=True)
filename = f"data/snapshot_{df['snapshot_date'][0]}.csv"
df.to_csv(filename, index=False)
print(f"Saved to {filename}")

# --- Load into Oracle ---
connection = oracledb.connect(
    user=os.getenv("ORACLE_USER"),
    password=os.getenv("ORACLE_PASSWORD"),
    dsn=os.getenv("ORACLE_DSN"),
    config_dir="oracle_wallet",
    wallet_location="oracle_wallet",
    wallet_password=os.getenv("ORACLE_WALLET_PASSWORD")
)
cursor = connection.cursor()

for _, row in df.iterrows():
    cursor.execute("""
        MERGE INTO coins c
        USING (SELECT :coin_id AS coin_id FROM dual) src
        ON (c.coin_id = src.coin_id)
        WHEN NOT MATCHED THEN
            INSERT (coin_id, symbol, name)
            VALUES (:coin_id, :symbol, :name)
    """, coin_id=row["id"], symbol=row["symbol"], name=row["name"])

    cursor.execute("""
        INSERT INTO price_snapshots
            (coin_id, snapshot_date, current_price, market_cap, total_volume, price_change_pct_24h)
        VALUES (:coin_id, TO_DATE(:snapshot_date, 'YYYY-MM-DD'), :price, :market_cap, :volume, :change_pct)
    """,
        coin_id=row["id"],
        snapshot_date=row["snapshot_date"],
        price=row["current_price"],
        market_cap=row["market_cap"],
        volume=row["total_volume"],
        change_pct=row["price_change_percentage_24h"]
    )

connection.commit()
print(f"Inserted {len(df)} rows into Oracle.")

cursor.close()
connection.close()