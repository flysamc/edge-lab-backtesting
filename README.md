# Edge Lab - Advanced Backtesting Framework

Edge Lab is a comprehensive backtesting framework built on top of Backtrader, designed for quantitative trading research and strategy development. It provides advanced risk management, walk-forward analysis, comprehensive reporting capabilities, and an interactive web-based dashboard.

## Features

- **Multiple Trading Strategies**: Trend following, mean reversion, and carry trade strategies
- **Advanced Risk Management**: Position sizing, risk gates, and portfolio-level risk controls
- **Walk-Forward Analysis**: Robust strategy validation with out-of-sample testing
- **Comprehensive Reporting**: Performance metrics, charts, and trade analysis
- **Data Management**: Automated data downloading and validation
- **CLI Interface**: Easy-to-use command-line tools for running backtests
- **🆕 Interactive Web Dashboard**: Beautiful Streamlit-based interface for visual backtesting
- **🆕 Real-time Data Integration**: Live stock data using yfinance with automatic persistence
- **🆕 Interactive Charts**: Plotly-powered performance visualizations
- **🆕 Strategy Parameter Tuning**: Easy configuration through the web interface
- **🆕 Data Management System**: Clean up downloaded data files with one-click deletion
- **🆕 Bug Fixes**: Resolved order reference issues for stable strategy execution

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd Backtest
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### 🆕 **Option 1: Web Dashboard (Recommended for Beginners)**

Launch the interactive web dashboard:

```bash
streamlit run dashboard.py
```

Then open your browser to `http://localhost:8501` and:
1. Select a stock from the dropdown
2. Choose your date range
3. Pick a strategy (Trend Breakout, Mean Reversion, or Carry Filter) - **All strategies now work reliably!**
4. Configure parameters
5. Click "Run Backtest" to see results
6. **🆕 Use "Data Management" section to monitor and clean up downloaded files**

### **Option 2: Command Line Interface**

#### 1. Run a Simple Backtest

```bash
# Run a backtest with the trend breakout strategy
python -m edge_lab.main backtest \
    --strategy trend_breakout \
    --symbols AAPL,MSFT \
    --start-date 2020-01-01 \
    --end-date 2023-12-31 \
    --risk-pct 0.01 \
    --initial-cash 100000
```

#### 2. Run Walk-Forward Analysis

```bash
# Run walk-forward analysis
python -m edge_lab.main walkforward \
    --strategy mean_revert \
    --symbols SPY,QQQ \
    --start-date 2018-01-01 \
    --end-date 2023-12-31 \
    --train-days 756 \
    --test-days 252 \
    --step-days 252
```

#### 3. Download Market Data

```bash
# Download data for multiple symbols
python -m edge_lab.main download-data \
    --symbols AAPL,MSFT,GOOGL,AMZN \
    --start-date 2020-01-01 \
    --end-date 2023-12-31 \
    --timeframe D
```

## 🆕 **Interactive Dashboard Features**

The new Streamlit dashboard provides an intuitive way to interact with the backtesting framework:

### **Dashboard Capabilities:**
- **Stock Selection**: Choose from 24+ popular stocks (AAPL, MSFT, GOOGL, AMZN, TSLA, etc.)
- **Strategy Configuration**: Visual parameter tuning for all three strategies
- **Real-time Data**: Live market data download using yfinance with automatic CSV persistence
- **Interactive Results**: Beautiful charts and performance metrics
- **Parameter Optimization**: Easy adjustment of strategy parameters
- **Performance Analysis**: Comprehensive backtest results with visualizations
- **🆕 Data Management**: View, monitor, and delete downloaded data files
- **🆕 Storage Monitoring**: Track file sizes and storage usage
- **🆕 Clean Workspace**: One-click deletion of all cached data files

### **Available Strategies in Dashboard:**

#### 1. **Trend Breakout Strategy**
- **Description**: Identifies and trades breakouts from established trends using ATR-based stops and targets
- **Key Parameters**: 
  - `lookback`: Period for trend identification
  - `atr_mult`: ATR multiplier for stop loss
  - `trail_mult`: ATR multiplier for trailing stop
  - `risk_pct`: Risk per trade percentage
  - `target_mult`: Target multiplier for take profit

