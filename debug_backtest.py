#!/usr/bin/env python3
"""
Debug script to isolate the exact error during backtest execution
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import backtrader as bt
from datetime import datetime

# Add the current directory to the path
sys.path.append(str(Path(__file__).parent))

def debug_backtest():
    """Debug the backtest execution step by step"""
    print("=== DEBUGGING BACKTEST EXECUTION ===")
    
    try:
        # Step 1: Import strategy
        print("\n1. Importing strategy...")
        from edge_lab.strategies.mean_revert import MeanRevert
        print("✓ Strategy imported successfully")
        
        # Step 2: Create realistic sample data (avoiding division by zero)
        print("\n2. Creating realistic sample data...")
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
            'datetime': dates,
            'open': prices,
            'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'close': prices,
            'volume': np.random.randint(800, 1200, len(dates))
        })
        
        # Ensure high >= low and high >= open, close
        data['high'] = data[['open', 'close', 'high']].max(axis=1)
        data['low'] = data[['open', 'close', 'low']].min(axis=1)
        
        print("✓ Realistic sample data created successfully")
        print(f"   Data shape: {data.shape}")
        print(f"   Columns: {data.columns.tolist()}")
        print(f"   Price range: ${data['low'].min():.2f} - ${data['high'].max():.2f}")
        
        # Step 3: Create Cerebro
        print("\n3. Creating Cerebro engine...")
        cerebro = bt.Cerebro()
        print("✓ Cerebro created successfully")
        
        # Step 4: Add data
        print("\n4. Adding data to Cerebro...")
        bt_data = bt.feeds.PandasData(
            dataname=data,
            datetime='datetime',
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1
        )
        cerebro.adddata(bt_data)
        print("✓ Data added successfully")
        
        # Step 5: Add strategy
        print("\n5. Adding strategy to Cerebro...")
        cerebro.addstrategy(MeanRevert)
        print("✓ Strategy added successfully")
        
        # Step 6: Set broker
        print("\n6. Setting broker parameters...")
        cerebro.broker.setcash(100000)
        cerebro.broker.setcommission(commission=0.001)
        print("✓ Broker parameters set successfully")
        
        # Step 7: Run backtest
        print("\n7. Running backtest...")
        print("   This is where the error might occur...")
        
        try:
            results = cerebro.run()
            print("✓ Backtest completed successfully!")
            print(f"   Results: {len(results)} strategy instances returned")
            
            if results and len(results) > 0:
                strategy = results[0]
                final_value = strategy.broker.getvalue()
                print(f"   Final portfolio value: ${final_value:,.2f}")
                return strategy
            else:
                print("✗ No strategy results returned")
                return None
                
        except Exception as e:
            print(f"✗ Backtest execution failed with error: {e}")
            print(f"   Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None
            
    except Exception as e:
        print(f"✗ Setup failed with error: {e}")
        print(f"   Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    debug_backtest()
