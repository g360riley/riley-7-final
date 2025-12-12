from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify
from flask_login import login_required, current_user
from app.models import Portfolio, PortfolioStock, Stock, DailySnapshot
from app.stock_service import StockService
from app.snapshot_service import SnapshotService
from app.ai_analyzer import PortfolioAnalyzer
from datetime import date

portfolio = Blueprint('portfolio', __name__)

@portfolio.route('/')
@login_required
def list_portfolios():
    portfolios = Portfolio.get_by_user(g.db, current_user.user_id)
    return render_template('portfolio/list.html', portfolios=portfolios)

@portfolio.route('/create', methods=['POST'])
@login_required
def create():
    portfolio_name = request.form.get('portfolio_name')
    initial_cash = request.form.get('initial_cash', 10000.00)

    if not portfolio_name:
        flash('Portfolio name is required.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    try:
        initial_cash = float(initial_cash)
        if initial_cash < 0:
            flash('Initial cash must be positive.', 'error')
            return redirect(url_for('portfolio.list_portfolios'))

        Portfolio.create(g.db, current_user.user_id, portfolio_name, initial_cash)
        flash(f'Portfolio "{portfolio_name}" created successfully!', 'success')
    except ValueError:
        flash('Invalid initial cash amount.', 'error')
    except Exception as e:
        flash('An error occurred creating the portfolio.', 'error')
        print(f"Portfolio creation error: {e}")

    return redirect(url_for('portfolio.list_portfolios'))

@portfolio.route('/<int:portfolio_id>')
@login_required
def view(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Portfolio not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    holdings = PortfolioStock.get_by_portfolio(g.db, portfolio_id)

    holdings_data = []
    total_stocks_value = 0

    symbols = [h.stock_symbol for h in holdings if h.quantity > 0]
    current_prices = StockService.get_multiple_prices(symbols)

    for holding in holdings:
        if holding.quantity > 0:
            current_price = current_prices.get(holding.stock_symbol, 0)
            market_value = holding.quantity * current_price
            total_cost = holding.quantity * holding.avg_purchase_price
            gain_loss = market_value - total_cost
            gain_loss_percent = (gain_loss / total_cost * 100) if total_cost > 0 else 0

            stock = Stock.get_by_symbol(g.db, holding.stock_symbol)

            holdings_data.append({
                'symbol': holding.stock_symbol,
                'company_name': stock.company_name if stock else holding.stock_symbol,
                'quantity': holding.quantity,
                'avg_price': holding.avg_purchase_price,
                'current_price': current_price,
                'market_value': market_value,
                'gain_loss': gain_loss,
                'gain_loss_percent': gain_loss_percent
            })
            total_stocks_value += market_value

    total_value = portfolio_obj.current_cash + total_stocks_value
    total_gain_loss = total_value - portfolio_obj.initial_cash
    total_gain_loss_percent = (total_gain_loss / portfolio_obj.initial_cash * 100) if portfolio_obj.initial_cash > 0 else 0

    return render_template('portfolio/view.html',
                           portfolio=portfolio_obj,
                           holdings=holdings_data,
                           total_stocks_value=total_stocks_value,
                           total_value=total_value,
                           total_gain_loss=total_gain_loss,
                           total_gain_loss_percent=total_gain_loss_percent)

@portfolio.route('/<int:portfolio_id>/delete', methods=['POST'])
@login_required
def delete(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Portfolio not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    try:
        Portfolio.delete(g.db, portfolio_id)
        flash(f'Portfolio "{portfolio_obj.portfolio_name}" deleted successfully.', 'success')
    except Exception as e:
        flash('An error occurred deleting the portfolio.', 'error')
        print(f"Portfolio deletion error: {e}")

    return redirect(url_for('portfolio.list_portfolios'))

@portfolio.route('/<int:portfolio_id>/add_cash', methods=['POST'])
@login_required
def add_cash(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Portfolio not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    try:
        amount = float(request.form.get('amount', 0))

        if amount <= 0:
            flash('Amount must be positive.', 'error')
            return redirect(url_for('portfolio.view', portfolio_id=portfolio_id))

        new_cash = portfolio_obj.current_cash + amount
        portfolio_obj.update_cash(g.db, new_cash)

        flash(f'Successfully added ${amount:,.2f} to your portfolio!', 'success')
    except ValueError:
        flash('Invalid amount entered.', 'error')
    except Exception as e:
        flash('An error occurred adding cash.', 'error')
        print(f"Add cash error: {e}")

    return redirect(url_for('portfolio.view', portfolio_id=portfolio_id))

@portfolio.route('/<int:portfolio_id>/performance')
@login_required
def performance(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'error': 'Portfolio not found'}), 404

    # Get time period and chart type from query parameters
    period = request.args.get('period', '30')
    chart_type = request.args.get('type', 'total')

    # Determine the limit based on the period
    if period == 'all':
        snapshots = DailySnapshot.get_by_portfolio(g.db, portfolio_id)
    elif period == 'hour':
        # For last hour, get snapshots from today with hourly granularity if available
        snapshots = DailySnapshot.get_by_portfolio_with_time(g.db, portfolio_id, hours=1)
    elif period == '1':
        # Last 24 hours - could be hourly snapshots if available
        snapshots = DailySnapshot.get_by_portfolio_with_time(g.db, portfolio_id, hours=24)
    else:
        # Days: 7, 30, 60
        try:
            limit = int(period)
            snapshots = DailySnapshot.get_by_portfolio(g.db, portfolio_id, limit=limit)
        except ValueError:
            snapshots = DailySnapshot.get_by_portfolio(g.db, portfolio_id, limit=30)

    # If no snapshots exist, create one now
    if not snapshots:
        try:
            SnapshotService.create_snapshot_for_portfolio(g.db, portfolio_id)
            snapshots = DailySnapshot.get_by_portfolio(g.db, portfolio_id, limit=1)
        except Exception as e:
            print(f"Error creating snapshot: {e}")

    # If still no snapshots, return empty data
    if not snapshots:
        return jsonify({
            'dates': [],
            'values': []
        })

    snapshots.reverse()

    # Format dates based on period
    if period == 'hour' or period == '1':
        # For hourly/24h views, show time if available
        dates = []
        for s in snapshots:
            if hasattr(s, 'created_at') and s.created_at:
                dates.append(s.created_at.strftime('%m/%d %H:%M'))
            else:
                dates.append(s.snapshot_date.strftime('%m/%d'))
    else:
        # For daily views, just show date
        dates = [s.snapshot_date.strftime('%Y-%m-%d') for s in snapshots]

    # Determine which values to return based on chart type
    values = []
    if chart_type == 'total':
        values = [s.total_value for s in snapshots]
    elif chart_type == 'gains':
        values = [s.total_gain_loss if s.total_gain_loss is not None else 0 for s in snapshots]
    elif chart_type == 'gains_percent':
        values = [s.total_gain_loss_percent if s.total_gain_loss_percent is not None else 0 for s in snapshots]
    elif chart_type == 'stocks':
        values = [s.stocks_value for s in snapshots]
    elif chart_type == 'cash':
        values = [s.cash_balance for s in snapshots]
    else:
        values = [s.total_value for s in snapshots]

    data = {
        'dates': dates,
        'values': values
    }

    return jsonify(data)

@portfolio.route('/<int:portfolio_id>/create_snapshot', methods=['POST'])
@login_required
def create_snapshot(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'success': False, 'error': 'Portfolio not found'}), 404

    try:
        result = SnapshotService.create_snapshot_for_portfolio(g.db, portfolio_id)
        if result:
            return jsonify({'success': True, 'data': result})
        else:
            return jsonify({'success': False, 'error': 'Failed to create snapshot'}), 500
    except Exception as e:
        print(f"Error creating snapshot: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@portfolio.route('/<int:portfolio_id>/backfill_snapshots', methods=['POST'])
@login_required
def backfill_snapshots(portfolio_id):
    """Generate snapshots for all transaction dates to build historical data"""
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'success': False, 'error': 'Portfolio not found'}), 404

    try:
        from datetime import datetime, timedelta
        from app.models import Transaction

        # Get all transactions for this portfolio
        transactions = Transaction.get_by_portfolio(g.db, portfolio_id, limit=None)

        if not transactions:
            return jsonify({'success': False, 'error': 'No transactions found'}), 404

        # Get unique dates from transactions
        unique_dates = set()
        for t in transactions:
            if hasattr(t.trade_date, 'date'):
                unique_dates.add(t.trade_date.date())
            else:
                unique_dates.add(t.trade_date)

        # Sort dates
        sorted_dates = sorted(list(unique_dates))

        # Also create snapshots for dates between first and last transaction (weekly)
        if len(sorted_dates) > 0:
            first_date = sorted_dates[0]
            last_date = sorted_dates[-1]
            current_date = first_date

            while current_date <= last_date:
                unique_dates.add(current_date)
                current_date += timedelta(days=7)  # Add weekly snapshots

        # Create snapshot for today as well
        unique_dates.add(date.today())

        # Create snapshots for each unique date
        created_count = 0
        for snapshot_date in sorted(unique_dates):
            try:
                SnapshotService.create_snapshot_for_portfolio(g.db, portfolio_id, snapshot_date=snapshot_date)
                created_count += 1
            except Exception as e:
                print(f"Error creating snapshot for {snapshot_date}: {e}")
                continue

        return jsonify({
            'success': True,
            'message': f'Created {created_count} snapshots',
            'count': created_count
        })
    except Exception as e:
        print(f"Error backfilling snapshots: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@portfolio.route('/<int:portfolio_id>/allocation')
@login_required
def allocation(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'error': 'Portfolio not found'}), 404

    holdings = PortfolioStock.get_by_portfolio(g.db, portfolio_id)

    symbols = [h.stock_symbol for h in holdings if h.quantity > 0]
    current_prices = StockService.get_multiple_prices(symbols)

    allocation_data = []
    total_value = portfolio_obj.current_cash

    for holding in holdings:
        if holding.quantity > 0:
            current_price = current_prices.get(holding.stock_symbol, 0)
            market_value = holding.quantity * current_price
            total_value += market_value

            stock = Stock.get_by_symbol(g.db, holding.stock_symbol)
            allocation_data.append({
                'label': stock.company_name if stock else holding.stock_symbol,
                'value': market_value
            })

    if portfolio_obj.current_cash > 0:
        allocation_data.append({
            'label': 'Cash',
            'value': portfolio_obj.current_cash
        })

    return jsonify({
        'labels': [item['label'] for item in allocation_data],
        'values': [item['value'] for item in allocation_data]
    })

@portfolio.route('/<int:portfolio_id>/ai_analysis')
@login_required
def ai_analysis(portfolio_id):
    """Get AI-powered portfolio analysis"""
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'success': False, 'error': 'Portfolio not found'}), 404

    try:
        # Get portfolio holdings
        holdings = PortfolioStock.get_by_portfolio(g.db, portfolio_id)
        symbols = [h.stock_symbol for h in holdings if h.quantity > 0]
        current_prices = StockService.get_multiple_prices(symbols)

        holdings_data = []
        total_stocks_value = 0

        for holding in holdings:
            if holding.quantity > 0:
                current_price = current_prices.get(holding.stock_symbol, 0)
                market_value = holding.quantity * current_price
                total_cost = holding.quantity * holding.avg_purchase_price
                gain_loss = market_value - total_cost
                gain_loss_percent = (gain_loss / total_cost * 100) if total_cost > 0 else 0

                stock = Stock.get_by_symbol(g.db, holding.stock_symbol)

                holdings_data.append({
                    'symbol': holding.stock_symbol,
                    'company_name': stock.company_name if stock else holding.stock_symbol,
                    'quantity': holding.quantity,
                    'avg_price': holding.avg_purchase_price,
                    'current_price': current_price,
                    'market_value': market_value,
                    'gain_loss': gain_loss,
                    'gain_loss_percent': gain_loss_percent
                })
                total_stocks_value += market_value

        total_value = portfolio_obj.current_cash + total_stocks_value
        total_gain_loss = total_value - portfolio_obj.initial_cash
        total_gain_loss_percent = (total_gain_loss / portfolio_obj.initial_cash * 100) if portfolio_obj.initial_cash > 0 else 0

        # Prepare portfolio data for analysis
        portfolio_data = {
            'portfolio_name': portfolio_obj.portfolio_name,
            'total_value': total_value,
            'current_cash': portfolio_obj.current_cash,
            'initial_cash': portfolio_obj.initial_cash,
            'total_gain_loss': total_gain_loss,
            'total_gain_loss_percent': total_gain_loss_percent
        }

        # Get AI analysis
        analysis_result = PortfolioAnalyzer.analyze_portfolio(portfolio_data, holdings_data)

        return jsonify(analysis_result)

    except Exception as e:
        print(f"AI analysis error: {e}")
        return jsonify({
            'success': False,
            'error': f'Analysis failed: {str(e)}'
        }), 500
