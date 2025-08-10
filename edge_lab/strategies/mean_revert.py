"""
Mean Reversion Strategy

Entry: Fade Bollinger Band touches when ADX < threshold
Stop: Fixed ATR-based stop
Target: Midline or fixed ATR-based target
"""

import backtrader as bt
import numpy as np
from typing import Dict, Any
from ..risk.sizing import position_size

class MeanRevert(bt.Strategy):
    """
    Mean Reversion Strategy
    
    Parameters:
        bb_period: Bollinger Bands period
        bb_dev: Bollinger Bands standard deviation
        adx_period: ADX period
        adx_max: Maximum ADX for mean reversion
        atr_period: ATR period
        stop_mult: Stop loss multiplier (ATR-based)
        target_mult: Target multiplier (ATR-based)
        risk_pct: Risk percentage per trade
    """
    
    params = (
        ('bb_period', 20),
        ('bb_dev', 2.0),
        ('adx_period', 14),
        ('adx_max', 25),
        ('atr_period', 14),
        ('stop_mult', 1.5),
        ('target_mult', 1.0),
        ('risk_pct', 0.005),
    )
    
    def __init__(self):
        # Indicators
        self.bb = bt.indicators.BollingerBands(
            self.data.close, 
            period=self.params.bb_period, 
            devfactor=self.params.bb_dev
        )
        self.adx = bt.indicators.ADX(
            self.data, 
            period=self.params.adx_period
        )
        self.atr = bt.indicators.ATR(self.data, period=self.params.atr_period)
        
        # Track positions and orders
        self.orders = {}
        
        # Risk management
        self.risk_gate = None  # Will be set by engine
        
    def log(self, txt: str, dt=None):
        """Logging function"""
        dt = dt or self.datas[0].datetime.date(0)
        print(f'{dt.isoformat()}, {txt}')
    
    def next(self):
        """Main strategy logic - called for each bar"""
        # Skip if not enough data
        if len(self.data) < max(self.params.bb_period, self.params.adx_period):
            return
        
        # Get current data
        current_close = self.data.close[0]
        current_high = self.data.high[0]
        current_low = self.data.low[0]
        current_atr = self.atr[0]
        
        # Get indicator values
        bb_upper = self.bb.lines.top[0]
        bb_lower = self.bb.lines.bot[0]
        bb_mid = self.bb.lines.mid[0]
        adx_value = self.adx[0]
        
        # Check if we can trade (risk gate)
        if self.risk_gate:
            allowed, reason = self.risk_gate.allow_new_trade(self.data.datetime.datetime(0))
            if not allowed:
                return
        
        # Entry logic - only if ADX < threshold (trending market)
        if adx_value < self.params.adx_max and not self.getposition().size:
            # Long signal: price touches lower band
            long_signal = current_low <= bb_lower
            
            # Short signal: price touches upper band
            short_signal = current_high >= bb_upper
            
            if long_signal:
                # Long entry
                entry_price = current_close
                stop_price = entry_price - (self.params.stop_mult * current_atr)
                target_price = bb_mid  # Target midline
                
                # Calculate position size
                equity = self.broker.getvalue()
                position = position_size(
                    equity=equity,
                    risk_pct=self.params.risk_pct,
                    entry_price=entry_price,
                    stop_price=stop_price
                )
                
                # Check if position is allowed by risk gate
                if self.risk_gate:
                    can_trade, reason = self.risk_gate.can_add_position(
                        self.data._name, position, self.data.datetime.datetime(0)
                    )
                    if not can_trade:
                        self.log(f"Risk gate blocked long entry: {reason}")
                        return
                
                # Place bracket order
                if position.shares > 0:
                    # Entry order (next bar)
                    entry_order = self.buy(
                        size=position.shares,
                        exectype=bt.Order.Market
                    )
                    
                    # Stop loss order
                    stop_order = self.sell(
                        size=position.shares,
                        exectype=bt.Order.Stop,
                        price=stop_price,
                        parent=entry_order
                    )
                    
                    # Target order
                    target_order = self.sell(
                        size=position.shares,
                        exectype=bt.Order.Limit,
                        price=target_price,
                        parent=entry_order
                    )
                    
                    # Store orders
                    self.orders[entry_order.ref] = {
                        'type': 'long_entry',
                        'stop': stop_order,
                        'target': target_order,
                        'entry_price': entry_price,
                        'stop_price': stop_price,
                        'target_price': target_price,
                        'shares': position.shares,
                        'risk_amount': position.risk_amount
                    }
                    
                    self.log(f'LONG CREATE, {entry_price:.2f}, Stop: {stop_price:.2f}, Target: {target_price:.2f}, Shares: {position.shares}')
            
            elif short_signal:
                # Short entry
                entry_price = current_close
                stop_price = entry_price + (self.params.stop_mult * current_atr)
                target_price = bb_mid  # Target midline
                
                # Calculate position size (for short, we need to handle differently)
                equity = self.broker.getvalue()
                position = position_size(
                    equity=equity,
                    risk_pct=self.params.risk_pct,
                    entry_price=entry_price,
                    stop_price=stop_price
                )
                
                # Check if position is allowed by risk gate
                if self.risk_gate:
                    can_trade, reason = self.risk_gate.can_add_position(
                        self.data._name, position, self.data.datetime.datetime(0)
                    )
                    if not can_trade:
                        self.log(f"Risk gate blocked short entry: {reason}")
                        return
                
                # Place bracket order for short
                if position.shares > 0:
                    # Entry order (next bar) - negative size for short
                    entry_order = self.sell(
                        size=position.shares,
                        exectype=bt.Order.Market
                    )
                    
                    # Stop loss order (buy to cover)
                    stop_order = self.buy(
                        size=position.shares,
                        exectype=bt.Order.Stop,
                        price=stop_price,
                        parent=entry_order
                    )
                    
                    # Target order (buy to cover)
                    target_order = self.buy(
                        size=position.shares,
                        exectype=bt.Order.Limit,
                        price=target_price,
                        parent=entry_order
                    )
                    
                    # Store orders
                    self.orders[entry_order.ref] = {
                        'type': 'short_entry',
                        'stop': stop_order,
                        'target': target_order,
                        'entry_price': entry_price,
                        'stop_price': stop_price,
                        'target_price': target_price,
                        'shares': -position.shares,  # Negative for short
                        'risk_amount': position.risk_amount
                    }
                    
                    self.log(f'SHORT CREATE, {entry_price:.2f}, Stop: {stop_price:.2f}, Target: {target_price:.2f}, Shares: {position.shares}')
    
    def notify_order(self, order):
        """Handle order notifications"""
        if order.status in [bt.Order.Submitted, bt.Order.Accepted]:
            return
        
        if order.status in [bt.Order.Completed]:
            if order.isbuy():
                if order.ref in self.orders and self.orders[order.ref]['type'] == 'short_entry':
                    # This is a buy to cover (short exit)
                    self.log(f'SHORT EXIT EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
                    # Register exit with risk gate
                    if self.risk_gate:
                        exit_reason = 'stop' if order == self.orders[order.ref]['stop'] else 'target'
                        self.risk_gate.register_exit(
                            symbol=self.data._name,
                            exit_time=self.data.datetime.datetime(0),
                            exit_price=order.executed.price,
                            exit_reason=exit_reason
                        )
                        
                        # Clean up orders
                        if order.ref in self.orders:
                            del self.orders[order.ref]
                else:
                    # This is a long entry
                    self.log(f'LONG ENTRY EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
                    # Register position with risk gate
                    if self.risk_gate and order.ref in self.orders:
                        order_info = self.orders[order.ref]
                        self.risk_gate.register_position(
                            symbol=self.data._name,
                            entry_time=self.data.datetime.datetime(0),
                            entry_price=order.executed.price,
                            stop_price=order_info['stop_price'],
                            shares=order_info['shares'],
                            risk_amount=order_info['risk_amount']
                        )
                        
                        # Store entry order reference
                        order_info['entry_order'] = order
                    
            elif order.issell():
                if order.ref in self.orders and self.orders[order.ref]['type'] == 'long_entry':
                    # This is a long exit
                    self.log(f'LONG EXIT EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
                    # Register exit with risk gate
                    if self.risk_gate:
                        exit_reason = 'stop' if order == self.orders[order.ref]['stop'] else 'target'
                        self.risk_gate.register_exit(
                            symbol=self.data._name,
                            exit_time=self.data.datetime.datetime(0),
                            exit_price=order.executed.price,
                            exit_reason=exit_reason
                        )
                        
                        # Clean up orders
                        if order.ref in self.orders:
                            del self.orders[order.ref]
                else:
                    # This is a short entry
                    self.log(f'SHORT ENTRY EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
                    # Register position with risk gate
                    if self.risk_gate and order.ref in self.orders:
                        order_info = self.orders[order.ref]
                        self.risk_gate.register_position(
                            symbol=self.data._name,
                            entry_time=self.data.datetime.datetime(0),
                            entry_price=order.executed.price,
                            stop_price=order_info['stop_price'],
                            shares=order_info['shares'],
                            risk_amount=order_info['risk_amount']
                        )
                        
                        # Store entry order reference
                        order_info['entry_order'] = order
        
        elif order.status in [bt.Order.Canceled, bt.Order.Margin, bt.Order.Rejected]:
            self.log(f'Order Canceled/Margin/Rejected: {order.status}')
    
    def notify_trade(self, trade):
        """Handle trade notifications"""
        if not trade.isclosed:
            return
        
        self.log(f'OPERATION PROFIT, GROSS: {trade.pnl:.2f}, NET: {trade.pnlcomm:.2f}')
    
    def stop(self):
        """Called when strategy stops"""
        self.log(f'Final Portfolio Value: {self.broker.getvalue():.2f}')
        
        # Log final risk summary
        if self.risk_gate:
            risk_summary = self.risk_gate.get_risk_summary()
            self.log(f'Final Risk Summary: {risk_summary}')
