from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date

class User(UserMixin):
    def __init__(self, user_id, username, email, password_hash, created_at=None):
        self.id = user_id
        self.user_id = user_id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at or datetime.now()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def get_by_id(db, user_id):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE user_id = %s', (user_id,))
        user_data = cursor.fetchone()
        cursor.close()
        if user_data:
            return User(**user_data)
        return None

    @staticmethod
    def get_by_username(db, username):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
        user_data = cursor.fetchone()
        cursor.close()
        if user_data:
            return User(**user_data)
        return None

    @staticmethod
    def get_by_email(db, email):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
        user_data = cursor.fetchone()
        cursor.close()
        if user_data:
            return User(**user_data)
        return None

    @staticmethod
    def create(db, username, email, password):
        password_hash = generate_password_hash(password)
        cursor = db.cursor()
        cursor.execute(
            'INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)',
            (username, email, password_hash)
        )
        db.commit()
        user_id = cursor.lastrowid
        cursor.close()
        return User.get_by_id(db, user_id)

class Portfolio:
    def __init__(self, portfolio_id, user_id, portfolio_name, initial_cash, current_cash, created_at=None):
        self.portfolio_id = portfolio_id
        self.user_id = user_id
        self.portfolio_name = portfolio_name
        self.initial_cash = float(initial_cash)
        self.current_cash = float(current_cash)
        self.created_at = created_at or datetime.now()

    @staticmethod
    def get_by_id(db, portfolio_id):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM portfolios WHERE portfolio_id = %s', (portfolio_id,))
        portfolio_data = cursor.fetchone()
        cursor.close()
        if portfolio_data:
            return Portfolio(**portfolio_data)
        return None

    @staticmethod
    def get_by_user(db, user_id):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM portfolios WHERE user_id = %s ORDER BY created_at DESC', (user_id,))
        portfolios_data = cursor.fetchall()
        cursor.close()
        return [Portfolio(**p) for p in portfolios_data]

    @staticmethod
    def create(db, user_id, portfolio_name, initial_cash=10000.00):
        cursor = db.cursor()
        cursor.execute(
            'INSERT INTO portfolios (user_id, portfolio_name, initial_cash, current_cash) VALUES (%s, %s, %s, %s)',
            (user_id, portfolio_name, initial_cash, initial_cash)
        )
        db.commit()
        portfolio_id = cursor.lastrowid
        cursor.close()
        return Portfolio.get_by_id(db, portfolio_id)

    @staticmethod
    def delete(db, portfolio_id):
        cursor = db.cursor()
        cursor.execute('DELETE FROM portfolios WHERE portfolio_id = %s', (portfolio_id,))
        db.commit()
        cursor.close()

    def update_cash(self, db, new_cash):
        cursor = db.cursor()
        cursor.execute(
            'UPDATE portfolios SET current_cash = %s WHERE portfolio_id = %s',
            (new_cash, self.portfolio_id)
        )
        db.commit()
        cursor.close()
        self.current_cash = float(new_cash)

class Stock:
    def __init__(self, stock_symbol, company_name, sector, last_updated=None):
        self.stock_symbol = stock_symbol
        self.company_name = company_name
        self.sector = sector
        self.last_updated = last_updated or datetime.now()

    @staticmethod
    def get_by_symbol(db, stock_symbol):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM stocks WHERE stock_symbol = %s', (stock_symbol,))
        stock_data = cursor.fetchone()
        cursor.close()
        if stock_data:
            return Stock(**stock_data)
        return None

    @staticmethod
    def get_all(db):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM stocks ORDER BY stock_symbol')
        stocks_data = cursor.fetchall()
        cursor.close()
        return [Stock(**s) for s in stocks_data]

    @staticmethod
    def create_or_update(db, stock_symbol, company_name, sector):
        cursor = db.cursor()
        cursor.execute(
            '''INSERT INTO stocks (stock_symbol, company_name, sector)
               VALUES (%s, %s, %s)
               ON DUPLICATE KEY UPDATE company_name = %s, sector = %s''',
            (stock_symbol, company_name, sector, company_name, sector)
        )
        db.commit()
        cursor.close()
        return Stock.get_by_symbol(db, stock_symbol)

