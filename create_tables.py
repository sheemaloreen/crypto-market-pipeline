import oracledb
import os
from dotenv import load_dotenv

load_dotenv()

connection = oracledb.connect(
    user=os.getenv("ORACLE_USER"),
    password=os.getenv("ORACLE_PASSWORD"),
    dsn=os.getenv("ORACLE_DSN"),
    config_dir="oracle_wallet",
    wallet_location="oracle_wallet",
    wallet_password=os.getenv("ORACLE_WALLET_PASSWORD")
)

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE coins (
    coin_id VARCHAR2(50) PRIMARY KEY,
    symbol VARCHAR2(20),
    name VARCHAR2(100)
)
""")

cursor.execute("""
CREATE TABLE price_snapshots (
    snapshot_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    coin_id VARCHAR2(50) REFERENCES coins(coin_id),
    snapshot_date DATE,
    current_price NUMBER,
    market_cap NUMBER,
    total_volume NUMBER,
    price_change_pct_24h NUMBER
)
""")

connection.commit()
print("Tables created successfully.")

cursor.close()
connection.close()