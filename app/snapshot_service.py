from datetime import date
from app.models import Portfolio, PortfolioStock, DailySnapshot
from app.stock_service import StockService

class SnapshotService:
    @staticmethod
    def create_snapshot_for_portfolio(db, portfolio_id, snapshot_date=None):
        portfolio = Portfolio.get_by_id(db, portfolio_id)
        if not portfolio:
            return None

        if snapshot_date is None:
            snapshot_date = date.today()

        holdings = PortfolioStock.get_by_portfolio(db, portfolio_id)

        symbols = [h.stock_symbol for h in holdings if h.quantity > 0]

        # If snapshot date is today, get current prices
        # Otherwise, get historical prices for that date
        if snapshot_date == date.today():
            current_prices = StockService.get_multiple_prices(symbols)
        else:
            # Get historical prices for each symbol
            current_prices = {}
            for symbol in symbols:
                price = StockService.get_historical_price(symbol, snapshot_date)
                if price:
                    current_prices[symbol] = price

        stocks_value = 0
        for holding in holdings:
            if holding.quantity > 0:
                current_price = current_prices.get(holding.stock_symbol, 0)
                stocks_value += holding.quantity * current_price

        total_value = portfolio.current_cash + stocks_value
        total_gain_loss = total_value - portfolio.initial_cash
        total_gain_loss_percent = (total_gain_loss / portfolio.initial_cash * 100) if portfolio.initial_cash > 0 else 0

        DailySnapshot.create(
            db,
            portfolio_id=portfolio_id,
            total_value=total_value,
            cash_balance=portfolio.current_cash,
            stocks_value=stocks_value,
            total_gain_loss=total_gain_loss,
            total_gain_loss_percent=total_gain_loss_percent,
            snapshot_date=snapshot_date
        )

        return {
            'portfolio_id': portfolio_id,
            'total_value': total_value,
            'stocks_value': stocks_value,
            'cash_balance': portfolio.current_cash
        }

    @staticmethod
    def create_snapshots_for_all_portfolios(db):
        cursor = db.cursor()
        cursor.execute('SELECT portfolio_id FROM portfolios')
        portfolio_ids = [row['portfolio_id'] for row in cursor.fetchall()]
        cursor.close()

        results = []
        for portfolio_id in portfolio_ids:
            result = SnapshotService.create_snapshot_for_portfolio(db, portfolio_id)
            if result:
                results.append(result)

        return results
