#!/usr/bin/env python3
"""
Simple backtest example using Edge Lab
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from edge_lab.engines.backtest import BacktestEngine, BacktestConfig
from edge_lab.strategies.trend_breakout import TrendBreakout

def run_simple_backtest():
    """Run a simple backtest with the trend breakout strategy"""
    
    # Configuration
    config = BacktestConfig(
        strategy='trend_breakout',
        symbols=['AAPL', 'MSFT'],
        timeframe='D',
        start_date='2020-01-01',
        end_date='2023-12-31',
        params={
            'lookback': 20,
            'atr_mult': 2.0,
            'trail_mult': 2.0,
            'risk_pct': 0.02,
            'target_mult': 3.0
        },
        commission=0.0005,
        slippage=0.0001,
        risk_pct=0.01,
        initial_cash=100000,
        seed=42
    )
    
    # Run backtest
    print("Starting backtest...")
    engine = BacktestEngine(config, output_dir="example_runs")
    results = engine.run()
    
    print(f"\nBacktest completed!")
    print(f"Results saved to: {results['run_dir']}")
    
    return results

if __name__ == "__main__":
    try:
        results = run_simple_backtest()
        print("Example completed successfully!")
    except Exception as e:
        print(f"Error running example: {e}")
        import traceback
        traceback.print_exc()
