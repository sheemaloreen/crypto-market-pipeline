import streamlit as st
import pandas as pd
import plotly.express as px
import oracledb
import os
import base64
import zipfile
import io
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Crypto Market Dashboard", layout="wide")


def get_secret(key):
    """Works both locally (.env) and on Streamlit Cloud (st.secrets)."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key)


def ensure_wallet():
    """
    Creates the oracle_wallet folder from the WALLET_B64 secret if it
    doesn't already exist.
    """
    if os.path.exists("oracle_wallet/tnsnames.ora"):
        return

    wallet_b64 = get_secret("WALLET_B64")

    if not wallet_b64:
        raise RuntimeError(
            "WALLET_B64 secret not found. Please add it to Streamlit secrets."
        )

    wallet_b64 = wallet_b64.strip().replace("\n", "").replace("\r", "")

    wallet_bytes = base64.b64decode(wallet_b64)

    os.makedirs("oracle_wallet", exist_ok=True)

    with zipfile.ZipFile(io.BytesIO(wallet_bytes)) as z:
        z.extractall("oracle_wallet")


# Make sure the wallet exists before connecting
ensure_wallet()


@st.cache_data(ttl=3600)
def load_data():

    connection = oracledb.connect(
        user=get_secret("ORACLE_USER"),
        password=get_secret("ORACLE_PASSWORD"),
        dsn=get_secret("ORACLE_DSN"),
        config_dir="oracle_wallet",
        wallet_location="oracle_wallet",
        wallet_password=get_secret("ORACLE_WALLET_PASSWORD")
    )

    query = """
        SELECT p.coin_id,
               c.name,
               c.symbol,
               p.snapshot_date,
               p.current_price,
               p.market_cap,
               p.total_volume,
               p.price_change_pct_24h
        FROM price_snapshots p
        JOIN coins c
          ON p.coin_id = c.coin_id
        ORDER BY p.snapshot_date
    """

    df = pd.read_sql(query, con=connection)

    connection.close()

    return df


df = load_data()

st.title("📊 Crypto Market Dashboard")

st.caption(
    "Live data pulled daily via an automated pipeline — CoinGecko API → Oracle Autonomous DB → Streamlit"
)

if df["SNAPSHOT_DATE"].nunique() < 7:
    st.info(
        f"📅 Currently tracking {df['SNAPSHOT_DATE'].nunique()} day(s) of data — "
        "trends will become more visible as the automated pipeline collects more history."
    )

latest_date = df["SNAPSHOT_DATE"].max()

latest = df[df["SNAPSHOT_DATE"] == latest_date]

col1, col2, col3 = st.columns(3)

col1.metric("Coins Tracked", latest["COIN_ID"].nunique())
col2.metric("Latest Snapshot", str(latest_date))
col3.metric("Total Snapshots Collected", len(df))

coin_list = sorted(df["NAME"].unique())

selected_coins = st.multiselect(
    "Select coins to compare",
    coin_list,
    default=coin_list[:5]
)

filtered = df[df["NAME"].isin(selected_coins)]

st.subheader("Price Trend Over Time (% change from first recorded day)")

# Normalize each coin's price to % change from its own first snapshot —
# puts wildly different-priced coins (e.g. Bitcoin vs. a $0.50 coin) on the same scale
trend_df = filtered.sort_values("SNAPSHOT_DATE").copy()
trend_df["PCT_CHANGE"] = (
    trend_df.groupby("NAME")["CURRENT_PRICE"]
    .transform(lambda x: (x / x.iloc[0] - 1) * 100)
)

fig = px.line(
    trend_df,
    x="SNAPSHOT_DATE",
    y="PCT_CHANGE",
    color="NAME",
    markers=True,
    labels={"PCT_CHANGE": "% Change", "SNAPSHOT_DATE": "Date"}
)
fig.update_layout(yaxis_ticksuffix="%")

st.plotly_chart(fig, width="stretch")

st.subheader(f"Latest Snapshot — {latest_date}")

st.dataframe(
    latest[
        [
            "NAME",
            "SYMBOL",
            "CURRENT_PRICE",
            "MARKET_CAP",
            "TOTAL_VOLUME",
            "PRICE_CHANGE_PCT_24H",
        ]
    ]
    .sort_values("MARKET_CAP", ascending=False)
    .reset_index(drop=True)
)