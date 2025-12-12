import yfinance as yf
from datetime import datetime, timedelta
import time

class StockService:
    @staticmethod
    def get_stock_price(symbol):
        try:
            ticker = yf.Ticker(symbol)

            # Try multiple methods to get the price
            # Method 1: Try fast_info first (fastest and most reliable)
            try:
                if hasattr(ticker, 'fast_info'):
                    price = ticker.fast_info.get('lastPrice') or ticker.fast_info.get('regularMarketPrice')
                    if price and price > 0:
                        return float(price)
            except:
                pass

            # Method 2: Try history with 5 days (more reliable than 1d)
            try:
                data = ticker.history(period='5d')
                if not data.empty and len(data) > 0:
                    return float(data['Close'].iloc[-1])
            except:
                pass

            # Method 3: Try history with 1 day
            try:
                data = ticker.history(period='1d')
                if not data.empty and len(data) > 0:
                    return float(data['Close'].iloc[-1])
            except:
                pass

            # Method 4: Try info dict (slowest but comprehensive)
            try:
                info = ticker.info
                price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
                if price and price > 0:
                    return float(price)
            except:
                pass

            return None
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None

    @staticmethod
    def get_stock_info(symbol):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                'symbol': symbol,
                'name': info.get('longName', symbol),
                'sector': info.get('sector', 'Unknown'),
                'price': info.get('currentPrice') or info.get('regularMarketPrice'),
                'change': info.get('regularMarketChange'),
                'change_percent': info.get('regularMarketChangePercent')
            }
        except Exception as e:
            print(f"Error fetching info for {symbol}: {e}")
            return None

    @staticmethod
    def get_multiple_prices(symbols):
        prices = {}
        for symbol in symbols:
            price = StockService.get_stock_price(symbol)
            if price:
                prices[symbol] = price
        return prices

    @staticmethod
    def get_historical_data(symbol, period='1mo'):
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period)
            if not data.empty:
                historical = []
                for index, row in data.iterrows():
                    historical.append({
                        'date': index.strftime('%Y-%m-%d'),
                        'close': float(row['Close'])
                    })
                return historical
            return []
        except Exception as e:
            print(f"Error fetching historical data for {symbol}: {e}")
            return []

    @staticmethod
    def search_stock(query):
        try:
            ticker = yf.Ticker(query.upper())
            info = ticker.info
            if 'symbol' in info or 'longName' in info:
                return {
                    'symbol': query.upper(),
                    'name': info.get('longName', query.upper()),
                    'sector': info.get('sector', 'Unknown')
                }
            return None
        except Exception as e:
            print(f"Error searching for stock {query}: {e}")
            return None

    @staticmethod
    def validate_symbol(symbol):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return 'symbol' in info or 'longName' in info
        except:
            return False

    @staticmethod
    def get_historical_price(symbol, target_date):
        """Get stock price for a specific date in the past"""
        try:
            from datetime import timedelta

            ticker = yf.Ticker(symbol)

            # Convert date to string if it's a date object
            if hasattr(target_date, 'strftime'):
                date_str = target_date.strftime('%Y-%m-%d')
            else:
                date_str = str(target_date)

            # Fetch historical data for the date (with buffer before and after)
            # We need a range because markets are closed on weekends/holidays
            start_date = target_date - timedelta(days=7)
            end_date = target_date + timedelta(days=1)

            data = ticker.history(start=start_date, end=end_date)

            if not data.empty:
                # Try to find the exact date first
                target_data = data[data.index.date == target_date]

                if not target_data.empty:
                    return float(target_data['Close'].iloc[0])

                # If exact date not found (weekend/holiday), get the most recent price before that date
                data_before = data[data.index.date <= target_date]
                if not data_before.empty:
                    return float(data_before['Close'].iloc[-1])

            return None
        except Exception as e:
            print(f"Error fetching historical price for {symbol} on {target_date}: {e}")
            return None
