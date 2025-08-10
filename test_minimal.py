#!/usr/bin/env python3
"""
Minimal test to isolate the backtest issue
"""

import backtrader as bt
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

# Add the edge_lab package to the path
sys.path.append(str(Path(__file__).parent))

def test_minimal_backtest():
    """Test minimal backtest without Edge Lab components"""
    print("Testing minimal backtest...")
    
    # Create sample data
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    data = pd.DataFrame({
        'open': [100] * len(dates),
        'high': [105] * len(dates),
        'low': [95] * len(dates),
        'close': [102] * len(dates),
        'volume': [1000] * len(dates)
    }, index=dates)
    
    # Create simple strategy
    class SimpleStrategy(bt.Strategy):
        def __init__(self):
            self.sma = bt.indicators.SimpleMovingAverage(self.data.close, period=20)
        
        def next(self):
            if len(self.data) > 20:
                if self.data.close[0] > self.sma[0]:
                    if not self.getposition().size:
                        self.buy()
                else:
                    if self.getposition().size:
                        self.sell()
    
    # Create Cerebro
    cerebro = bt.Cerebro()
    
    # Add data
    bt_data = bt.feeds.PandasData(
        dataname=data,
        datetime=None,
        open='open',
        high='high',
        low='low',
        close='close',
        volume='volume',
        openinterest=-1
    )
    cerebro.adddata(bt_data)
    
    # Add strategy
    cerebro.addstrategy(SimpleStrategy)
    
    # Set broker
    cerebro.broker.setcash(100000)
    cerebro.broker.setcommission(commission=0.001)
    
    # Run
    print("Running minimal backtest...")
    results = cerebro.run()
    print("Minimal backtest completed successfully!")
    
    return results

def test_edge_lab_strategy():
    """Test Edge Lab strategy in isolation"""
    print("\nTesting Edge Lab strategy...")
    
    try:
        from edge_lab.strategies.trend_breakout import TrendBreakout
        print("Strategy imported successfully")
        
        # Create sample data
        dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
        data = pd.DataFrame({
            'open': [100] * len(dates),
            'high': [105] * len(dates),
            'low': [95] * len(dates),
            'close': [102] * len(dates),
            'volume': [1000] * len(dates)
        }, index=dates)
        
        # Create Cerebro
        cerebro = bt.Cerebro()
        
        # Add data
        bt_data = bt.feeds.PandasData(
            dataname=data,
            datetime=None,
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1
        )
        cerebro.adddata(bt_data)
        
        # Add strategy without risk gate
        cerebro.addstrategy(TrendBreakout)
        
        # Set broker
        cerebro.broker.setcash(100000)
        cerebro.broker.setcommission(commission=0.001)
        
        # Run
        print("Running Edge Lab strategy...")
        results = cerebro.run()
        print("Edge Lab strategy completed successfully!")
        
        return results
        
    except Exception as e:
        print(f"Edge Lab strategy test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("=" * 60)
    print("MINIMAL BACKTEST TEST")
    print("=" * 60)
    
    # Test 1: Minimal backtest
    try:
        test_minimal_backtest()
    except Exception as e:
        print(f"Minimal backtest failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 2: Edge Lab strategy
    test_edge_lab_strategy()
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)
