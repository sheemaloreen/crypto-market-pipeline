# Crypto Market Dashboard

A pipeline I built that automatically pulls cryptocurrency price data every day, stores it in a cloud database, and shows the trends on a live dashboard.

**Live dashboard:** https://sheema-crypto-tracker.streamlit.app

## What this does

I wanted to build something that goes beyond a one-time analysis - instead of just loading a csv and drawing a chart, This one actually runs on its own every day: it pulls current prices for the top 25 cryptocurrencies from the CoinGecko API, cleans the data with Pandas, and saves it into an Oracle database. A GitHub Actions workflow triggers this automatically every day, so the data keeps growing over time without me doing anything manually. The dashboard reads from that database and shows how each coin's price is changing.

## How it's structured

CoinGecko API → Python (pull + clean data) → Oracle Database → Streamlit dashboard

GitHub Actions runs this daily, automatically.

## A few decisions I made and why

- **I split the database into two tables instead of one.** Coin info (name, symbol) goes in one table, and daily price snapshots go in another, linked by coin ID. If I put everything in one table, the same coin name would repeat in every single row forever, which is wasteful. This is basic database normalization, but it's the first time I actually built it myself.

- **The trend chart shows % change, not raw price.** My first version just plotted raw prices, and it looked broken - Bitcoin is worth tens of thousands of dollars and some coins are worth cents, so on the same chart the cheap coins just look like a flat line at zero. Switching to "% change from the first day I tracked it" actually lets you compare how much each coin is moving, regardless of its price.

- **It's fully automated.** The whole point was to not have to run this by hand every day. GitHub Actions handles that part, and it uses securely stored credentials instead of anything hardcoded in the code.

## Tech stack

- Python, Pandas, Requests — for pulling and cleaning the data
- Oracle Autonomous Database — for storage (normalized schema, connected using `python-oracledb`)
- GitHub Actions — for the daily automation
- Streamlit + Plotly — for the dashboard

## Running it yourself

```bash
git clone https://github.com/sheemaloreen/crypto-market-pipeline.git
cd crypto-market-pipeline
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

You'll need a `.env` file with:
'''
COINGECKO_API_KEY=your_key
ORACLE_USER=ADMIN
ORACLE_PASSWORD=your_password
ORACLE_WALLET_PASSWORD=your_wallet_password
ORACLE_DSN=your_dsn
'''

And your own Oracle wallet files in an `oracle_wallet/` folder. Then:
```bash
python fetch_data.py     # pulls and saves one day's data manually
streamlit run app.py     # runs the dashboard locally
```

## The bumps i faced

Getting the Oracle wallet authentication to work got a bit confusing- I had to get it working across three different environments (my own Windows machine, GitHub Actions which runs on Linux, and Streamlit Cloud), and each one needed the wallet files handled slightly differently. I hit a few issues - mixing up my database password with a separate wallet password, and figuring out how to safely pass credential files through GitHub Secrets since they only store plain text. It took a bit of trial and error, but I learned more about how real deployment work from debugging this than I would have from a tutorial that just worked on the first try.