class Transaction:
    def __init__(self, transaction_id, portfolio_id, stock_symbol, trade_type,
                 quantity, price, total_amount, trade_date=None, notes=None):
        self.transaction_id = transaction_id
        self.portfolio_id = portfolio_id
        self.stock_symbol = stock_symbol
        self.trade_type = trade_type
        self.quantity = quantity
        self.price = float(price)
        self.total_amount = float(total_amount)
        self.trade_date = trade_date or datetime.now()
        self.notes = notes

    @staticmethod
    def get_by_id(db, transaction_id):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM transactions WHERE transaction_id = %s', (transaction_id,))
        transaction_data = cursor.fetchone()
        cursor.close()
        if transaction_data:
            return Transaction(**transaction_data)
        return None

    @staticmethod
    def get_by_portfolio(db, portfolio_id, limit=None):
        cursor = db.cursor()
        query = 'SELECT * FROM transactions WHERE portfolio_id = %s ORDER BY trade_date DESC'
        if limit:
            query += f' LIMIT {limit}'
        cursor.execute(query, (portfolio_id,))
        transactions_data = cursor.fetchall()
        cursor.close()
        return [Transaction(**t) for t in transactions_data]

    @staticmethod
    def create(db, portfolio_id, stock_symbol, trade_type, quantity, price, notes=None, trade_date=None):
        total_amount = quantity * float(price)
        cursor = db.cursor()
        if trade_date:
            cursor.execute(
                '''INSERT INTO transactions (portfolio_id, stock_symbol, trade_type, quantity, price, total_amount, notes, trade_date)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)''',
                (portfolio_id, stock_symbol, trade_type, quantity, price, total_amount, notes, trade_date)
            )
        else:
            cursor.execute(
                '''INSERT INTO transactions (portfolio_id, stock_symbol, trade_type, quantity, price, total_amount, notes)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)''',
                (portfolio_id, stock_symbol, trade_type, quantity, price, total_amount, notes)
            )
        db.commit()
        transaction_id = cursor.lastrowid
        cursor.close()
        return Transaction.get_by_id(db, transaction_id)

    @staticmethod
    def delete(db, transaction_id):
        cursor = db.cursor()
        cursor.execute('DELETE FROM transactions WHERE transaction_id = %s', (transaction_id,))
        db.commit()
        cursor.close()

class PortfolioStock:
    def __init__(self, portfolio_stock_id, portfolio_id, stock_symbol, quantity, avg_purchase_price):
        self.portfolio_stock_id = portfolio_stock_id
        self.portfolio_id = portfolio_id
        self.stock_symbol = stock_symbol
        self.quantity = quantity
        self.avg_purchase_price = float(avg_purchase_price) if avg_purchase_price else 0.0

    @staticmethod
    def get_by_portfolio(db, portfolio_id):
        cursor = db.cursor()
        cursor.execute('SELECT * FROM portfolio_stocks WHERE portfolio_id = %s', (portfolio_id,))
        stocks_data = cursor.fetchall()
        cursor.close()
        return [PortfolioStock(**s) for s in stocks_data]

    @staticmethod
    def get_or_create(db, portfolio_id, stock_symbol):
        cursor = db.cursor()
        cursor.execute(
            'SELECT * FROM portfolio_stocks WHERE portfolio_id = %s AND stock_symbol = %s',
            (portfolio_id, stock_symbol)
        )
        stock_data = cursor.fetchone()

        if stock_data:
            cursor.close()
            return PortfolioStock(**stock_data)
        else:
            cursor.execute(
                'INSERT INTO portfolio_stocks (portfolio_id, stock_symbol, quantity, avg_purchase_price) VALUES (%s, %s, 0, 0)',
                (portfolio_id, stock_symbol)
            )
            db.commit()
            portfolio_stock_id = cursor.lastrowid
            cursor.close()
            return PortfolioStock(portfolio_stock_id, portfolio_id, stock_symbol, 0, 0.0)

    @staticmethod
    def update(db, portfolio_id, stock_symbol, quantity, avg_purchase_price):
        cursor = db.cursor()
        if quantity > 0:
            cursor.execute(
                '''INSERT INTO portfolio_stocks (portfolio_id, stock_symbol, quantity, avg_purchase_price)
                   VALUES (%s, %s, %s, %s)
                   ON DUPLICATE KEY UPDATE quantity = %s, avg_purchase_price = %s''',
                (portfolio_id, stock_symbol, quantity, avg_purchase_price, quantity, avg_purchase_price)
            )
        else:
            cursor.execute(
                'DELETE FROM portfolio_stocks WHERE portfolio_id = %s AND stock_symbol = %s',
                (portfolio_id, stock_symbol)
            )
        db.commit()
        cursor.close()

