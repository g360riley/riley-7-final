from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify
from flask_login import login_required, current_user
from app.models import Portfolio, Transaction, PortfolioStock, Stock
from app.stock_service import StockService
from datetime import date, datetime

transactions = Blueprint('transactions', __name__)

@transactions.route('/portfolio/<int:portfolio_id>')
@login_required
def list_transactions(portfolio_id):
    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Portfolio not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    transaction_list = Transaction.get_by_portfolio(g.db, portfolio_id, limit=50)
    stocks = Stock.get_all(g.db)
    today = date.today().isoformat()

    return render_template('transactions/list.html',
                           portfolio=portfolio_obj,
                           transactions=transaction_list,
                           stocks=stocks,
                           today=today)

@transactions.route('/create', methods=['POST'])
@login_required
def create():
    portfolio_id = request.form.get('portfolio_id')
    stock_symbol = request.form.get('stock_symbol', '').upper()
    trade_type = request.form.get('trade_type')
    quantity = request.form.get('quantity')
    price = request.form.get('price')
    notes = request.form.get('notes', '')
    trade_date_str = request.form.get('trade_date')

    portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Portfolio not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    if not all([stock_symbol, trade_type, quantity, price, trade_date_str]):
        flash('All fields are required.', 'error')
        return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

    try:
        quantity = int(quantity)
        price = float(price)
        trade_date = datetime.strptime(trade_date_str, '%Y-%m-%d')

        if quantity <= 0 or price <= 0:
            flash('Quantity and price must be positive.', 'error')
            return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

        # Check if trade date is in the future
        if trade_date.date() > date.today():
            flash('Trade date cannot be in the future.', 'error')
            return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

        total_amount = quantity * price

        if trade_type == 'BUY':
            if total_amount > portfolio_obj.current_cash:
                flash('Insufficient cash for this purchase.', 'error')
                return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

            stock_info = StockService.get_stock_info(stock_symbol)
            if stock_info:
                Stock.create_or_update(g.db, stock_symbol, stock_info['name'], stock_info['sector'])
            else:
                Stock.create_or_update(g.db, stock_symbol, stock_symbol, 'Unknown')

            Transaction.create(g.db, portfolio_id, stock_symbol, 'BUY', quantity, price, notes, trade_date)

            portfolio_stock = PortfolioStock.get_or_create(g.db, portfolio_id, stock_symbol)
            new_quantity = portfolio_stock.quantity + quantity
            new_avg_price = ((portfolio_stock.quantity * portfolio_stock.avg_purchase_price) + total_amount) / new_quantity

            PortfolioStock.update(g.db, portfolio_id, stock_symbol, new_quantity, new_avg_price)

            new_cash = portfolio_obj.current_cash - total_amount
            portfolio_obj.update_cash(g.db, new_cash)

            # Create a snapshot for this date
            from app.snapshot_service import SnapshotService
            try:
                SnapshotService.create_snapshot_for_portfolio(g.db, portfolio_id, snapshot_date=trade_date.date())
            except:
                pass  # Don't fail if snapshot creation fails

            flash(f'Successfully bought {quantity} shares of {stock_symbol}.', 'success')

        elif trade_type == 'SELL':
            portfolio_stock = PortfolioStock.get_or_create(g.db, portfolio_id, stock_symbol)

            if portfolio_stock.quantity < quantity:
                flash(f'Insufficient shares. You only have {portfolio_stock.quantity} shares.', 'error')
                return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

            Transaction.create(g.db, portfolio_id, stock_symbol, 'SELL', quantity, price, notes, trade_date)

            new_quantity = portfolio_stock.quantity - quantity
            PortfolioStock.update(g.db, portfolio_id, stock_symbol, new_quantity, portfolio_stock.avg_purchase_price)

            new_cash = portfolio_obj.current_cash + total_amount
            portfolio_obj.update_cash(g.db, new_cash)

            # Create a snapshot for this date
            from app.snapshot_service import SnapshotService
            try:
                SnapshotService.create_snapshot_for_portfolio(g.db, portfolio_id, snapshot_date=trade_date.date())
            except:
                pass  # Don't fail if snapshot creation fails

            flash(f'Successfully sold {quantity} shares of {stock_symbol}.', 'success')

        else:
            flash('Invalid trade type.', 'error')

    except ValueError:
        flash('Invalid quantity or price value.', 'error')
    except Exception as e:
        flash('An error occurred processing the transaction.', 'error')
        print(f"Transaction error: {e}")

    return redirect(url_for('transactions.list_transactions', portfolio_id=portfolio_id))

