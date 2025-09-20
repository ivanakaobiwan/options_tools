#!/usr/bin/env python3

import yfinance as yf
from datetime import datetime, timedelta

tickers = ["AAPL", "GOOGL", "MSFT", "WFC", "VOO", "DAL"]
CC_FACTOR = 1.05
CSP_FACTOR = 0.95

def get_expiration(stock, target_days=None):
    expirations = stock.options
    if not expirations:
        return None
    expirations_sorted = sorted(expirations, key=lambda d: datetime.strptime(d, "%Y-%m-%d"))
    if target_days is None:
        return expirations_sorted[0]
    target_date = datetime.today() + timedelta(days=target_days)
    # Find closest expiration >= target_date
    for exp in expirations_sorted:
        exp_dt = datetime.strptime(exp, "%Y-%m-%d")
        if exp_dt >= target_date:
            return exp
    return expirations_sorted[-1]  # fallback

def get_option_premium(options_df, strike):
    if options_df.empty:
        return "N/A"
    row = options_df.iloc[(options_df['strike'] - strike).abs().argsort()[0]]
    premium = (row['bid'] + row['ask']) / 2
    return round(premium, 2)

def calculate_iv_rank(current_iv, iv_high, iv_low):
    if iv_high == iv_low:
        return 0
    return round((current_iv - iv_low) / (iv_high - iv_low) * 100, 2)

def get_option_data(stock, expiration, price):
    if expiration is None:
        return ("N/A", "N/A", "N/A", "N/A", "N/A")
    opt_chain = stock.option_chain(expiration)
    calls = opt_chain.calls
    puts = opt_chain.puts
    cc_strike = round(price * CC_FACTOR, 2)
    csp_strike = round(price * CSP_FACTOR, 2)
    cc_premium = get_option_premium(calls, cc_strike)
    csp_premium = get_option_premium(puts, csp_strike)
    return (expiration, cc_strike, cc_premium, csp_strike, csp_premium)

def main():
    rows = []
    for symbol in tickers:
        stock = yf.Ticker(symbol)
        hist = stock.history(period="1y")
        price = stock.history(period="1d")['Close'].iloc[-1]
        iv = stock.info.get('impliedVolatility', None)
        earnings_date = stock.calendar.get('Earnings Date')
        earnings_date = earnings_date[0].strftime("%Y-%m-%d") if earnings_date is not None else "N/A"

        # IV Rank
        if iv is not None:
            iv_high = hist['Close'].rolling(window=252).std().max()  # rough estimate
            iv_low = hist['Close'].rolling(window=252).std().min()
            iv_rank = calculate_iv_rank(iv, iv_high, iv_low)
        else:
            iv_rank = "N/A"

        # Nearest expiry data
        nearest_exp = get_expiration(stock)
        nearest_data = get_option_data(stock, nearest_exp, price)

        # One-month expiry (~30 days)
        one_month_exp = get_expiration(stock, target_days=30)
        one_month_data = get_option_data(stock, one_month_exp, price)

        rows.append({
            'Ticker': symbol,
            'Price': round(price, 2),
            'IV': round(iv,4) if iv else "N/A",
            'IV_Rank': iv_rank,
            'Earnings': earnings_date,
            'Nearest_Exp': nearest_data[0],
            'CC_Nearest': nearest_data[1],
            'CCPrem_Nearest': nearest_data[2],
            'CSP_Nearest': nearest_data[3],
            'CSPPrem_Nearest': nearest_data[4],
            'Month_Exp': one_month_data[0],
            'CC_Month': one_month_data[1],
            'CCPrem_Month': one_month_data[2],
            'CSP_Month': one_month_data[3],
            'CSPPrem_Month': one_month_data[4]
        })

    # Print table
    header = f"{'Ticker':<6} {'Price':<8} {'IV':<6} {'IV_Rank':<8} {'Earnings':<12} {'NearestExp':<12} {'CC':<6} {'CC$':<6} {'CSP':<6} {'CSP$':<6} {'MonthExp':<12} {'CC':<6} {'CC$':<6} {'CSP':<6} {'CSP$':<6}"
    print(header)
    print("-"*130)
    for r in rows:
        print(f"{r['Ticker']:<6} {r['Price']:<8} {r['IV']:<6} {r['IV_Rank']:<8} {r['Earnings']:<12} "
              f"{r['Nearest_Exp']:<12} {r['CC_Nearest']:<6} {r['CCPrem_Nearest']:<6} {r['CSP_Nearest']:<6} {r['CSPPrem_Nearest']:<6} "
              f"{r['Month_Exp']:<12} {r['CC_Month']:<6} {r['CCPrem_Month']:<6} {r['CSP_Month']:<6} {r['CSPPrem_Month']:<6}")

if __name__ == "__main__":
    main()



