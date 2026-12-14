# RSI divergence scanner

## Windows
Extract the ZIP first. Install Python 3.12 with the Python launcher if needed. Double-click Start_Windows.bat. The launcher creates a local virtual environment, installs dependencies and starts Streamlit. Keep the terminal open while using the app. Open http://localhost:8501 if needed. Press Ctrl+C to stop.

## Manual setup
From the extracted folder with Python 3.12, run these commands in a terminal.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Use python3 if your installation requires it. Run python test_app.py to check both filter settings and the Excel export with simulated prices.

## Streamlit Community Cloud
Copy app.py, scanner.py, requirements.txt and .streamlit/config.toml to the root of your own GitHub repository. Select that repository and app.py in the Streamlit deployment form. Use Python 3.12. Check your data provider's permissions before sharing market data. No credentials are bundled.

## Reading the results
Choose the market, interval and optional 52-week closing low, then scan. The two tables show current Wilder RSI (14) sorted ascending. The second price low must fall in the latest ten completed bars. RSI troughs may occur within two bars of price troughs. Confirmed means two later bars follow both second troughs. Developing patterns may disappear. Different patterns can put a symbol in both lists. The Excel file contains the same two lists.

The optional filter includes new and tied lowest closes over 364 calendar days. The reference uses daily closes through the selected period. For intraday scans it adds completed bars today in place of today's daily close. Regular exchange close times are approximate and do not handle special sessions. Timestamps are local bar labels. Check coverage before interpreting empty tables.

## Data access
NSE Indices provides the Nifty LargeMidcap 250 universe. Wikipedia provides S&P 500 and DAX tickers. Index membership proxies size. Lists are cached for six hours. An optional CSV with Symbol or Ticker column can replace the full selected constituent list. Prices are downloaded through yfinance on each scan. Internet access is required. Provider delays, rate limits or hosting restrictions may cause incomplete results. Retry later or run locally if a hosted instance cannot download prices. No charts, orders or backtesting are included.
