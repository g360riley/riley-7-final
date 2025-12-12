# Investment Dashboard - Setup Guide

A personal investment dashboard application for tracking stock portfolios, logging transactions, and monitoring real-time performance metrics.

## Features

- **User Authentication**: Secure login and registration with Flask-Login
- **Multiple Portfolios**: Create and manage multiple investment portfolios
- **Transaction Tracking**: Log buy/sell transactions with automatic balance updates
- **Real-Time Stock Data**: Integration with Yahoo Finance API (yfinance)
- **Interactive Visualizations**: Chart.js graphs for portfolio performance and asset allocation
- **Daily Snapshots**: Track portfolio value over time
- **Gain/Loss Analytics**: Automatic calculation of profits and losses

## Database Schema

The application uses 6 main tables:
1. **users** - User accounts
2. **portfolios** - Investment portfolios
3. **stocks** - Stock reference data
4. **portfolio_stocks** - Current holdings
5. **transactions** - Buy/sell transaction history
6. **daily_snapshots** - Historical portfolio values

## Installation Steps

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Database

The `.env` file has been created with your database credentials. Now create the database schema:

**Option A: Using MySQL Command Line**
```bash
mysql -h qf5dic2wzyjf1x5x.cbetxkdyhwsb.us-east-1.rds.amazonaws.com -u tb5h8xzw2030p6vo -p oiyo6sspryuknist < schema.sql
```

**Option B: Using MySQL Workbench or phpMyAdmin**
1. Connect to your database
2. Open the `schema.sql` file
3. Execute the SQL script

### 3. Run the Application

```bash
python app.py
```

The application will be available at `http://127.0.0.1:5000`

## First Steps

1. **Register an Account**: Go to the homepage and click "Get Started"
2. **Create a Portfolio**: After logging in, create your first portfolio with initial cash
3. **Add Transactions**:
   - Navigate to a portfolio
   - Click "Transactions"
   - Use the "New Transaction" button to buy/sell stocks
   - The system will automatically fetch current stock prices
4. **View Analytics**: Return to the portfolio view to see:
   - Asset allocation pie chart
   - Performance line graph
   - Current holdings with gain/loss

## Usage Examples

### Creating a Portfolio
- Click "New Portfolio" from the dashboard
- Enter a name (e.g., "Tech Stocks", "Retirement Fund")
- Set initial cash amount (default: $10,000)

### Logging a Trade
- Select a portfolio
- Click "Transactions" → "New Transaction"
- Choose Buy or Sell
- Enter stock symbol (e.g., AAPL, MSFT, GOOGL)
- Click the sync button to fetch current price or enter manually
- Enter quantity
- The system shows total cost and remaining cash
- Submit the trade

### Viewing Performance
- Portfolio view shows:
  - Total value, cash balance, stocks value
  - Gain/loss amount and percentage
  - Pie chart of asset allocation
  - Line graph of historical performance (last 30 days)

## Daily Snapshots

To track portfolio performance over time, you can manually create daily snapshots:

```python
from app import app
from app.db_connect import get_db
from app.snapshot_service import SnapshotService

with app.app_context():
    db = get_db()
    SnapshotService.create_snapshots_for_all_portfolios(db)
```

For automatic daily snapshots, consider setting up a scheduled task (cron job on Linux or Task Scheduler on Windows) to run this script daily.

## Tech Stack

- **Backend**: Flask 3.1.0, Flask-Login 0.6.3
- **Database**: MySQL (via PyMySQL)
- **Frontend**: Bootstrap 5, Chart.js 4.4.0
- **APIs**: yfinance 0.2.48 (Yahoo Finance API)
- **Deployment**: Configured for Heroku with Gunicorn

## Project Structure

```
riley-7-final/
├── app/
│   ├── blueprints/
│   │   ├── auth.py           # Authentication routes
│   │   ├── portfolio.py      # Portfolio management
│   │   └── transactions.py   # Transaction handling
│   ├── templates/
│   │   ├── auth/             # Login/register pages
│   │   ├── portfolio/        # Portfolio views
│   │   └── transactions/     # Transaction pages
│   ├── models.py             # Database models
│   ├── routes.py             # Main routes (dashboard)
│   ├── stock_service.py      # Yahoo Finance integration
│   ├── snapshot_service.py   # Daily snapshot logic
│   └── db_connect.py         # Database connection
├── schema.sql                # Database schema
├── requirements.txt          # Python dependencies
├── .env                      # Database credentials (configured)
└── app.py                    # Application entry point
```

## Environment Variables

The `.env` file contains:
- `DB_HOST`: Database hostname
- `DB_USER`: Database username
- `DB_PASSWORD`: Database password
- `DB_NAME`: Database name
- `SECRET_KEY`: Flask secret key (auto-generated if not set)

## Troubleshooting

### Cannot connect to database
- Verify database credentials in `.env`
- Ensure database server is accessible
- Check if `schema.sql` has been executed

### Stock prices not loading
- yfinance requires internet connection
- Some stock symbols may be invalid or delisted
- Rate limiting may occur with many requests

### Charts not displaying
- Ensure Chart.js is loading (check browser console)
- Verify portfolio has transaction history
- Check that snapshots exist for performance chart

## API Integration Details

The application uses the yfinance library to fetch:
- Current stock prices (real-time)
- Stock company names and sectors
- Historical price data

No API key is required for yfinance.

## Security Notes

- Passwords are hashed using Werkzeug's security functions
- Flask-Login handles session management
- Database uses parameterized queries to prevent SQL injection
- SECRET_KEY should be changed in production

## Future Enhancements

Potential features to add:
- Email notifications for significant gains/losses
- Automated daily snapshot scheduling
- Export portfolio data to CSV/PDF
- Stock watchlist functionality
- Dividend tracking
- Multiple currency support
- Mobile-responsive improvements

## Support

For issues or questions about the application:
1. Check the console/terminal for error messages
2. Verify all dependencies are installed
3. Ensure database schema is properly set up
4. Review the Flask debug output for detailed errors