#### 2. **Mean Reversion Strategy**
- **Description**: Trades mean reversion opportunities using Bollinger Bands and RSI
- **Key Parameters**:
  - `bb_period`: Bollinger Bands period
  - `bb_std`: Bollinger Bands standard deviation
  - `rsi_period`: RSI period
  - `rsi_oversold`: RSI oversold threshold
  - `rsi_overbought`: RSI overbought threshold

#### 3. **Carry Filter Strategy**
- **Description**: Carry trade strategy with momentum and volatility filters
- **Key Parameters**:
  - `sma_period`: Simple Moving Average period
  - `atr_period`: ATR period for volatility
  - `carry_threshold`: Carry trade threshold
  - `momentum_lookback`: Momentum calculation period

### **Dashboard Results Display:**
- **Performance Metrics**: Total return, final value, number of trades, win rate
- **Risk Metrics**: Profit factor, maximum drawdown
- **Interactive Charts**: Portfolio performance vs stock price comparison
- **Trade Details**: Summary of executed trades
- **Strategy Information**: Parameter descriptions and usage guidance
- **🆕 Data Overview**: File management section with storage usage and cleanup options

## Configuration

The framework uses a YAML configuration file (`edge_lab/config.yaml`) for default settings:

```yaml
# Data settings
data:
  cache_dir: "data"
  default_timeframe: "D"
  default_start: "2010-01-01"
  default_end: "2025-01-01"

# Risk management
risk:
  per_trade_risk: 0.005  # 0.5% per trade
  max_open_risk: 0.02   # 2% max open risk
  daily_loss_limit: 0.01 # 1% daily loss limit
  weekly_loss_limit: 0.03 # 3% weekly loss limit

# Broker settings
broker:
  commission: 0.0005  # 0.05%
  slippage: 0.0001    # 0.01%
  initial_cash: 100000
```

## Available Strategies

### 1. Trend Breakout Strategy
- **Description**: Trend-following strategy that enters on breakouts
- **Parameters**: `lookback`, `atr_period`, `risk_pct`
- **Use Case**: Trending markets, momentum trading

### 2. Mean Reversion Strategy
- **Description**: Mean reversion strategy using Bollinger Bands
- **Parameters**: `bb_period`, `bb_std`, `risk_pct`
- **Use Case**: Range-bound markets, contrarian trading

### 3. Carry Filter Strategy
- **Description**: Carry trade strategy with volatility filtering
- **Parameters**: `vol_period`, `vol_threshold`, `risk_pct`
- **Use Case**: Interest rate differentials, volatility regimes

## Risk Management

The framework includes comprehensive risk management features:

- **Position Sizing**: Kelly criterion and fixed risk percentage
- **Risk Gates**: Portfolio-level risk controls
- **Stop Losses**: Automatic stop loss management
- **Position Limits**: Maximum position size controls

## Performance Metrics

The framework calculates comprehensive performance metrics:

- **Returns**: Total return, annualized return, rolling returns
- **Risk**: Volatility, maximum drawdown, VaR, CVaR
- **Ratios**: Sharpe ratio, Sortino ratio, Calmar ratio, Treynor ratio
- **Trades**: Win rate, profit factor, average trade, consecutive wins/losses

## Output and Reporting

Each backtest generates:

- **Configuration**: YAML file with backtest parameters
- **Statistics**: JSON file with performance metrics
- **Trades**: CSV file with detailed trade information
- **Charts**: PNG files with performance visualizations
- **Logs**: Detailed execution logs

## Project Structure

