from flask import render_template, redirect, url_for, g
from flask_login import login_required, current_user
from . import app
from .models import Portfolio, PortfolioStock, Stock, Transaction
from .stock_service import StockService

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/dashboard')
@login_required
def dashboard():
    portfolios = Portfolio.get_by_user(g.db, current_user.user_id)

    portfolios_data = []
    total_portfolio_value = 0

    for portfolio in portfolios:
        holdings = PortfolioStock.get_by_portfolio(g.db, portfolio.portfolio_id)

        symbols = [h.stock_symbol for h in holdings if h.quantity > 0]
        current_prices = StockService.get_multiple_prices(symbols)

        stocks_value = 0
        for holding in holdings:
            if holding.quantity > 0:
                current_price = current_prices.get(holding.stock_symbol, 0)
                stocks_value += holding.quantity * current_price

        portfolio_value = portfolio.current_cash + stocks_value
        total_portfolio_value += portfolio_value

        gain_loss = portfolio_value - portfolio.initial_cash
        gain_loss_percent = (gain_loss / portfolio.initial_cash * 100) if portfolio.initial_cash > 0 else 0

        portfolios_data.append({
            'id': portfolio.portfolio_id,
            'name': portfolio.portfolio_name,
            'value': portfolio_value,
            'cash': portfolio.current_cash,
            'stocks_value': stocks_value,
            'gain_loss': gain_loss,
            'gain_loss_percent': gain_loss_percent
        })

    recent_transactions = []
    if portfolios:
        for portfolio in portfolios[:3]:
            transactions = Transaction.get_by_portfolio(g.db, portfolio.portfolio_id, limit=5)
            for trans in transactions:
                stock = Stock.get_by_symbol(g.db, trans.stock_symbol)
                recent_transactions.append({
                    'portfolio_name': portfolio.portfolio_name,
                    'stock_symbol': trans.stock_symbol,
                    'company_name': stock.company_name if stock else trans.stock_symbol,
                    'trade_type': trans.trade_type,
                    'quantity': trans.quantity,
                    'price': trans.price,
                    'trade_date': trans.trade_date
                })

    recent_transactions.sort(key=lambda x: x['trade_date'], reverse=True)
    recent_transactions = recent_transactions[:10]

    return render_template('dashboard.html',
                           portfolios=portfolios_data,
                           total_portfolio_value=total_portfolio_value,
                           recent_transactions=recent_transactions)

@app.route('/about')
def about():
    return render_template('about.html')
