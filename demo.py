#!/usr/bin/env python3
"""
Edge Lab Demo - Showcase the backtesting framework
"""

import sys
import os
from pathlib import Path

# Add the edge_lab package to the path
sys.path.append(str(Path(__file__).parent))

def demo_metrics():
    """Demonstrate metrics calculation"""
    print("=" * 60)
    print("METRICS CALCULATION DEMO")
    print("=" * 60)
    
    from edge_lab.reporting.metrics import calculate_metrics
    
    # Sample data
    initial_value = 100000
    final_value = 125000
    
    returns = {
        'rtot': 0.25,
        'std': 0.18,
        'returns': [0.01, -0.005, 0.02, -0.01, 0.015]
    }
    
    drawdown = {
        'max': {'drawdown': 0.08}
    }
    
    trades = {
        'total': {'total': 25},
        'won': {
            'total': 15,
            'pnl': {'average': 2000},
            'streak': {'current': 5}
        },
        'lost': {
            'total': 10,
            'pnl': {'average': -1200},
            'streak': {'current': 3}
        }
    }
    
    # Calculate metrics
    metrics = calculate_metrics(
        initial_value=initial_value,
        final_value=final_value,
        returns=returns,
        drawdown=drawdown,
        trades=trades
    )
    
    # Display results
    print(f"Portfolio Performance:")
    print(f"  Initial Value: ${initial_value:,.2f}")
    print(f"  Final Value: ${final_value:,.2f}")
    print(f"  Total Return: {metrics['returns']['total_return_pct']:.2f}%")
    print(f"  Annual Return: {metrics['returns']['annual_return_pct']:.2f}%")
    print()
    
    print(f"Risk Metrics:")
    print(f"  Volatility: {metrics['risk']['volatility_pct']:.2f}%")
    print(f"  Max Drawdown: {metrics['risk']['max_drawdown_pct']:.2f}%")
    print(f"  VaR (95%): {metrics['risk']['var_95']:.2f}%")
    print()
    
    print(f"Performance Ratios:")
    print(f"  Sharpe Ratio: {metrics['ratios']['sharpe_ratio']:.2f}")
    print(f"  Sortino Ratio: {metrics['ratios']['sortino_ratio']:.2f}")
    print(f"  Calmar Ratio: {metrics['ratios']['calmar_ratio']:.2f}")
    print()
    
    print(f"Trade Analysis:")
    print(f"  Total Trades: {metrics['trades']['total_trades']}")
    print(f"  Win Rate: {metrics['trades']['win_rate_pct']:.2f}%")
    print(f"  Profit Factor: {metrics['trades']['profit_factor']:.2f}")
    print(f"  Expected Value: ${metrics['trades']['expected_value']:.2f}")

def demo_position_sizing():
    """Demonstrate position sizing"""
    print("\n" + "=" * 60)
    print("POSITION SIZING DEMO")
    print("=" * 60)
    
    from edge_lab.risk.sizing import position_size
    
    # Sample scenario
    equity = 100000
    risk_pct = 0.02  # 2% risk per trade
    entry_price = 150
    stop_price = 142.50
    
    print(f"Position Sizing Scenario:")
    print(f"  Account Equity: ${equity:,.2f}")
    print(f"  Risk Per Trade: {risk_pct:.1%}")
    print(f"  Entry Price: ${entry_price:.2f}")
    print(f"  Stop Price: ${stop_price:.2f}")
    print()
    
    # Calculate position size
    position = position_size(equity, risk_pct, entry_price, stop_price)
    
    print(f"Position Sizing Results:")
    print(f"  Shares to Trade: {position.shares}")
    print(f"  Risk Amount: ${position.risk_amount:.2f}")
    print(f"  Actual Risk %: {position.actual_risk_pct:.2%}")
    print(f"  Position Value: ${position.shares * position.entry_price:,.2f}")

def demo_config_validation():
    """Demonstrate configuration validation"""
    print("\n" + "=" * 60)
    print("CONFIGURATION VALIDATION DEMO")
    print("=" * 60)
    
    from edge_lab.engines.backtest import BacktestConfig
    
    try:
        # Valid configuration
        config = BacktestConfig(
            strategy='trend_breakout',
            symbols=['AAPL', 'MSFT'],
            start_date='2020-01-01',
            end_date='2023-12-31',
            risk_pct=0.01,
            initial_cash=100000
        )
        
        print("✓ Valid configuration created successfully")
        print(f"  Strategy: {config.strategy}")
        print(f"  Symbols: {config.symbols}")
        print(f"  Period: {config.start_date} to {config.end_date}")
        print(f"  Risk: {config.risk_pct:.1%}")
        print(f"  Capital: ${config.initial_cash:,.2f}")
        
    except Exception as e:
        print(f"✗ Configuration creation failed: {e}")

def demo_cli_help():
    """Show CLI help information"""
    print("\n" + "=" * 60)
    print("CLI INTERFACE DEMO")
    print("=" * 60)
    
    print("Edge Lab provides a comprehensive CLI interface:")
    print()
    print("Available Commands:")
    print("  backtest      - Run a single backtest")
    print("  walkforward   - Run walk-forward analysis")
    print("  download-data - Download market data")
    print("  validate      - Validate configuration")
    print("  list-strategies - List available strategies")
    print()
    print("Example Usage:")
    print("  python -m edge_lab.main backtest \\")
    print("    --strategy trend_breakout \\")
    print("    --symbols AAPL,MSFT \\")
    print("    --start-date 2020-01-01 \\")
    print("    --end-date 2023-12-31 \\")
    print("    --risk-pct 0.01")
    print()
    print("For help on any command:")
    print("  python -m edge_lab.main <command> --help")

def main():
    """Run the demo"""
    print("EDGE LAB BACKTESTING FRAMEWORK DEMO")
    print("=" * 60)
    print("This demo showcases the key features of the Edge Lab framework.")
    print()
    
    try:
        # Run demos
        demo_metrics()
        demo_position_sizing()
        demo_config_validation()
        demo_cli_help()
        
        print("\n" + "=" * 60)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("The Edge Lab framework is ready to use!")
        print()
        print("Next steps:")
        print("1. Review the examples/ directory")
        print("2. Try running a simple backtest")
        print("3. Explore the CLI interface")
        print("4. Check the README.md for detailed documentation")
        
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