```
Backtest/
├── dashboard.py              # 🆕 Interactive Streamlit dashboard
├── requirements.txt          # Python dependencies
├── README.md                # This file
├── edge_lab/                # Core backtesting framework
│   ├── __init__.py          # Package initialization
│   ├── config.yaml          # Configuration file
│   ├── main.py              # CLI interface
│   ├── engines/             # Backtesting engines
│   │   ├── backtest.py      # Single backtest engine
│   │   └── walkforward.py   # Walk-forward analysis engine
│   ├── strategies/          # Trading strategies
│   │   ├── trend_breakout.py # Trend following strategy
│   │   ├── mean_revert.py   # Mean reversion strategy
│   │   └── carry_filter.py  # Carry trade strategy
│   ├── risk/                # Risk management
│   │   ├── gate.py          # Risk gates and controls
│   │   └── sizing.py        # Position sizing
│   ├── reporting/           # Reporting and visualization
│   │   ├── metrics.py       # Performance metrics
│   │   └── plots.py         # Chart generation
│   └── utils/               # Utilities
│       ├── data.py          # Data management
│       └── timeframes.py    # Timeframe utilities
├── examples/                 # Example scripts
│   └── simple_backtest.py   # Basic backtest example
├── tests/                    # Test suite
│   └── test_backtest.py     # Backtest tests
├── runs/                     # Backtest results storage
└── data/                     # Market data cache
    ├── AAPL_D.csv           # Apple daily data
    └── MSFT_D.csv           # Microsoft daily data
```

## 🆕 **Dashboard Usage Examples**

### **Quick Strategy Testing:**
1. **Launch Dashboard**: `streamlit run dashboard.py`
2. **Select Stock**: Choose from popular stocks like AAPL, MSFT, GOOGL
3. **Set Date Range**: Pick your backtest period (default: last 365 days)
4. **Choose Strategy**: Pick from Trend Breakout, Mean Reversion, or Carry Filter
5. **Configure Parameters**: Adjust strategy-specific parameters
6. **Run Backtest**: Click "Run Backtest" and view results
7. **Analyze Results**: Review performance metrics, charts, and trade details
8. **🆕 Manage Data**: Monitor downloaded files and clean up storage when needed

### **Parameter Optimization:**
- Use the sidebar to adjust strategy parameters
- Run multiple backtests with different settings
- Compare results to find optimal parameters
- Export results for further analysis

## Examples

### Python API Usage

```python
from edge_lab.engines.backtest import BacktestEngine, BacktestConfig

# Create configuration
config = BacktestConfig(
    strategy='trend_breakout',
    symbols=['AAPL', 'MSFT'],
    start_date='2020-01-01',
    end_date='2023-12-31',
    risk_pct=0.01,
    initial_cash=100000
)

# Run backtest
engine = BacktestEngine(config)
results = engine.run()
```

### 🆕 **Dashboard Integration**

The dashboard seamlessly integrates with the existing framework:

```python
# Dashboard automatically imports and uses:
from edge_lab.strategies.trend_breakout import TrendBreakout
from edge_lab.strategies.mean_revert import MeanRevert
from edge_lab.strategies.carry_filter import CarryFilter

# And runs backtests using:
import backtrader as bt
```

### Strategy Development

To create a new strategy:

1. Inherit from `bt.Strategy`
2. Implement the required methods (`__init__`, `next`)
3. Add the strategy to the strategy map in `BacktestEngine`
4. Test with the framework
5. **🆕 Add to dashboard**: Update `get_strategy_info()` function

## Testing

Run the test suite:

```bash
pytest tests/
```

## 🆕 **Dashboard Dependencies**

The dashboard requires these additional packages (included in requirements.txt):

- **streamlit**: Web application framework
- **plotly**: Interactive charting library
- **yfinance**: Yahoo Finance data integration
- **pandas**: Data manipulation
- **numpy**: Numerical computing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. **🆕 Update dashboard**: If adding new strategies, update the dashboard
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Troubleshooting

### **Common Issues and Solutions:**

#### **"unhashable type: 'BuyOrder'" Error**
- **Status**: ✅ **FIXED** in v1.2.0
- **Cause**: Strategies were using order objects as dictionary keys
- **Solution**: Updated to use `order.ref` (integer) as dictionary keys
- **Affected Strategies**: TrendBreakout, CarryFilter (MeanRevert was already correct)