@transactions.route('/<int:transaction_id>/delete', methods=['POST'])
@login_required
def delete(transaction_id):
    transaction = Transaction.get_by_id(g.db, transaction_id)

    if not transaction:
        flash('Transaction not found.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    portfolio_obj = Portfolio.get_by_id(g.db, transaction.portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('portfolio.list_portfolios'))

    try:
        # Reverse the transaction effects on the portfolio
        if transaction.trade_type == 'BUY':
            # Refund the cash
            new_cash = portfolio_obj.current_cash + transaction.total_amount
            portfolio_obj.update_cash(g.db, new_cash)

            # Reduce the stock quantity
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            new_quantity = portfolio_stock.quantity - transaction.quantity
            if new_quantity > 0:
                # Recalculate average price
                total_cost = portfolio_stock.quantity * portfolio_stock.avg_purchase_price
                new_cost = total_cost - transaction.total_amount
                new_avg_price = new_cost / new_quantity if new_quantity > 0 else 0
                PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, new_quantity, new_avg_price)
            else:
                # Remove the stock entirely if quantity is 0 or negative
                PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, 0, 0)

        elif transaction.trade_type == 'SELL':
            # Remove the cash
            new_cash = portfolio_obj.current_cash - transaction.total_amount
            portfolio_obj.update_cash(g.db, new_cash)

            # Add back the stock quantity
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            # For sells, we can't easily recalculate the avg price, so keep it the same
            new_quantity = portfolio_stock.quantity + transaction.quantity
            PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, new_quantity, portfolio_stock.avg_purchase_price)

        # Delete the transaction
        Transaction.delete(g.db, transaction_id)
        flash(f'Transaction deleted successfully. Portfolio has been adjusted.', 'success')

    except Exception as e:
        flash(f'Error deleting transaction: {str(e)}', 'error')
        print(f"Transaction deletion error: {e}")

    return redirect(url_for('transactions.list_transactions', portfolio_id=transaction.portfolio_id))

