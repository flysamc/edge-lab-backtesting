#!/usr/bin/env python3
"""
Test script to isolate the Order.Valid issue
"""

import backtrader as bt
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

# Add the edge_lab package to the path
sys.path.append(str(Path(__file__).parent))

def test_order_attributes():
    """Test Order attributes and status values"""
    print("Testing Order attributes...")
    
    # Check Order status values
    print("Available Order status values:")
    for attr in dir(bt.Order):
        if not attr.startswith('_') and 'Status' in attr:
            print(f"  {attr}")
    
    print("\nAvailable Order status constants:")
    for attr in dir(bt.Order):
        if not attr.startswith('_') and attr.isupper():
            print(f"  {attr}")
    
    # Check if Valid exists
    if hasattr(bt.Order, 'Valid'):
        print("\n✓ Order.Valid exists")
    else:
        print("\n✗ Order.Valid does not exist")
    
    # Check what status values are actually used in strategies
    print("\nChecking strategy status usage...")
    
    # Create sample data
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    data = pd.DataFrame({
        'open': [100] * len(dates),
        'high': [105] * len(dates),
        'low': [95] * len(dates),
        'close': [102] * len(dates),
        'volume': [1000] * len(dates)
    }, index=dates)
    
    # Create simple strategy that checks order status
    class TestStrategy(bt.Strategy):
        def __init__(self):
            self.order = None
        
        def next(self):
            if not self.order and len(self.data) > 20:
                self.order = self.buy()
        
        def notify_order(self, order):
            print(f"Order status: {order.status}")
            print(f"Order status name: {order.getstatusname()}")
            print(f"Order completed: {order.status == bt.Order.Completed}")
            print(f"Order submitted: {order.status == bt.Order.Submitted}")
            print(f"Order accepted: {order.status == bt.Order.Accepted}")
            
            # This is where the error might occur
            try:
                if order.status == bt.Order.Valid:
                    print("Order is valid")
                else:
                    print("Order is not valid")
            except AttributeError as e:
                print(f"Error accessing Order.Valid: {e}")
    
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
    cerebro.addstrategy(TestStrategy)
    
    # Set broker
    cerebro.broker.setcash(100000)
    cerebro.broker.setcommission(commission=0.001)
    
    # Run
    print("Running test strategy...")
    try:
        results = cerebro.run()
        print("Test completed successfully!")
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_order_attributes()
