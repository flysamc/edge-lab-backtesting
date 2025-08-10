"""
Walk-forward testing engine for Edge Lab
"""

import pandas as pd
import numpy as np
import yaml
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from itertools import product
from pydantic import BaseModel

from ..utils.data import DataManager
from ..engines.backtest import BacktestEngine, BacktestConfig
from ..reporting.metrics import calculate_metrics

logger = logging.getLogger(__name__)

class WalkForwardConfig(BaseModel):
    """Walk-forward configuration"""
    strategy: str
    symbols: List[str]
    timeframe: str = "D"
    start_date: str
    end_date: str
    train_days: int = 756  # ~3 years
    test_days: int = 252   # ~1 year
    step_days: int = 252   # 1 year step
    param_grid: Dict[str, List[Any]] = {}
    commission: float = 0.0005
    slippage: float = 0.0001
    risk_pct: float = 0.005
    initial_cash: float = 100000
    seed: Optional[int] = None

class WalkForwardResult:
    """Walk-forward result for a single window"""
    def __init__(self, train_start: str, train_end: str, test_start: str, test_end: str):
        self.train_start = train_start
        self.train_end = train_end
        self.test_start = test_start
        self.test_end = test_end
        self.train_metrics: Optional[Dict[str, Any]] = None
        self.test_metrics: Optional[Dict[str, Any]] = None
        self.best_params: Optional[Dict[str, Any]] = None
        self.best_train_sharpe: float = -np.inf