@transactions.route('/<int:transaction_id>/get')
@login_required
def get_transaction(transaction_id):
    """Get transaction data for editing"""
    transaction = Transaction.get_by_id(g.db, transaction_id)

    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404

    portfolio_obj = Portfolio.get_by_id(g.db, transaction.portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    return jsonify({
        'success': True,
        'transaction': {
            'transaction_id': transaction.transaction_id,
            'portfolio_id': transaction.portfolio_id,
            'stock_symbol': transaction.stock_symbol,
            'trade_type': transaction.trade_type,
            'quantity': transaction.quantity,
            'price': transaction.price,
            'total_amount': transaction.total_amount,
            'trade_date': transaction.trade_date.isoformat() if transaction.trade_date else None,
            'notes': transaction.notes
        }
    })

@transactions.route('/<int:transaction_id>/update', methods=['POST'])
@login_required
def update(transaction_id):
    """Update an existing transaction"""
    transaction = Transaction.get_by_id(g.db, transaction_id)

    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404

    portfolio_obj = Portfolio.get_by_id(g.db, transaction.portfolio_id)

    if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    try:
        # Get new values from form
        new_trade_type = request.form.get('trade_type')
        new_quantity = int(request.form.get('quantity'))
        new_price = float(request.form.get('price'))
        new_notes = request.form.get('notes', '')
        new_trade_date_str = request.form.get('trade_date')
        new_trade_date = datetime.strptime(new_trade_date_str, '%Y-%m-%d')

        # First, reverse the old transaction
        old_trade_type = transaction.trade_type
        old_quantity = transaction.quantity
        old_total = transaction.total_amount

        if old_trade_type == 'BUY':
            # Refund cash and remove stocks
            portfolio_obj.update_cash(g.db, portfolio_obj.current_cash + old_total)
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            new_qty = portfolio_stock.quantity - old_quantity
            if new_qty > 0:
                total_cost = portfolio_stock.quantity * portfolio_stock.avg_purchase_price
                new_cost = total_cost - old_total
                new_avg = new_cost / new_qty if new_qty > 0 else 0
                PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, new_qty, new_avg)
            else:
                PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, 0, 0)
        else:  # SELL
            # Remove cash and add stocks back
            portfolio_obj.update_cash(g.db, portfolio_obj.current_cash - old_total)
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            new_qty = portfolio_stock.quantity + old_quantity
            PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, new_qty, portfolio_stock.avg_purchase_price)

        # Reload portfolio to get updated cash
        portfolio_obj = Portfolio.get_by_id(g.db, transaction.portfolio_id)

        # Now apply the new transaction
        new_total = new_quantity * new_price

        if new_trade_type == 'BUY':
            if new_total > portfolio_obj.current_cash:
                return jsonify({'success': False, 'error': 'Insufficient cash for this purchase'}), 400

            portfolio_obj.update_cash(g.db, portfolio_obj.current_cash - new_total)
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            final_qty = portfolio_stock.quantity + new_quantity
            final_avg = ((portfolio_stock.quantity * portfolio_stock.avg_purchase_price) + new_total) / final_qty if final_qty > 0 else 0
            PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, final_qty, final_avg)
        else:  # SELL
            portfolio_stock = PortfolioStock.get_or_create(g.db, transaction.portfolio_id, transaction.stock_symbol)
            if portfolio_stock.quantity < new_quantity:
                return jsonify({'success': False, 'error': f'Insufficient shares. You only have {portfolio_stock.quantity} shares'}), 400

            portfolio_obj.update_cash(g.db, portfolio_obj.current_cash + new_total)
            final_qty = portfolio_stock.quantity - new_quantity
            PortfolioStock.update(g.db, transaction.portfolio_id, transaction.stock_symbol, final_qty, portfolio_stock.avg_purchase_price)

        # Update the transaction record
        cursor = g.db.cursor()
        cursor.execute(
            '''UPDATE transactions
               SET trade_type = %s, quantity = %s, price = %s, total_amount = %s,
                   trade_date = %s, notes = %s
               WHERE transaction_id = %s''',
            (new_trade_type, new_quantity, new_price, new_total, new_trade_date, new_notes, transaction_id)
        )
        g.db.commit()
        cursor.close()

        return jsonify({'success': True, 'message': 'Transaction updated successfully'})

    except ValueError as e:
        return jsonify({'success': False, 'error': 'Invalid quantity or price value'}), 400
    except Exception as e:
        print(f"Transaction update error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@transactions.route('/get_stock_price/<symbol>')
@login_required
def get_stock_price(symbol):
    trade_date_str = request.args.get('date')
    symbol = symbol.upper()

    # If a date is provided, fetch historical price
    if trade_date_str:
        try:
            trade_date = datetime.strptime(trade_date_str, '%Y-%m-%d').date()
            today = date.today()

            # If the date is today, get current price
            if trade_date == today:
                price = StockService.get_stock_price(symbol)
                if price:
                    return jsonify({'success': True, 'price': price, 'is_historical': False})
            else:
                # Get historical price
                price = StockService.get_historical_price(symbol, trade_date)
                if price:
                    return jsonify({'success': True, 'price': price, 'is_historical': True})
                else:
                    return jsonify({'success': False, 'error': f'No historical data available for {symbol} on {trade_date_str}'}), 404
        except ValueError:
            return jsonify({'success': False, 'error': 'Invalid date format'}), 400
    else:
        # No date provided, get current price
        price = StockService.get_stock_price(symbol)
        if price:
            return jsonify({'success': True, 'price': price, 'is_historical': False})

    return jsonify({'success': False, 'error': 'Unable to fetch stock price'}), 404

@transactions.route('/portfolio/<int:portfolio_id>/recommendations')
@login_required
def get_recommendations(portfolio_id):
    """Get AI-powered stock recommendations based on available cash"""
    try:
        from app.ai_analyzer import PortfolioAnalyzer

        portfolio_obj = Portfolio.get_by_id(g.db, portfolio_id)

        if not portfolio_obj or portfolio_obj.user_id != current_user.user_id:
            return jsonify({'success': False, 'error': 'Portfolio not found'}), 404

        # Get current holdings
        holdings_data = []
        try:
            cursor = g.db.cursor(dictionary=True)
            cursor.execute('''
                SELECT ps.stock_symbol as symbol, ps.quantity, s.company_name,
                       ps.avg_purchase_price as avg_price
                FROM portfolio_stocks ps
                JOIN stocks s ON ps.stock_symbol = s.stock_symbol
                WHERE ps.portfolio_id = %s AND ps.quantity > 0
            ''', (portfolio_id,))
            holdings = cursor.fetchall()

            # Get current prices for holdings
            for holding in holdings:
                try:
                    current_price = StockService.get_stock_price(holding['symbol'])
                    if current_price:
                        market_value = holding['quantity'] * current_price
                        holdings_data.append({
                            'symbol': holding['symbol'],
                            'quantity': holding['quantity'],
                            'market_value': market_value
                        })
                except Exception as e:
                    print(f"Error fetching price for {holding['symbol']}: {e}")
                    # Continue with other holdings even if one fails

            cursor.close()
        except Exception as e:
            print(f"Error fetching holdings: {e}")
            # Continue with empty holdings

        # Get AI recommendations
        result = PortfolioAnalyzer.get_stock_recommendations(
            portfolio_obj.current_cash,
            holdings_data
        )

        return jsonify(result)

    except Exception as e:
        print(f"Error in get_recommendations: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500
