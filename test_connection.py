import oracledb
import os
from dotenv import load_dotenv

load_dotenv()

print("Testing connection with:")
print("  USER:", os.getenv("ORACLE_USER"))
print("  DSN:", os.getenv("ORACLE_DSN"))
print("  PASSWORD length:", len(os.getenv("ORACLE_PASSWORD") or ""))
print("  WALLET_PASSWORD length:", len(os.getenv("ORACLE_WALLET_PASSWORD") or ""))

connection = oracledb.connect(
    user=os.getenv("ORACLE_USER"),
    password=os.getenv("ORACLE_PASSWORD"),
    dsn=os.getenv("ORACLE_DSN"),
    config_dir="oracle_wallet",
    wallet_location="oracle_wallet",
    wallet_password=os.getenv("ORACLE_WALLET_PASSWORD")
)

print("SUCCESS: Connected to Oracle!")
connection.close()