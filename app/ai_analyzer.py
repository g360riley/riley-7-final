"""
AI-Powered Portfolio Analyzer
This service provides intelligent portfolio analysis using AI to generate insights,
recommendations, and risk assessments.
Uses Groq (FREE!) for fast AI analysis.
"""
import os
from groq import Groq

class PortfolioAnalyzer:
    """Analyzes portfolios using AI to provide insights and recommendations"""

    @staticmethod
    def analyze_portfolio(portfolio_data, holdings_data, performance_data=None):
        """
        Analyze a portfolio and provide AI-powered insights

        Args:
            portfolio_data: Dict containing portfolio information
            holdings_data: List of holdings with their details
            performance_data: Optional historical performance data

        Returns:
            Dict containing analysis results
        """
        api_key = os.getenv('GROQ_API_KEY')

        if not api_key:
            return {
                'success': False,
                'error': 'API key not configured. Please set GROQ_API_KEY environment variable. Get a free key at https://console.groq.com'
            }

        try:
            client = Groq(api_key=api_key)

            # Prepare portfolio summary for analysis
            portfolio_summary = PortfolioAnalyzer._prepare_portfolio_summary(
                portfolio_data, holdings_data, performance_data
            )

            # Create the analysis prompt
            prompt = f"""You are an expert financial analyst. Analyze the following investment portfolio and provide detailed insights.

Portfolio Summary:
{portfolio_summary}

Please provide a comprehensive analysis in the following structure (use markdown formatting):

## Portfolio Health Score
Rate the portfolio from 1-100 and explain why.

## Key Strengths
List 3-4 main strengths of this portfolio.

## Areas for Improvement
List 3-4 specific areas that need attention.

## Diversification Analysis
Analyze how well-diversified this portfolio is across different stocks. Comment on concentration risk.

## Risk Assessment
Assess the overall risk level (Conservative/Moderate/Aggressive) and explain.

## Actionable Recommendations
Provide 3-5 specific, actionable recommendations to improve this portfolio.

## Market Outlook Considerations
Brief thoughts on how current market conditions might affect this portfolio.

Keep the analysis professional, specific, and actionable. Use the actual data provided."""

            # Call Groq API (FREE and FAST!)
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",  # Free, fast, and powerful!
                messages=[
                    {"role": "system", "content": "You are an expert financial analyst providing detailed portfolio analysis."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.7
            )

            analysis_text = response.choices[0].message.content

            # Calculate some basic metrics
            metrics = PortfolioAnalyzer._calculate_metrics(portfolio_data, holdings_data)

            return {
                'success': True,
                'analysis': analysis_text,
                'metrics': metrics,
                'model': 'Llama 3.3 70B (via Groq - FREE!)'
            }

        except Exception as e:
            print(f"Portfolio analysis error: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    @staticmethod
    def _prepare_portfolio_summary(portfolio_data, holdings_data, performance_data):
        """Prepare a text summary of the portfolio for AI analysis"""

        total_value = portfolio_data.get('total_value', 0)
        cash = portfolio_data.get('current_cash', 0)
        initial_cash = portfolio_data.get('initial_cash', 0)
        total_gain_loss = portfolio_data.get('total_gain_loss', 0)
        total_gain_loss_percent = portfolio_data.get('total_gain_loss_percent', 0)

        summary = f"""
Portfolio: {portfolio_data.get('portfolio_name', 'Unknown')}
Total Value: ${total_value:,.2f}
Cash Balance: ${cash:,.2f}
Initial Investment: ${initial_cash:,.2f}
Total Gain/Loss: ${total_gain_loss:,.2f} ({total_gain_loss_percent:.2f}%)

Holdings ({len(holdings_data)} positions):
"""

        if holdings_data:
            for holding in holdings_data:
                symbol = holding.get('symbol', 'N/A')
                company = holding.get('company_name', 'N/A')
                quantity = holding.get('quantity', 0)
                current_price = holding.get('current_price', 0)
                avg_price = holding.get('avg_price', 0)
                market_value = holding.get('market_value', 0)
                gain_loss = holding.get('gain_loss', 0)
                gain_loss_percent = holding.get('gain_loss_percent', 0)

                # Calculate position size as percentage of total portfolio
                position_size = (market_value / total_value * 100) if total_value > 0 else 0

                summary += f"""
- {symbol} ({company}):
  Shares: {quantity}, Avg Price: ${avg_price:.2f}, Current: ${current_price:.2f}
  Value: ${market_value:,.2f} ({position_size:.1f}% of portfolio)
  Gain/Loss: ${gain_loss:,.2f} ({gain_loss_percent:+.2f}%)
"""
        else:
            summary += "\nNo stock holdings - portfolio is 100% cash\n"

        # Add cash allocation percentage
        cash_percent = (cash / total_value * 100) if total_value > 0 else 100
        summary += f"\nCash Allocation: ${cash:,.2f} ({cash_percent:.1f}% of portfolio)"

        return summary

    @staticmethod
    def _calculate_metrics(portfolio_data, holdings_data):
        """Calculate portfolio metrics"""

        total_value = portfolio_data.get('total_value', 0)
        cash = portfolio_data.get('current_cash', 0)

        # Calculate number of positions
        num_positions = len([h for h in holdings_data if h.get('quantity', 0) > 0])

        # Calculate concentration (% in largest position)
        max_position_value = 0
        if holdings_data:
            max_position_value = max([h.get('market_value', 0) for h in holdings_data], default=0)

        concentration = (max_position_value / total_value * 100) if total_value > 0 else 0

        # Calculate cash percentage
        cash_percent = (cash / total_value * 100) if total_value > 0 else 100

        # Count winning vs losing positions
        winning_positions = len([h for h in holdings_data if h.get('gain_loss', 0) > 0])
        losing_positions = len([h for h in holdings_data if h.get('gain_loss', 0) < 0])

        return {
            'num_positions': num_positions,
            'concentration': round(concentration, 1),
            'cash_percent': round(cash_percent, 1),
            'winning_positions': winning_positions,
            'losing_positions': losing_positions
        }

    @staticmethod
    def get_stock_recommendations(available_cash, current_holdings=None):
        """
        Get AI-powered stock recommendations based on available cash

        Args:
            available_cash: Amount of cash available for investment
            current_holdings: Optional list of current holdings to avoid over-concentration

        Returns:
            Dict containing AI recommendations
        """
        api_key = os.getenv('GROQ_API_KEY')

        if not api_key:
            return {
                'success': False,
                'error': 'API key not configured. Please set GROQ_API_KEY environment variable.'
            }

        try:
            client = Groq(api_key=api_key)

            # Prepare holdings context
            holdings_context = ""
            if current_holdings and len(current_holdings) > 0:
                holdings_context = "\n\nCurrent Holdings:\n"
                for holding in current_holdings:
                    symbol = holding.get('symbol', 'N/A')
                    quantity = holding.get('quantity', 0)
                    value = holding.get('market_value', 0)
                    holdings_context += f"- {symbol}: {quantity} shares, ${value:,.2f}\n"
            else:
                holdings_context = "\n\nThis is a new portfolio with no current holdings.\n"

            # Create the recommendation prompt
            prompt = f"""You are an expert financial advisor. A client has ${available_cash:,.2f} available to invest in stocks.
{holdings_context}

Based on current market conditions and the available cash, provide 3-5 specific stock recommendations. For each recommendation, include:

1. **Stock Symbol and Company Name**
2. **Recommended Investment Amount** (what portion of the ${available_cash:,.2f} to allocate)
3. **Rationale** (why this stock is a good choice right now)
4. **Risk Level** (Low/Medium/High)

Consider:
- Diversification across different sectors
- Mix of growth and value stocks
- Current market trends and conditions
- The client's available cash of ${available_cash:,.2f}
- Avoiding over-concentration if they already have holdings

Format your response as a clear, structured list. Be specific with stock symbols and investment amounts. Make sure the total recommended investment doesn't exceed ${available_cash:,.2f}."""

            # Call Groq API
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are an expert financial advisor providing actionable stock recommendations."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.7
            )

            recommendations = response.choices[0].message.content

            return {
                'success': True,
                'recommendations': recommendations,
                'available_cash': available_cash,
                'model': 'Llama 3.3 70B (via Groq)'
            }

        except Exception as e:
            print(f"Stock recommendation error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