#### **Data Files Not Persisting**
- **Solution**: Data is now automatically saved to `data/` directory as CSV files
- **File Format**: `{SYMBOL}_D.csv` (e.g., `AAPL_D.csv`)
- **Management**: Use the dashboard's "Data Management" section to monitor and clean up files

#### **Dashboard Not Starting**
- **Check Dependencies**: Run `pip install -r requirements.txt`
- **Verify Installation**: Ensure streamlit, plotly, yfinance are installed
- **Port Issues**: Try `streamlit run dashboard.py --server.port 8502` if 8501 is busy

#### **Strategy Import Errors**
- **Path Issues**: Ensure you're running from the project root directory
- **Missing Files**: Verify all strategy files exist in `edge_lab/strategies/`
- **Python Path**: The dashboard automatically adds the project to sys.path

## Support

For questions and support:
- Create an issue on GitHub
- Check the documentation
- Review the examples
- **🆕 Use the interactive dashboard for quick testing**
- **🆕 Check the troubleshooting section above**

## 🔧 **Recent Bug Fixes & Improvements**

### **v1.2.0 - Latest Updates**

#### **🐛 Critical Bug Fixes:**
- **Fixed Order Reference Error**: Resolved "unhashable type: 'BuyOrder'" error in TrendBreakout and CarryFilter strategies
- **Corrected Dictionary Key Usage**: Updated strategies to use `order.ref` instead of order objects as dictionary keys
- **Improved Strategy Stability**: All three strategies now use consistent order tracking patterns

#### **🆕 New Dashboard Features:**
- **Data Management Panel**: Added sidebar section to monitor downloaded data files
- **Storage Usage Tracking**: Display file count, sizes, and modification dates
- **One-Click Data Cleanup**: "Delete All Data" button with confirmation dialog
- **Automatic Data Persistence**: Downloaded data is automatically saved as CSV files
- **Smart File Organization**: Files saved with `{SYMBOL}_D.csv` naming convention

#### **🎯 Enhanced User Experience:**
- **Two-Step Confirmation**: Prevents accidental data deletion
- **Real-time Storage Monitoring**: Live updates of storage usage
- **File Details Display**: View individual file information in expandable sections
- **Session State Management**: Improved button interaction flow

#### **🔧 Technical Improvements:**
- **Order Tracking Consistency**: Unified approach across all strategies using order references
- **Error Handling**: Better exception handling in data management functions
- **Code Maintainability**: Cleaner separation between order objects and tracking dictionaries

## Roadmap

- [x] **🆕 Interactive web dashboard** ✅
- [x] **🆕 Real-time data integration** ✅
- [x] **🆕 Strategy parameter tuning interface** ✅
- [x] **🆕 Data management system** ✅
- [x] **🆕 Order reference bug fixes** ✅
- [ ] Additional strategies (pairs trading, statistical arbitrage)
- [ ] Machine learning integration
- [ ] Real-time trading capabilities
- [ ] Portfolio optimization
- [ ] Multi-asset backtesting
- [ ] Cloud deployment support
- [ ] **🆕 Dashboard enhancements**: More charts, strategy comparison, portfolio backtesting

## Acknowledgments

- Built on [Backtrader](https://www.backtrader.com/)
- Data provided by [Yahoo Finance](https://finance.yahoo.com/)
- **🆕 Web interface powered by [Streamlit](https://streamlit.io/)**
- **🆕 Charts created with [Plotly](https://plotly.com/)**
- Inspired by quantitative trading research and best practices

---

## 🚀 **Getting Started with the Dashboard**

The easiest way to get started with Edge Lab is through the interactive dashboard:

1. **Install Dependencies**: `pip install -r requirements.txt`
2. **Launch Dashboard**: `streamlit run dashboard.py`
3. **Open Browser**: Navigate to `http://localhost:8501`
4. **Start Testing**: Select a stock, strategy, and run your first backtest!
5. **🆕 Manage Data**: Use the sidebar to monitor and clean up downloaded data files

The dashboard provides an intuitive interface for exploring different strategies and parameters without needing to write code. **With the latest bug fixes, all strategies work reliably!** Perfect for both beginners and experienced traders!
