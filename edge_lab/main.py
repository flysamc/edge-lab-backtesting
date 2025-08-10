"""
Edge Lab - Main CLI interface for backtesting
"""

import click
import yaml
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime, timedelta

from .engines.backtest import BacktestEngine, BacktestConfig
from .engines.walkforward import WalkForwardEngine, WalkForwardConfig
from .utils.data import DataManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        raise

def validate_config(config: Dict[str, Any]) -> bool:
    """Validate configuration parameters"""
    required_sections = ['data', 'risk', 'broker']
    
    for section in required_sections:
        if section not in config:
            logger.error(f"Missing required section: {section}")
            return False
    
    # Validate data section
    if 'default_timeframe' not in config['data']:
        logger.error("Missing default_timeframe in data section")
        return False
    
    # Validate risk section
    risk_params = ['per_trade_risk', 'max_open_risk', 'daily_loss_limit']
    for param in risk_params:
        if param not in config['risk']:
            logger.error(f"Missing {param} in risk section")
            return False
    
    # Validate broker section
    broker_params = ['commission', 'slippage', 'initial_cash']
    for param in broker_params:
        if param not in config['broker']:
            logger.error(f"Missing {param} in broker section")
            return False
    
    return True

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Edge Lab - Advanced Backtesting Framework"""
    pass

@cli.command()
@click.option('--config', '-c', default='edge_lab/config.yaml', help='Configuration file path')
@click.option('--strategy', '-s', required=True, help='Strategy name to test')
@click.option('--symbols', '-sym', required=True, help='Comma-separated list of symbols')
@click.option('--start-date', '-start', required=True, help='Start date (YYYY-MM-DD)')
@click.option('--end-date', '-end', required=True, help='End date (YYYY-MM-DD)')
@click.option('--timeframe', '-tf', default='D', help='Timeframe (D, H, M)')
@click.option('--risk-pct', '-r', default=0.005, help='Risk per trade (0.005 = 0.5%)')
@click.option('--initial-cash', '-cash', default=100000, help='Initial capital')
@click.option('--output-dir', '-o', default='runs', help='Output directory')
@click.option('--seed', default=None, type=int, help='Random seed for reproducibility')
@click.option('--params', '-p', help='Strategy parameters as JSON string')
def backtest(config, strategy, symbols, start_date, end_date, timeframe, 
             risk_pct, initial_cash, output_dir, seed, params):
    """Run a single backtest"""
    try:
        # Load configuration
        config_data = load_config(config)
        if not validate_config(config_data):
            return
        
        # Parse symbols
        symbol_list = [s.strip() for s in symbols.split(',')]
        
        # Parse strategy parameters
        strategy_params = {}
        if params:
            import json
            strategy_params = json.loads(params)
        
        # Create backtest configuration
        backtest_config = BacktestConfig(
            strategy=strategy,
            symbols=symbol_list,
            timeframe=timeframe,
            start_date=start_date,
            end_date=end_date,
            params=strategy_params,
            commission=config_data['broker']['commission'],
            slippage=config_data['broker']['slippage'],
            risk_pct=risk_pct,
            initial_cash=initial_cash,
            seed=seed
        )
        
        # Run backtest
        engine = BacktestEngine(backtest_config, output_dir)
        results = engine.run()
        
        click.echo(f"Backtest completed successfully!")
        click.echo(f"Results saved to: {results['run_dir']}")
        
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        click.echo(f"Error: {e}")

@cli.command()
@click.option('--config', '-c', default='edge_lab/config.yaml', help='Configuration file path')
@click.option('--strategy', '-s', required=True, help='Strategy name to test')
@click.option('--symbols', '-sym', required=True, help='Comma-separated list of symbols')
@click.option('--start-date', '-start', required=True, help='Start date (YYYY-MM-DD)')
@click.option('--end-date', '-end', required=True, help='End date (YYYY-MM-DD)')
@click.option('--timeframe', '-tf', default='D', help='Timeframe (D, H, M)')
@click.option('--train-days', default=756, help='Training period in days')
@click.option('--test-days', default=252, help='Testing period in days')
@click.option('--step-days', default=252, help='Step size in days')
@click.option('--risk-pct', '-r', default=0.005, help='Risk per trade (0.005 = 0.5%)')
@click.option('--initial-cash', '-cash', default=100000, help='Initial capital')
@click.option('--output-dir', '-o', default='runs', help='Output directory')
@click.option('--seed', default=None, type=int, help='Random seed for reproducibility')
@click.option('--params', '-p', help='Strategy parameters as JSON string')
def walkforward(config, strategy, symbols, start_date, end_date, timeframe,
                train_days, test_days, step_days, risk_pct, initial_cash, 
                output_dir, seed, params):
    """Run walk-forward analysis"""
    try:
        # Load configuration
        config_data = load_config(config)
        if not validate_config(config_data):
            return
        
        # Parse symbols
        symbol_list = [s.strip() for s in symbols.split(',')]
        
        # Parse strategy parameters
        strategy_params = {}
        if params:
            import json
            strategy_params = json.loads(params)
        
        # Create walk-forward configuration
        wf_config = WalkForwardConfig(
            strategy=strategy,
            symbols=symbol_list,
            timeframe=timeframe,
            start_date=start_date,
            end_date=end_date,
            train_days=train_days,
            test_days=test_days,
            step_days=step_days,
            params=strategy_params,
            commission=config_data['broker']['commission'],
            slippage=config_data['broker']['slippage'],
            risk_pct=risk_pct,
            initial_cash=initial_cash,
            seed=seed
        )
        
        # Run walk-forward analysis
        engine = WalkForwardEngine(wf_config, output_dir)
        results = engine.run()
        
        click.echo(f"Walk-forward analysis completed successfully!")
        click.echo(f"Results saved to: {results['run_dir']}")
        
    except Exception as e:
        logger.error(f"Walk-forward analysis failed: {e}")
        click.echo(f"Error: {e}")

@cli.command()
@click.option('--symbols', '-sym', required=True, help='Comma-separated list of symbols')
@click.option('--start-date', '-start', required=True, help='Start date (YYYY-MM-DD)')
@click.option('--end-date', '-end', required=True, help='End date (YYYY-MM-DD)')
@click.option('--timeframe', '-tf', default='D', help='Timeframe (D, H, M)')
@click.option('--output-dir', '-o', default='data', help='Output directory')
def download_data(symbols, start_date, end_date, timeframe, output_dir):
    """Download market data"""
    try:
        # Parse symbols
        symbol_list = [s.strip() for s in symbols.split(',')]
        
        # Download data
        data_manager = DataManager()
        data_dict = data_manager.get_data(
            symbols=symbol_list,
            start_date=start_date,
            end_date=end_date,
            timeframe=timeframe
        )
        
        if data_dict:
            click.echo(f"Downloaded data for {len(data_dict)} symbols")
            for symbol, data in data_dict.items():
                click.echo(f"  {symbol}: {len(data)} bars")
        else:
            click.echo("No data downloaded")
            
    except Exception as e:
        logger.error(f"Data download failed: {e}")
        click.echo(f"Error: {e}")

@cli.command()
@click.option('--config', '-c', default='edge_lab/config.yaml', help='Configuration file path')
def validate(config):
    """Validate configuration file"""
    try:
        config_data = load_config(config)
        if validate_config(config_data):
            click.echo("Configuration is valid!")
            click.echo(f"Loaded config from: {config}")
        else:
            click.echo("Configuration validation failed!")
    except Exception as e:
        click.echo(f"Error: {e}")

@cli.command()
def list_strategies():
    """List available strategies"""
    strategies = [
        'trend_breakout - Trend following with breakout entry',
        'mean_revert - Mean reversion strategy',
        'carry_filter - Carry trade with filtering'
    ]
    
    click.echo("Available strategies:")
    for strategy in strategies:
        click.echo(f"  {strategy}")

if __name__ == '__main__':
    cli()
