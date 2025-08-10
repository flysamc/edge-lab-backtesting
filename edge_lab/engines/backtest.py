"""
Backtesting engine for Edge Lab
"""

import backtrader as bt
import pandas as pd
import numpy as np
import yaml
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pydantic import BaseModel

from ..utils.data import DataManager
from ..risk.gate import RiskGate, RiskLimits
from ..risk.sizing import PositionSize
from ..reporting.metrics import calculate_metrics
from ..reporting.plots import create_charts

logger = logging.getLogger(__name__)

class BacktestConfig(BaseModel):
    """Backtest configuration"""
    strategy: str
    symbols: List[str]
    timeframe: str = "D"
    start_date: str
    end_date: str
    params: Dict[str, Any] = {}
    commission: float = 0.0005
    slippage: float = 0.0001
    risk_pct: float = 0.005
    initial_cash: float = 100000
    seed: Optional[int] = None

class BacktestEngine:
    """Backtesting engine with risk management"""
    
    def __init__(self, config: BacktestConfig, output_dir: str = "runs"):
        self.config = config
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create timestamped run directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = self.output_dir / timestamp
        self.run_dir.mkdir(exist_ok=True)
        
        # Initialize components
        self.data_manager = DataManager()
        self.risk_gate = RiskGate(
            limits=RiskLimits(
                per_trade_risk=config.risk_pct,
                max_open_risk=0.02,
                daily_loss_limit=0.01,
                weekly_loss_limit=0.03
            ),
            initial_equity=config.initial_cash
        )
        
        # Set random seed if provided
        if config.seed is not None:
            np.random.seed(config.seed)
            import random
            random.seed(config.seed)
        
        logger.info(f"Backtest engine initialized. Run directory: {self.run_dir}")
    
    def run(self) -> Dict[str, Any]:
        """
        Run the backtest
        
        Returns:
            Dictionary with backtest results
        """
        logger.info("Starting backtest...")
        
        # Download data
        data_dict = self.data_manager.get_data(
            symbols=self.config.symbols,
            start_date=self.config.start_date,
            end_date=self.config.end_date,
            timeframe=self.config.timeframe
        )
        
        if not data_dict:
            raise ValueError("No data available for backtest")
        
        # Create Cerebro engine
        cerebro = bt.Cerebro()
        
        # Add data feeds
        for symbol, data in data_dict.items():
            # Validate data
            if not self.data_manager.validate_data(data):
                logger.warning(f"Data validation failed for {symbol}")
                continue
            
            # Create Backtrader data feed
            bt_data = self._create_data_feed(data, symbol)
            cerebro.adddata(bt_data, name=symbol)
        
        # Add strategy with risk gate parameter
        strategy_class = self._get_strategy_class()
        strategy_params = self.config.params.copy()
        strategy_params['risk_gate'] = self.risk_gate
        
        cerebro.addstrategy(
            strategy_class,
            **strategy_params
        )
        
        # Set broker parameters
        cerebro.broker.setcash(self.config.initial_cash)
        cerebro.broker.setcommission(commission=self.config.commission)
        
        # Add slippage - commented out due to Backtrader compatibility issues
        # if self.config.slippage > 0:
        #     cerebro.broker.addslippage(bt.slippage.FixedSlippage(self.config.slippage))
        
        # Add analyzers
        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        
        # Run backtest
        logger.info("Running backtest...")
        results = cerebro.run()
        
        # Extract results
        strategy = results[0]
        
        # Get final portfolio value
        final_value = cerebro.broker.getvalue()
        
        # Get analyzer results
        sharpe = strategy.analyzers.sharpe.get_analysis()
        drawdown = strategy.analyzers.drawdown.get_analysis()
        returns = strategy.analyzers.returns.get_analysis()
        trades = strategy.analyzers.trades.get_analysis()
        
        # Calculate metrics
        metrics = calculate_metrics(
            initial_value=self.config.initial_cash,
            final_value=final_value,
            returns=returns,
            drawdown=drawdown,
            trades=trades
        )
        
        # Save results
        self._save_results(metrics, strategy)
        
        # Create charts
        if hasattr(strategy, 'datas') and strategy.datas:
            self._create_charts(strategy)
        
        # Print summary
        self._print_summary(metrics)
        
        return {
            'metrics': metrics,
            'strategy': strategy,
            'run_dir': str(self.run_dir)
        }
    
    def _create_data_feed(self, data: pd.DataFrame, symbol: str) -> bt.feeds.PandasData:
        """Create Backtrader data feed from pandas DataFrame"""
        # Ensure datetime index
        if not isinstance(data.index, pd.DatetimeIndex):
            data.index = pd.to_datetime(data.index)
        
        # Create data feed
        bt_data = bt.feeds.PandasData(
            dataname=data,
            datetime=None,  # Use index
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1,
            name=symbol
        )
        
        return bt_data
    
    def _get_strategy_class(self):
        """Get strategy class by name"""
        from edge_lab.strategies import TrendBreakout, MeanRevert, CarryFilter
        
        strategy_map = {
            'trend_breakout': TrendBreakout,
            'mean_revert': MeanRevert,
            'carry_filter': CarryFilter
        }
        
        if self.config.strategy not in strategy_map:
            raise ValueError(f"Unknown strategy: {self.config.strategy}")
        
        return strategy_map[self.config.strategy]
    
    def _save_results(self, metrics: Dict[str, Any], strategy) -> None:
        """Save backtest results"""
        # Save config
        config_data = {
            'strategy': self.config.strategy,
            'symbols': self.config.symbols,
            'timeframe': self.config.timeframe,
            'start_date': self.config.start_date,
            'end_date': self.config.end_date,
            'params': self.config.params,
            'commission': self.config.commission,
            'slippage': self.config.slippage,
            'risk_pct': self.config.risk_pct,
            'initial_cash': self.config.initial_cash,
            'seed': self.config.seed
        }
        
        with open(self.run_dir / 'config.yaml', 'w') as f:
            yaml.dump(config_data, f, default_flow_style=False)
        
        # Save metrics
        with open(self.run_dir / 'stats.json', 'w') as f:
            json.dump(metrics, f, indent=2, default=str)
        
        # Save trades if available
        if hasattr(strategy, 'risk_gate') and strategy.risk_gate:
            trades_data = []
            for trade in strategy.risk_gate.all_trades:
                trade_dict = {
                    'symbol': trade.symbol,
                    'entry_time': trade.entry_time.isoformat() if trade.entry_time else None,
                    'entry_price': trade.entry_price,
                    'stop_price': trade.stop_price,
                    'shares': trade.shares,
                    'risk_amount': trade.risk_amount,
                    'exit_time': trade.exit_time.isoformat() if trade.exit_time else None,
                    'exit_price': trade.exit_price,
                    'pnl': trade.pnl,
                    'exit_reason': trade.exit_reason
                }
                trades_data.append(trade_dict)
            
            if trades_data:
                trades_df = pd.DataFrame(trades_data)
                trades_df.to_csv(self.run_dir / 'trades.csv', index=False)
        
        logger.info(f"Results saved to {self.run_dir}")
    
    def _create_charts(self, strategy) -> None:
        """Create and save charts"""
        try:
            # Create charts in the run directory
            create_charts(strategy, str(self.run_dir))
            logger.info("Charts created and saved")
        except Exception as e:
            logger.error(f"Failed to create charts: {e}")
    
    def _print_summary(self, metrics: Dict[str, Any]) -> None:
        """Print backtest summary"""
        print("\n" + "="*60)
        print("BACKTEST SUMMARY")
        print("="*60)
        print(f"Strategy: {self.config.strategy}")
        print(f"Symbols: {', '.join(self.config.symbols)}")
        print(f"Period: {self.config.start_date} to {self.config.end_date}")
        print(f"Initial Capital: ${self.config.initial_cash:,.2f}")
        print(f"Final Capital: ${metrics['portfolio']['final_value']:,.2f}")
        print(f"Total Return: {metrics['returns']['total_return_pct']:.2f}%")
        print(f"Annualized Return: {metrics['returns']['annual_return_pct']:.2f}%")
        print(f"Max Drawdown: {metrics['risk']['max_drawdown_pct']:.2f}%")
        print(f"Sharpe Ratio: {metrics['ratios']['sharpe_ratio']:.2f}")
        print(f"Calmar Ratio: {metrics['ratios']['calmar_ratio']:.2f}")
        print(f"Total Trades: {metrics['trades']['total_trades']}")
        print(f"Win Rate: {metrics['trades']['win_rate_pct']:.2f}%")
        print(f"Profit Factor: {metrics['trades']['profit_factor']:.2f}")
        print(f"Expected Value: {metrics['trades']['expected_value']:.2f}")
        print("="*60)
        print(f"Results saved to: {self.run_dir}")
        print("="*60)
