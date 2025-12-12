-- Investment Dashboard Database Schema

-- Drop tables if they exist (in reverse order of dependencies)
DROP TABLE IF EXISTS daily_snapshots;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS portfolio_stocks;
DROP TABLE IF EXISTS stocks;
DROP TABLE IF EXISTS portfolios;
DROP TABLE IF EXISTS users;

-- Users table
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
);

-- Portfolios table
CREATE TABLE portfolios (
    portfolio_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    portfolio_name VARCHAR(100) NOT NULL,
    initial_cash DECIMAL(15, 2) DEFAULT 10000.00,
    current_cash DECIMAL(15, 2) DEFAULT 10000.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id)
);

-- Stocks table (reference data)
CREATE TABLE stocks (
    stock_symbol VARCHAR(10) PRIMARY KEY,
    company_name VARCHAR(255),
    sector VARCHAR(100),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_sector (sector)
);

-- Portfolio stocks (many-to-many relationship with current holdings)
CREATE TABLE portfolio_stocks (
    portfolio_stock_id INT PRIMARY KEY AUTO_INCREMENT,
    portfolio_id INT NOT NULL,
    stock_symbol VARCHAR(10) NOT NULL,
    quantity INT NOT NULL DEFAULT 0,
    avg_purchase_price DECIMAL(10, 2),
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    FOREIGN KEY (stock_symbol) REFERENCES stocks(stock_symbol) ON DELETE CASCADE,
    UNIQUE KEY unique_portfolio_stock (portfolio_id, stock_symbol),
    INDEX idx_portfolio_id (portfolio_id)
);

-- Transactions table
CREATE TABLE transactions (
    transaction_id INT PRIMARY KEY AUTO_INCREMENT,
    portfolio_id INT NOT NULL,
    stock_symbol VARCHAR(10) NOT NULL,
    trade_type ENUM('BUY', 'SELL') NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(15, 2) NOT NULL,
    trade_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    FOREIGN KEY (stock_symbol) REFERENCES stocks(stock_symbol),
    INDEX idx_portfolio_id (portfolio_id),
    INDEX idx_trade_date (trade_date),
    INDEX idx_stock_symbol (stock_symbol)
);

-- Daily snapshots table (for tracking portfolio value over time)
CREATE TABLE daily_snapshots (
    snapshot_id INT PRIMARY KEY AUTO_INCREMENT,
    portfolio_id INT NOT NULL,
    snapshot_date DATE NOT NULL,
    total_value DECIMAL(15, 2) NOT NULL,
    cash_balance DECIMAL(15, 2) NOT NULL,
    stocks_value DECIMAL(15, 2) NOT NULL,
    total_gain_loss DECIMAL(15, 2),
    total_gain_loss_percent DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    UNIQUE KEY unique_portfolio_date (portfolio_id, snapshot_date),
    INDEX idx_portfolio_date (portfolio_id, snapshot_date)
);

-- Insert some sample stocks for testing
INSERT INTO stocks (stock_symbol, company_name, sector) VALUES
    ('AAPL', 'Apple Inc.', 'Technology'),
    ('MSFT', 'Microsoft Corporation', 'Technology'),
    ('GOOGL', 'Alphabet Inc.', 'Technology'),
    ('AMZN', 'Amazon.com Inc.', 'Consumer Cyclical'),
    ('TSLA', 'Tesla Inc.', 'Automotive'),
    ('NVDA', 'NVIDIA Corporation', 'Technology'),
    ('META', 'Meta Platforms Inc.', 'Technology'),
    ('JPM', 'JPMorgan Chase & Co.', 'Financial Services'),
    ('V', 'Visa Inc.', 'Financial Services'),
    ('WMT', 'Walmart Inc.', 'Consumer Defensive');
