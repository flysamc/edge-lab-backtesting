#!/usr/bin/env python3
"""
Test script to test the dashboard's backtest function
"""

import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

# Add the current directory to the path
sys.path.append(str(Path(__file__).parent))

def test_dashboard_backtest():
    """Test the dashboard's backtest function"""
    print("Testing Dashboard Backtest Function...")
    
    try:
        # Import the dashboard function
        from dashboard import run_backtest
        print("✓ Dashboard function imported successfully")
        
        # Create sample data
        dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
        data = pd.DataFrame({
            'datetime': dates,
            'open': [100] * len(dates),
            'high': [105] * len(dates),
            'low': [95] * len(dates),
            'close': [102] * len(dates),
            'volume': [1000] * len(dates)
        })
        
        print("✓ Sample data created successfully")
        print(f"Data shape: {data.shape}")
        print(f"Columns: {data.columns.tolist()}")
        
        # Test the backtest function
        print("Running backtest with mean_revert strategy...")
        
        # Add more detailed error handling
        try:
            result = run_backtest('mean_revert', data, initial_cash=100000, commission=0.001)
            
            if result:
                print("✓ Backtest completed successfully!")
                print(f"Final portfolio value: {result.broker.getvalue():.2f}")
            else:
                print("✗ Backtest failed - returned None")
                
        except Exception as e:
            print(f"✗ Backtest execution error: {e}")
            import traceback
            traceback.print_exc()
            
    except Exception as e:
        print(f"✗ Import/Setup error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_dashboard_backtest()