class DailySnapshot:
    def __init__(self, snapshot_id, portfolio_id, snapshot_date, total_value,
                 cash_balance, stocks_value, total_gain_loss=None, total_gain_loss_percent=None, created_at=None):
        self.snapshot_id = snapshot_id
        self.portfolio_id = portfolio_id
        self.snapshot_date = snapshot_date
        self.total_value = float(total_value)
        self.cash_balance = float(cash_balance)
        self.stocks_value = float(stocks_value)
        self.total_gain_loss = float(total_gain_loss) if total_gain_loss else None
        self.total_gain_loss_percent = float(total_gain_loss_percent) if total_gain_loss_percent else None
        self.created_at = created_at or datetime.now()

    @staticmethod
    def get_by_portfolio(db, portfolio_id, limit=None):
        cursor = db.cursor()
        query = 'SELECT * FROM daily_snapshots WHERE portfolio_id = %s ORDER BY snapshot_date DESC'
        if limit:
            query += f' LIMIT {limit}'
        cursor.execute(query, (portfolio_id,))
        snapshots_data = cursor.fetchall()
        cursor.close()
        return [DailySnapshot(**s) for s in snapshots_data]

    @staticmethod
    def get_by_portfolio_with_time(db, portfolio_id, hours=24):
        """Get snapshots within the last N hours including timestamp"""
        cursor = db.cursor()
        query = '''SELECT * FROM daily_snapshots
                   WHERE portfolio_id = %s
                   AND created_at >= DATE_SUB(NOW(), INTERVAL %s HOUR)
                   ORDER BY created_at DESC'''
        cursor.execute(query, (portfolio_id, hours))
        snapshots_data = cursor.fetchall()
        cursor.close()

        # If no recent snapshots, fall back to daily snapshots
        if not snapshots_data:
            return DailySnapshot.get_by_portfolio(db, portfolio_id, limit=1)

        return [DailySnapshot(**s) for s in snapshots_data]

    @staticmethod
    def create(db, portfolio_id, total_value, cash_balance, stocks_value,
               total_gain_loss=None, total_gain_loss_percent=None, snapshot_date=None):
        if not snapshot_date:
            snapshot_date = date.today()

        cursor = db.cursor()
        cursor.execute(
            '''INSERT INTO daily_snapshots
               (portfolio_id, snapshot_date, total_value, cash_balance, stocks_value,
                total_gain_loss, total_gain_loss_percent)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                   total_value = %s, cash_balance = %s, stocks_value = %s,
                   total_gain_loss = %s, total_gain_loss_percent = %s''',
            (portfolio_id, snapshot_date, total_value, cash_balance, stocks_value,
             total_gain_loss, total_gain_loss_percent,
             total_value, cash_balance, stocks_value, total_gain_loss, total_gain_loss_percent)
        )
        db.commit()
        cursor.close()
