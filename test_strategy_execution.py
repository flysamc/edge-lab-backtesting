#!/usr/bin/env python3
"""
Test script to run the actual mean revert strategy and isolate the error
"""

import backtrader as bt
import pandas as pd
import numpy as np
from datetime import datetime
import sys
from pathlib import Path

# Add the edge_lab package to the path
sys.path.append(str(Path(__file__).parent))

def test_mean_revert_strategy():
    """Test the actual mean revert strategy"""
    print("Testing Mean Revert Strategy...")
    
    try:
        # Import the strategy
        from edge_lab.strategies.mean_revert import MeanRevert
        print("✓ Strategy imported successfully")
        
        # Create realistic sample data
        dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
        
        # Create realistic price data with some variation
        np.random.seed(42)  # For reproducible results
        
        # Start with a base price and add some random walk
        base_price = 100
        returns = np.random.normal(0, 0.02, len(dates))  # 2% daily volatility
        prices = [base_price]
        
        for ret in returns[1:]:
            new_price = prices[-1] * (1 + ret)
            prices.append(new_price)
        
        # Create OHLC data
        data = pd.DataFrame({
            'open': prices,
            'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'close': prices,
            'volume': np.random.randint(800, 1200, len(dates))
        }, index=dates)  # Set the index to dates
        
        # Ensure high >= low and high >= open, close
        data['high'] = data[['open', 'close', 'high']].max(axis=1)
        data['low'] = data[['open', 'close', 'low']].min(axis=1)
        
        print("✓ Realistic sample data created successfully")
        print(f"   Data shape: {data.shape}")
        print(f"   Price range: ${data['low'].min():.2f} - ${data['high'].max():.2f}")
        
        # Create Cerebro
        cerebro = bt.Cerebro()
        
        # Add data
        bt_data = bt.feeds.PandasData(
            dataname=data,
            datetime=None,  # Use index as datetime
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1
        )
        cerebro.adddata(bt_data)
        
        # Add strategy
        cerebro.addstrategy(MeanRevert)
        print("✓ Strategy added successfully")
        
        # Set broker
        cerebro.broker.setcash(100000)
        cerebro.broker.setcommission(commission=0.001)
        
        # Run
        print("Running strategy...")
        results = cerebro.run()
        print("✓ Strategy executed successfully!")
        
        return results
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    test_mean_revert_strategy()
