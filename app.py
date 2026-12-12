"""BTC outlook app, part 1: prices and indicators (no AI yet)."""
import pandas as pd  # pyright: ignore[reportMissingImports,reportMissingModuleSource]
import streamlit as st  # pyright: ignore[reportMissingImports]
import yfinance as yf  # pyright: ignore[reportMissingImports]

st.set_page_config(page_title="BTC Outlook", page_icon="₿", layout="centered")


@st.cache_data(ttl=600, show_spinner="Fetching prices...")
def fetch_prices() -> pd.Series:
    """One year of daily BTC-USD closing prices."""
    history = yf.Ticker("BTC-USD").history(period="1y")
    if history.empty:
        raise ValueError("Yahoo returned no data")  # errors are not cached
    return history["Close"].dropna()


def rsi(close: pd.Series, window: int = 14) -> float:
    """Relative Strength Index using simple averages (0 to 100)."""
    change = close.diff()
    gain = change.clip(lower=0).rolling(window).mean()
    loss = (-change.clip(upper=0)).rolling(window).mean()
    return float((100 - 100 / (1 + gain / loss)).iloc[-1])


st.title("BTC outlook")
days = st.radio("Analysis period (days)", [7, 30, 90], index=1, horizontal=True)

try:
    close = fetch_prices()
except Exception as error:
    st.error(f"Could not get prices: {error}. Wait a minute and reload.")
    st.stop()

window = close.tail(days + 1)  # days + 1 prices give `days` daily changes
latest = float(close.iloc[-1])
change = (latest / float(window.iloc[0]) - 1) * 100
volatility = float(window.pct_change().std() * 100)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Latest price", f"${latest:,.0f}")
col2.metric(f"{days}-day change", f"{change:+.1f}%")
col3.metric("Daily volatility", f"{volatility:.1f}%")
col4.metric("RSI (14 days)", f"{rsi(close):.0f}")

chart = pd.DataFrame({
    "Price": close,
    "7-day average": close.rolling(7).mean(),
    "30-day average": close.rolling(30).mean(),
}).tail(days + 1)
st.line_chart(chart)

st.caption(
    "Data from Yahoo Finance. Today's price is still changing. "
    "For learning only, not financial advice."
)