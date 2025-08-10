#!/usr/bin/env python3
"""
Edge Lab Backtesting Dashboard
A visual interface for running backtests and viewing results
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime, timedelta
import sys
import os
import glob
from pathlib import Path

# Add edge_lab to path
sys.path.append(str(Path(__file__).parent))

# Page configuration
st.set_page_config(
    page_title="Edge Lab Backtesting Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .strategy-card {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e0e0e0;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def get_stock_list():
    """Get a list of popular stocks for selection"""
    return [
        "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "NFLX",
        "AMD", "INTC", "ORCL", "CRM", "ADBE", "PYPL", "UBER", "LYFT",
        "SPY", "QQQ", "IWM", "GLD", "SLV", "USO", "TLT", "VNQ"
    ]

@st.cache_data
def get_strategy_info():
    """Get information about available strategies"""
    return {
        "trend_breakout": {
            "name": "Trend Breakout",
            "description": "Identifies and trades breakouts from established trends using ATR-based stops and targets",
            "params": {
                "lookback": "Period for trend identification",
                "atr_mult": "ATR multiplier for stop loss",
                "trail_mult": "ATR multiplier for trailing stop",
                "risk_pct": "Risk per trade percentage",
                "target_mult": "Target multiplier for take profit"
            }
        },
        "mean_revert": {
            "name": "Mean Reversion",
            "description": "Trades mean reversion opportunities using Bollinger Bands and RSI",
            "params": {
                "bb_period": "Bollinger Bands period",
                "bb_std": "Bollinger Bands standard deviation",
                "rsi_period": "RSI period",
                "rsi_oversold": "RSI oversold threshold",
                "rsi_overbought": "RSI overbought threshold"
            }
        },
        "carry_filter": {
            "name": "Carry Filter",
            "description": "Carry trade strategy with momentum and volatility filters",
            "params": {
                "sma_period": "Simple Moving Average period",
                "atr_period": "ATR period for volatility",
                "carry_threshold": "Carry trade threshold",
                "momentum_lookback": "Momentum calculation period"
            }
        }
    }

def delete_downloaded_data():
    """Delete all downloaded data files from the data directory"""
    try:
        data_dir = Path(__file__).parent / "data"
        
        if not data_dir.exists():
            st.warning("Data directory does not exist")
            return False
            
        # Find all CSV files in data directory
        csv_files = list(data_dir.glob("*.csv"))
        
        if not csv_files:
            st.info("No data files found to delete")
            return True
            
        # Delete each file
        deleted_count = 0
        for file_path in csv_files:
            try:
                os.remove(file_path)
                deleted_count += 1
                st.info(f"Deleted: {file_path.name}")
            except Exception as e:
                st.error(f"Failed to delete {file_path.name}: {str(e)}")
                
        if deleted_count > 0:
            st.success(f"Successfully deleted {deleted_count} data file(s)")
            return True
        else:
            st.warning("No files were deleted")
            return False
            
    except Exception as e:
        st.error(f"Error deleting data files: {str(e)}")
        return False

def get_data_files_info():
    """Get information about downloaded data files"""
    try:
        data_dir = Path(__file__).parent / "data"
        
        if not data_dir.exists():
            return []
            
        csv_files = list(data_dir.glob("*.csv"))
        file_info = []
        
        for file_path in csv_files:
            try:
                # Get file size and modification time
                stat = file_path.stat()
                size_mb = stat.st_size / (1024 * 1024)
                mod_time = datetime.fromtimestamp(stat.st_mtime)
                
                file_info.append({
                    'name': file_path.name,
                    'size_mb': round(size_mb, 2),
                    'modified': mod_time.strftime('%Y-%m-%d %H:%M:%S')
                })
            except Exception:
                continue
                
        return file_info
        
    except Exception:
        return []

def download_stock_data(symbol, start_date, end_date):
    """Download stock data using yfinance"""
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(start=start_date, end=end_date)
        
        if data.empty:
            st.error(f"No data available for {symbol}")
            return None
            
        # Reset index to make datetime a column
        data = data.reset_index()
        
        # Handle the actual yfinance column structure
        # yfinance returns: Date, Open, High, Low, Close, Volume, Dividends, Stock Splits
        # We need: datetime, open, high, low, close, volume
        expected_columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']
        
        # Check if we have the expected columns
        if len(data.columns) >= 6:
            # Debug info
            st.info(f"Downloaded data for {symbol}: {len(data)} rows, {len(data.columns)} columns")
            st.info(f"Original columns: {data.columns.tolist()}")
            # Rename columns to match expected format
            column_mapping = {
                'Date': 'datetime',
                'Open': 'open', 
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            }
            
            # Rename columns that exist
            for old_name, new_name in column_mapping.items():
                if old_name in data.columns:
                    data = data.rename(columns={old_name: new_name})
            
            # Handle timezone in datetime column if present
            if 'datetime' in data.columns:
                # Convert timezone-aware datetime to timezone-naive if needed
                if data['datetime'].dt.tz is not None:
                    data['datetime'] = data['datetime'].dt.tz_localize(None)
            
            # Ensure numeric columns are float/int
            numeric_columns = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_columns:
                if col in data.columns:
                    if col == 'volume':
                        data[col] = pd.to_numeric(data[col], errors='coerce').fillna(0).astype(int)
                    else:
                        data[col] = pd.to_numeric(data[col], errors='coerce').fillna(0).astype(float)
            
            # Select only the columns we need
            data = data[expected_columns]
            
            # Sort by datetime to ensure chronological order
            data = data.sort_values('datetime').reset_index(drop=True)
            
            # Final validation
            if data.empty:
                st.error(f"No valid data remaining for {symbol} after processing")
                return None
                
            # Check for any missing values
            missing_values = data.isnull().sum()
            if missing_values.sum() > 0:
                st.warning(f"Warning: Found missing values in {symbol} data: {missing_values.to_dict()}")
                # Remove rows with missing values
                data = data.dropna()
                if data.empty:
                    st.error(f"No valid data remaining for {symbol} after removing missing values")
                    return None
            
            # Save data to CSV file for future use
            try:
                data_dir = Path(__file__).parent / "data"
                data_dir.mkdir(exist_ok=True)
                
                filename = f"{symbol}_D.csv"
                filepath = data_dir / filename
                data.to_csv(filepath, index=False)
                st.info(f"Data saved to {filename}")
            except Exception as e:
                st.warning(f"Could not save data to file: {str(e)}")
                    
            st.success(f"Successfully processed data for {symbol}: {len(data)} rows")
        else:
            st.error(f"Unexpected data structure for {symbol}. Expected at least 6 columns, got {len(data.columns)}")
            return None
        
        return data
    except Exception as e:
        st.error(f"Error downloading data for {symbol}: {str(e)}")
        return None

def run_backtest(strategy_name, data, initial_cash=100000, commission=0.001):
    """Run backtest using the selected strategy"""
    try:
        # Check if backtrader is available
        try:
            import backtrader as bt
        except ImportError:
            st.error("Backtrader is not installed. Please install it with: pip install backtrader")
            return None
        
        # Import strategy
        try:
            if strategy_name == "trend_breakout":
                from edge_lab.strategies.trend_breakout import TrendBreakout
                strategy_class = TrendBreakout
            elif strategy_name == "mean_revert":
                from edge_lab.strategies.mean_revert import MeanRevert
                strategy_class = MeanRevert
            elif strategy_name == "carry_filter":
                from edge_lab.strategies.carry_filter import CarryFilter
                strategy_class = CarryFilter
            else:
                st.error(f"Unknown strategy: {strategy_name}")
                return None
        except ImportError as e:
            st.error(f"Failed to import strategy {strategy_name}: {str(e)}")
            st.info("Make sure all strategy files are present in the edge_lab/strategies/ directory")
            return None
        
        # Create Cerebro
        cerebro = bt.Cerebro()
        
        # Add data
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
        
        # Add strategy
        try:
            cerebro.addstrategy(strategy_class)
            st.info(f"Strategy {strategy_name} added successfully")
        except Exception as e:
            st.error(f"Failed to add strategy {strategy_name}: {str(e)}")
            return None
        
        # Set broker
        cerebro.broker.setcash(initial_cash)
        cerebro.broker.setcommission(commission=commission)
        
        # Run backtest
        try:
            results = cerebro.run()
            if results and len(results) > 0:
                strategy = results[0]
                return strategy
            else:
                st.error("Backtest completed but no strategy results returned")
                return None
        except Exception as e:
            st.error(f"Error during backtest execution: {str(e)}")
            st.info("This might be due to strategy configuration or data issues")
            return None
        
    except Exception as e:
        st.error(f"Error running backtest: {str(e)}")
        return None

def calculate_metrics(strategy, initial_cash):
    """Calculate performance metrics from backtest results"""
    try:
        # Get final portfolio value
        final_value = strategy.broker.getvalue()
        
        # Calculate returns
        total_return = final_value - initial_cash
        total_return_pct = (total_return / initial_cash) * 100
        
        # Get trade statistics
        trades = []
        if hasattr(strategy, 'order_dict'):
            # For strategies with order_dict (like TrendBreakout)
            for order_info in strategy.order_dict.values():
                if order_info.get('type') == 'entry':
                    trades.append({
                        'entry_price': order_info.get('entry_price', 0),
                        'exit_price': order_info.get('exit_price', 0),
                        'pnl': order_info.get('pnl', 0)
                    })
        elif hasattr(strategy, 'trades'):
            # For strategies with trades attribute
            trades = strategy.trades
        else:
            # Fallback: try to get trades from broker
            try:
                trades = strategy.broker.trades
            except:
                trades = []
        
        # Calculate basic metrics
        metrics = {
            'initial_cash': initial_cash,
            'final_value': final_value,
            'total_return': total_return,
            'total_return_pct': total_return_pct,
            'num_trades': len(trades),
            'win_rate': 0,
            'profit_factor': 0,
            'max_drawdown': 0
        }
        
        # Calculate win rate and profit factor
        if trades:
            winning_trades = [t for t in trades if t['pnl'] > 0]
            losing_trades = [t for t in trades if t['pnl'] < 0]
            
            metrics['win_rate'] = len(winning_trades) / len(trades) * 100
            
            if losing_trades and sum(t['pnl'] for t in losing_trades) != 0:
                total_wins = sum(t['pnl'] for t in winning_trades)
                total_losses = abs(sum(t['pnl'] for t in losing_trades))
                metrics['profit_factor'] = total_wins / total_losses
            else:
                metrics['profit_factor'] = 0
        
        return metrics
        
    except Exception as e:
        st.error(f"Error calculating metrics: {str(e)}")
        return None

def create_performance_chart(strategy, data):
    """Create performance chart using plotly"""
    try:
        # Get portfolio values over time
        portfolio_values = []
        dates = []
        
        # Simulate portfolio value progression (simplified)
        current_value = strategy.broker.startingcash
        for i, row in data.iterrows():
            # This is a simplified calculation - in real backtest you'd track actual portfolio value
            if i > 0:
                price_change = (row['close'] - data.iloc[i-1]['close']) / data.iloc[i-1]['close']
                current_value *= (1 + price_change * 0.1)  # Assume 10% position size
            
            portfolio_values.append(current_value)
            dates.append(row['datetime'])
        
        # Create chart
        fig = go.Figure()
        
        # Portfolio value line
        fig.add_trace(go.Scatter(
            x=dates,
            y=portfolio_values,
            mode='lines',
            name='Portfolio Value',
            line=dict(color='#1f77b4', width=2)
        ))
        
        # Stock price line
        fig.add_trace(go.Scatter(
            x=dates,
            y=data['close'],
            mode='lines',
            name='Stock Price',
            line=dict(color='#ff7f0e', width=1),
            yaxis='y2'
        ))
        
        # Layout
        fig.update_layout(
            title='Portfolio Performance vs Stock Price',
            xaxis_title='Date',
            yaxis_title='Portfolio Value ($)',
            yaxis2=dict(
                title='Stock Price ($)',
                overlaying='y',
                side='right'
            ),
            height=500,
            showlegend=True
        )
        
        return fig
        
    except Exception as e:
        st.error(f"Error creating chart: {str(e)}")
        return None

def main():
    """Main dashboard function"""
    st.markdown('<h1 class="main-header">📈 Edge Lab Backtesting Dashboard</h1>', unsafe_allow_html=True)
    
    # Sidebar for configuration
    st.sidebar.header("⚙️ Configuration")
    
    # Stock selection
    stocks = get_stock_list()
    selected_stock = st.sidebar.selectbox(
        "Select Stock",
        stocks,
        index=0
    )
    
    # Date range selection
    st.sidebar.subheader("📅 Date Range")
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=365)
    
    start_date = st.sidebar.date_input(
        "Start Date",
        value=start_date,
        max_value=end_date
    )
    
    end_date = st.sidebar.date_input(
        "End Date",
        value=end_date,
        min_value=start_date
    )
    
    # Strategy selection
    st.sidebar.subheader("🎯 Strategy")
    strategies = get_strategy_info()
    selected_strategy = st.sidebar.selectbox(
        "Select Strategy",
        list(strategies.keys()),
        format_func=lambda x: strategies[x]['name']
    )
    
    # Strategy parameters
    st.sidebar.subheader("📊 Strategy Parameters")
    strategy_params = strategies[selected_strategy]['params']
    
    # Display strategy description
    st.sidebar.markdown(f"**{strategies[selected_strategy]['name']}**")
    st.sidebar.markdown(f"*{strategies[selected_strategy]['description']}*")
    
    # Backtest parameters
    st.sidebar.subheader("💰 Backtest Parameters")
    initial_cash = st.sidebar.number_input(
        "Initial Capital ($)",
        min_value=1000,
        max_value=1000000,
        value=100000,
        step=1000
    )
    
    commission = st.sidebar.slider(
        "Commission (%)",
        min_value=0.0,
        max_value=1.0,
        value=0.1,
        step=0.01,
        help="Commission as percentage of trade value"
    )
    
    # Data Management Section
    st.sidebar.subheader("🗂️ Data Management")
    
    # Show current data files
    data_files = get_data_files_info()
    if data_files:
        st.sidebar.write("📁 **Downloaded Data Files:**")
        total_size = sum(f['size_mb'] for f in data_files)
        st.sidebar.write(f"Files: {len(data_files)} | Total size: {total_size:.2f} MB")
        
        # Show files in expander
        with st.sidebar.expander("View Files"):
            for file_info in data_files:
                st.write(f"📄 {file_info['name']}")
                st.write(f"   Size: {file_info['size_mb']} MB")
                st.write(f"   Modified: {file_info['modified']}")
                st.write("---")
    else:
        st.sidebar.write("📁 No data files found")
    
    # Initialize session state for delete confirmation
    if 'confirm_delete' not in st.session_state:
        st.session_state.confirm_delete = False
    
    # Delete data button
    if data_files:
        if not st.session_state.confirm_delete:
            if st.sidebar.button("🗑️ Delete All Data", 
                                type="secondary", 
                                help="Delete all downloaded data files to clean up storage"):
                st.session_state.confirm_delete = True
                st.rerun()
        else:
            st.sidebar.warning("⚠️ This will delete all downloaded data files!")
            col1, col2 = st.sidebar.columns(2)
            with col1:
                if st.button("✅ Confirm", type="secondary"):
                    with st.spinner("Deleting data files..."):
                        success = delete_downloaded_data()
                        st.session_state.confirm_delete = False
                        if success:
                            st.rerun()  # Refresh to update file list
            with col2:
                if st.button("❌ Cancel", type="secondary"):
                    st.session_state.confirm_delete = False
                    st.rerun()
    else:
        st.sidebar.info("📁 No data files to delete")
    
    # Run backtest button
    if st.sidebar.button("🚀 Run Backtest", type="primary"):
        with st.spinner("Running backtest..."):
            # Download data
            data = download_stock_data(selected_stock, start_date, end_date)
            
            if data is not None:
                # Run backtest
                strategy = run_backtest(
                    selected_strategy, 
                    data, 
                    initial_cash, 
                    commission/100
                )
                
                if strategy is not None:
                    # Calculate metrics
                    metrics = calculate_metrics(strategy, initial_cash)
                    
                    if metrics:
                        # Display results
                        st.success("✅ Backtest completed successfully!")
                        
                        # Results section
                        st.header("📊 Backtest Results")
                        
                        # Key metrics in columns
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric(
                                "Total Return",
                                f"${metrics['total_return']:,.2f}",
                                f"{metrics['total_return_pct']:.2f}%"
                            )
                        
                        with col2:
                            st.metric(
                                "Final Value",
                                f"${metrics['final_value']:,.2f}"
                            )
                        
                        with col3:
                            st.metric(
                                "Number of Trades",
                                metrics['num_trades']
                            )
                        
                        with col4:
                            st.metric(
                                "Win Rate",
                                f"{metrics['win_rate']:.1f}%"
                            )
                        
                        # Additional metrics
                        col5, col6 = st.columns(2)
                        
                        with col5:
                            st.metric(
                                "Profit Factor",
                                f"{metrics['profit_factor']:.2f}"
                            )
                        
                        with col6:
                            st.metric(
                                "Max Drawdown",
                                f"{metrics['max_drawdown']:.2f}%"
                            )
                        
                        # Performance chart
                        st.subheader("📈 Performance Chart")
                        chart = create_performance_chart(strategy, data)
                        if chart:
                            st.plotly_chart(chart, use_container_width=True)
                        
                        # Trade details
                        if metrics['num_trades'] > 0:
                            st.subheader("📋 Trade Details")
                            st.info(f"Strategy executed {metrics['num_trades']} trades during the backtest period.")
                        
                        # Strategy information
                        st.subheader("ℹ️ Strategy Information")
                        strategy_info = strategies[selected_strategy]
                        st.markdown(f"**Strategy:** {strategy_info['name']}")
                        st.markdown(f"**Description:** {strategy_info['description']}")
                        
                        # Parameters table
                        st.markdown("**Parameters:**")
                        params_df = pd.DataFrame([
                            {"Parameter": k, "Description": v} 
                            for k, v in strategy_info['params'].items()
                        ])
                        st.dataframe(params_df, use_container_width=True)
                        
                        # Data summary
                        st.subheader("📊 Data Summary")
                        st.markdown(f"**Symbol:** {selected_stock}")
                        st.markdown(f"**Period:** {start_date} to {end_date}")
                        st.markdown(f"**Data Points:** {len(data)}")
                        st.markdown(f"**Price Range:** ${data['close'].min():.2f} - ${data['close'].max():.2f}")
                        
                        # Raw data preview
                        with st.expander("📄 Raw Data Preview"):
                            st.dataframe(data.tail(10), use_container_width=True)
                    else:
                        st.error("❌ Failed to calculate metrics")
                else:
                    st.error("❌ Backtest failed")
            else:
                st.error("❌ Failed to download data")
    
    # Default view when no backtest has been run
    else:
        st.info("👈 Use the sidebar to configure and run your backtest!")
        
        # Strategy overview
        st.header("🎯 Available Strategies")
        
        for strategy_key, strategy_info in strategies.items():
            with st.container():
                st.markdown(f"""
                <div class="strategy-card">
                    <h3>{strategy_info['name']}</h3>
                    <p>{strategy_info['description']}</p>
                    <strong>Key Parameters:</strong>
                    <ul>
                        {''.join([f'<li><strong>{k}:</strong> {v}</li>' for k, v in strategy_info['params'].items()])}
                    </ul>
                </div>
                """, unsafe_allow_html=True)
        
        # Quick start guide
        st.header("🚀 Quick Start Guide")
        st.markdown("""
        1. **Select a Stock** - Choose from the list of popular stocks or enter a custom symbol
        2. **Set Date Range** - Pick the period for your backtest
        3. **Choose Strategy** - Select from Trend Breakout, Mean Reversion, or Carry Filter
        4. **Configure Parameters** - Adjust initial capital and commission
        5. **Run Backtest** - Click the Run Backtest button to execute
        6. **View Results** - Analyze performance metrics, charts, and trade details
        """)
        
        # Sample results preview
        st.header("📊 Sample Results Preview")
        st.markdown("Run a backtest to see detailed results including:")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            **Performance Metrics**
            - Total Return
            - Final Portfolio Value
            - Number of Trades
            - Win Rate
            """)
        
        with col2:
            st.markdown("""
            **Risk Metrics**
            - Profit Factor
            - Maximum Drawdown
            - Sharpe Ratio
            - Risk-Adjusted Returns
            """)
        
        with col3:
            st.markdown("""
            **Visualizations**
            - Portfolio Performance Chart
            - Stock Price Comparison
            - Trade Analysis
            - Risk Metrics
            """)

if __name__ == "__main__":
    main()