class WalkForwardEngine:
    """Walk-forward testing engine"""
    
    def __init__(self, config: WalkForwardConfig, output_dir: str = "runs"):
        self.config = config
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create timestamped run directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = self.output_dir / timestamp
        self.run_dir.mdir(exist_ok=True)
        
        # Initialize components
        self.data_manager = DataManager()
        
        # Set random seed if provided
        if config.seed is not None:
            np.random.seed(config.seed)
        
        logger.info(f"Walk-forward engine initialized. Run directory: {self.run_dir}")
    
    def run(self) -> Dict[str, Any]:
        """
        Run walk-forward analysis
        
        Returns:
            Dictionary with walk-forward results
        """
        logger.info("Starting walk-forward analysis...")
        
        # Generate parameter combinations
        param_combinations = self._generate_param_combinations()
        logger.info(f"Testing {len(param_combinations)} parameter combinations")
        
        # Generate time windows
        windows = self._generate_windows()
        logger.info(f"Generated {len(windows)} time windows")
        
        # Results storage
        results = []
        out_of_sample_curves = []
        
        # Process each window
        for i, window in enumerate(windows):
            logger.info(f"Processing window {i+1}/{len(windows)}: {window.test_start} to {window.test_end}")
            
            # Find best parameters on training data
            best_params = self._optimize_parameters(window, param_combinations)
            window.best_params = best_params
            
            # Test best parameters on out-of-sample data
            test_result = self._test_parameters(window, best_params)
            window.test_metrics = test_result
            
            # Store results
            results.append(window)
            
            # Store out-of-sample curve
            if test_result and 'equity_curve' in test_result:
                out_of_sample_curves.append(test_result['equity_curve'])
        
        # Aggregate results
        aggregated_results = self._aggregate_results(results, out_of_sample_curves)
        
        # Save results
        self._save_results(results, aggregated_results)
        
        # Print summary
        self._print_summary(aggregated_results)
        
        return {
            'windows': results,
            'aggregated': aggregated_results,
            'run_dir': str(self.run_dir)
        }
    
    def _generate_param_combinations(self) -> List[Dict[str, Any]]:
        """Generate all parameter combinations from grid"""
        if not self.config.param_grid:
            return [{}]
        
        # Get all parameter names and values
        param_names = list(self.config.param_grid.keys())
        param_values = list(self.config.param_grid.values())
        
        # Generate all combinations
        combinations = []
        for values in product(*param_values):
            combination = dict(zip(param_names, values))
            combinations.append(combination)
        
        return combinations
    
    def _generate_windows(self) -> List[WalkForwardResult]:
        """Generate time windows for walk-forward analysis"""
        start_date = pd.to_datetime(self.config.start_date)
        end_date = pd.to_datetime(self.config.end_date)
        
        windows = []
        current_start = start_date
        
        while current_start + timedelta(days=self.config.train_days + self.config.test_days) <= end_date:
            train_end = current_start + timedelta(days=self.config.train_days)
            test_end = train_end + timedelta(days=self.config.test_days)
            
            window = WalkForwardResult(
                train_start=current_start.strftime('%Y-%m-%d'),
                train_end=train_end.strftime('%Y-%m-%d'),
                test_start=train_end.strftime('%Y-%m-%d'),
                test_end=test_end.strftime('%Y-%m-%d')
            )
            windows.append(window)
            
            # Move to next window
            current_start += timedelta(days=self.config.step_days)
        
        return windows
    
    def _optimize_parameters(
        self, 
        window: WalkForwardResult, 
        param_combinations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Find best parameters on training data"""
        best_params = None
        best_sharpe = -np.inf
        
        for params in param_combinations:
            try:
                # Create backtest config for training
                train_config = BacktestConfig(
                    strategy=self.config.strategy,
                    symbols=self.config.symbols,
                    timeframe=self.config.timeframe,
                    start_date=window.train_start,
                    end_date=window.train_end,
                    params=params,
                    commission=self.config.commission,
                    slippage=self.config.slippage,
                    risk_pct=self.config.risk_pct,
                    initial_cash=self.config.initial_cash,
                    seed=self.config.seed
                )
                
                # Run training backtest
                train_engine = BacktestEngine(train_config, str(self.run_dir / 'temp'))
                train_result = train_engine.run()
                
                # Extract Sharpe ratio
                train_sharpe = train_result['metrics'].get('sharpe_ratio', -np.inf)
                
                # Update best if better
                if train_sharpe > best_sharpe:
                    best_sharpe = train_sharpe
                    best_params = params
                    window.best_train_sharpe = train_sharpe
                    window.train_metrics = train_result['metrics']
                
                logger.debug(f"Training params {params}: Sharpe = {train_sharpe:.3f}")
                
            except Exception as e:
                logger.warning(f"Failed to test params {params}: {e}")
                continue
        
        logger.info(f"Best training Sharpe: {best_sharpe:.3f} with params: {best_params}")
        return best_params
    
    def _test_parameters(
        self, 
        window: WalkForwardResult, 
        params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Test best parameters on out-of-sample data"""
        try:
            # Create backtest config for testing
            test_config = BacktestConfig(
                strategy=self.config.strategy,
                symbols=self.config.symbols,
                timeframe=self.config.timeframe,
                start_date=window.test_start,
                end_date=window.test_end,
                params=params,
                commission=self.config.commission,
                slippage=self.config.slippage,
                risk_pct=self.config.risk_pct,
                initial_cash=self.config.initial_cash,
                seed=self.config.seed
            )
            
            # Run testing backtest
            test_engine = BacktestEngine(test_config, str(self.run_dir / 'temp'))
            test_result = test_engine.run()
            
            return test_result['metrics']
            
        except Exception as e:
            logger.error(f"Failed to test parameters: {e}")
            return None
    
    def _aggregate_results(
        self, 
        results: List[WalkForwardResult], 
        out_of_sample_curves: List[pd.Series]
    ) -> Dict[str, Any]:
        """Aggregate walk-forward results"""
        # Filter out failed results
        valid_results = [r for r in results if r.test_metrics is not None]
        
        if not valid_results:
            return {}
        
        # Aggregate metrics
        aggregated = {
            'total_windows': len(valid_results),
            'successful_windows': len(valid_results),
            'failed_windows': len(results) - len(valid_results),
            'avg_train_sharpe': np.mean([r.best_train_sharpe for r in valid_results]),
            'avg_test_sharpe': np.mean([r.test_metrics.get('sharpe_ratio', 0) for r in valid_results]),
            'avg_test_return': np.mean([r.test_metrics.get('annualized_return', 0) for r in valid_results]),
            'avg_test_drawdown': np.mean([r.test_metrics.get('max_drawdown', 0) for r in valid_results]),
            'avg_test_mar': np.mean([r.test_metrics.get('mar_ratio', 0) for r in valid_results]),
            'avg_test_win_rate': np.mean([r.test_metrics.get('win_rate', 0) for r in valid_results]),
            'avg_test_profit_factor': np.mean([r.test_metrics.get('profit_factor', 0) for r in valid_results])
        }
        
        # Create out-of-sample equity curve
        if out_of_sample_curves:
            try:
                # Combine all out-of-sample curves
                combined_curve = pd.concat(out_of_sample_curves, axis=0)
                combined_curve = combined_curve.sort_index()
                
                # Calculate cumulative metrics
                initial_value = self.config.initial_cash
                final_value = combined_curve.iloc[-1] if len(combined_curve) > 0 else initial_value
                
                # Calculate returns
                returns = combined_curve.pct_change().dropna()
                
                # Calculate metrics
                total_return = (final_value - initial_value) / initial_value
                annualized_return = (1 + total_return) ** (252 / len(returns)) - 1 if len(returns) > 0 else 0
                
                # Calculate drawdown
                peak = combined_curve.expanding().max()
                drawdown = (combined_curve - peak) / peak
                max_drawdown = drawdown.min()
                
                # Calculate Sharpe ratio
                sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
                
                # Calculate MAR ratio
                mar_ratio = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0
                
                aggregated.update({
                    'oos_total_return': total_return,
                    'oos_annualized_return': annualized_return,
                    'oos_max_drawdown': max_drawdown,
                    'oos_sharpe_ratio': sharpe_ratio,
                    'oos_mar_ratio': mar_ratio,
                    'oos_equity_curve': combined_curve
                })
                
            except Exception as e:
                logger.error(f"Failed to aggregate out-of-sample curve: {e}")
        
        return aggregated
    
    def _save_results(
        self, 
        results: List[WalkForwardResult], 
        aggregated: Dict[str, Any]
    ) -> None:
        """Save walk-forward results"""
        # Save config
        config_data = {
            'strategy': self.config.strategy,
            'symbols': self.config.symbols,
            'timeframe': self.config.timeframe,
            'start_date': self.config.start_date,
            'end_date': self.config.end_date,
            'train_days': self.config.train_days,
            'test_days': self.config.test_days,
            'step_days': self.config.step_days,
            'param_grid': self.config.param_grid,
            'commission': self.config.commission,
            'slippage': self.config.slippage,
            'risk_pct': self.config.risk_pct,
            'initial_cash': self.config.initial_cash,
            'seed': self.config.seed
        }
        
        with open(self.run_dir / 'config.yaml', 'w') as f:
            yaml.dump(config_data, f, default_flow_style=False)
        
        # Save aggregated results
        with open(self.run_dir / 'aggregated_stats.json', 'w') as f:
            # Convert numpy types to Python types for JSON serialization
            json_data = {}
            for key, value in aggregated.items():
                if isinstance(value, (np.integer, np.floating)):
                    json_data[key] = float(value)
                elif isinstance(value, pd.Series):
                    json_data[key] = value.to_dict()
                else:
                    json_data[key] = value
            
            json.dump(json_data, f, indent=2, default=str)
        
        # Save individual window results
        window_results = []
        for window in results:
            window_data = {
                'train_start': window.train_start,
                'train_end': window.train_end,
                'test_start': window.test_start,
                'test_end': window.test_end,
                'best_params': window.best_params,
                'best_train_sharpe': window.best_train_sharpe,
                'train_metrics': window.train_metrics,
                'test_metrics': window.test_metrics
            }
            window_results.append(window_data)
        
        with open(self.run_dir / 'window_results.json', 'w') as f:
            json.dump(window_results, f, indent=2, default=str)
        
        # Save out-of-sample equity curve if available
        if 'oos_equity_curve' in aggregated:
            equity_curve = aggregated['oos_equity_curve']
            if isinstance(equity_curve, pd.Series):
                equity_curve.to_csv(self.run_dir / 'oos_equity_curve.csv')
        
        logger.info(f"Walk-forward results saved to {self.run_dir}")
    
    def _print_summary(self, aggregated: Dict[str, Any]) -> None:
        """Print walk-forward summary"""
        print("\n" + "="*60)
        print("WALK-FORWARD SUMMARY")
        print("="*60)
        print(f"Strategy: {self.config.strategy}")
        print(f"Symbols: {', '.join(self.config.symbols)}")
        print(f"Period: {self.config.start_date} to {self.config.end_date}")
        print(f"Training Windows: {aggregated.get('total_windows', 0)}")
        print(f"Successful Windows: {aggregated.get('successful_windows', 0)}")
        print(f"Failed Windows: {aggregated.get('failed_windows', 0)}")
        print()
        print("Training Performance:")
        print(f"  Average Sharpe: {aggregated.get('avg_train_sharpe', 0):.3f}")
        print()
        print("Out-of-Sample Performance:")
        print(f"  Average Sharpe: {aggregated.get('avg_test_sharpe', 0):.3f}")
        print(f"  Average Return: {aggregated.get('avg_test_return', 0):.2%}")
        print(f"  Average Max DD: {aggregated.get('avg_test_drawdown', 0):.2%}")
        print(f"  Average MAR: {aggregated.get('avg_test_mar', 0):.2f}")
        print(f"  Average Win Rate: {aggregated.get('avg_test_win_rate', 0):.2%}")
        print(f"  Average Profit Factor: {aggregated.get('avg_test_profit_factor', 0):.2f}")
        print()
        if 'oos_total_return' in aggregated:
            print("Combined Out-of-Sample:")
            print(f"  Total Return: {aggregated.get('oos_total_return', 0):.2%}")
            print(f"  Annualized Return: {aggregated.get('oos_annualized_return', 0):.2%}")
            print(f"  Max Drawdown: {aggregated.get('oos_max_drawdown', 0):.2%}")
            print(f"  Sharpe Ratio: {aggregated.get('oos_sharpe_ratio', 0):.2f}")
            print(f"  MAR Ratio: {aggregated.get('oos_mar_ratio', 0):.2f}")
        print("="*60)
        print(f"Results saved to: {self.run_dir}")
        print("="*60)
