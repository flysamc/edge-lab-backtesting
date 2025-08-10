"""
Carry with Trend Filter Strategy

Entry: Long higher-yield vs lower-yield if price > SMA200
Exit: When trend filter reverses
"""

import backtrader as bt
import numpy as np
from typing import Dict, Any
from ..risk.sizing import position_size

class CarryFilter(bt.Strategy):
    """
    Carry with Trend Filter Strategy
    
    Parameters:
        sma_period: SMA period for trend filter
        carry_spread: Carry spread (placeholder parameter)
        risk_pct: Risk percentage per trade
        stop_mult: Stop loss multiplier (ATR-based)
        target_mult: Target multiplier (ATR-based)
    """
    
    params = (
        ('sma_period', 200),
        ('carry_spread', 0.02),  # Placeholder: 2% carry advantage
        ('risk_pct', 0.005),
        ('stop_mult', 2.0),
        ('target_mult', 3.0),
    )
    
    def __init__(self):
        # Indicators
        self.sma = bt.indicators.SimpleMovingAverage(self.data.close, period=self.params.sma_period)
        self.atr = bt.indicators.ATR(self.data, period=14)
        
        # Track positions and orders
        self.orders = {}
        
        # Risk management
        self.risk_gate = None  # Will be set by engine
        
        # Carry logic state
        self.carry_direction = 0  # 1 for long carry, -1 for short carry, 0 for flat
        
    def log(self, txt: str, dt=None):
        """Logging function"""
        dt = dt or self.datas[0].datetime.date(0)
        print(f'{dt.isoformat()}, {txt}')
    
    def next(self):
        """Main strategy logic - called for each bar"""
        # Skip if not enough data
        if len(self.data) < self.params.sma_period:
            return
        
        # Get current data
        current_close = self.data.close[0]
        current_atr = self.atr[0]
        current_sma = self.sma[0]
        
        # Check if we can trade (risk gate)
        if self.risk_gate:
            allowed, reason = self.risk_gate.allow_new_trade(self.data.datetime.datetime(0))
            if not allowed:
                return
        
        # Trend filter: price > SMA200
        trend_bullish = current_close > current_sma
        
        # Carry logic (simplified - in real implementation, you'd fetch actual rates)
        # For now, we'll use the carry_spread parameter to determine direction
        if trend_bullish and self.params.carry_spread > 0:
            # Long carry position
            new_carry_direction = 1
        elif not trend_bullish and self.params.carry_spread < 0:
            # Short carry position
            new_carry_direction = -1
        else:
            # Flat
            new_carry_direction = 0
        
        # Check if we need to change position
        if new_carry_direction != self.carry_direction:
            # Close existing position if any
            if self.getposition().size != 0:
                if self.getposition().size > 0:
                    # Close long position
                    self.close()
                    self.log('Closing long position due to trend change')
                else:
                    # Close short position
                    self.close()
                    self.log('Closing short position due to trend change')
                
                # Clean up orders
                self.orders.clear()
            
            # Update carry direction
            self.carry_direction = new_carry_direction
            
            # Open new position if carry direction changed
            if self.carry_direction != 0:
                if self.carry_direction == 1:
                    # Long carry position
                    entry_price = current_close
                    stop_price = entry_price - (self.params.stop_mult * current_atr)
                    target_price = entry_price + (self.params.target_mult * current_atr)
                    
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
                            self.log(f"Risk gate blocked long carry entry: {reason}")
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
                            'type': 'long_carry',
                            'stop': stop_order,
                            'target': target_order,
                            'entry_price': entry_price,
                            'stop_price': stop_price,
                            'target_price': target_price,
                            'shares': position.shares,
                            'risk_amount': position.risk_amount
                        }
                        
                        self.log(f'LONG CARRY CREATE, {entry_price:.2f}, Stop: {stop_price:.2f}, Target: {target_price:.2f}, Shares: {position.shares}')
                
                elif self.carry_direction == -1:
                    # Short carry position
                    entry_price = current_close
                    stop_price = entry_price + (self.params.stop_mult * current_atr)
                    target_price = entry_price - (self.params.target_mult * current_atr)
                    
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
                            self.log(f"Risk gate blocked short carry entry: {reason}")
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
                            'type': 'short_carry',
                            'stop': stop_order,
                            'target': target_order,
                            'entry_price': entry_price,
                            'stop_price': stop_price,
                            'target_price': target_price,
                            'shares': -position.shares,  # Negative for short
                            'risk_amount': position.risk_amount
                        }
                        
                        self.log(f'SHORT CARRY CREATE, {entry_price:.2f}, Stop: {stop_price:.2f}, Target: {target_price:.2f}, Shares: {position.shares}')
    
    def notify_order(self, order):
        """Handle order notifications"""
        if order.status in [bt.Order.Submitted, bt.Order.Accepted]:
            return
        
        if order.status in [bt.Order.Completed]:
            if order.isbuy():
                if order.ref in self.orders and self.orders[order.ref]['type'] in ['short_carry']:
                    # This is a buy to cover (short exit)
                    self.log(f'SHORT CARRY EXIT EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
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
                    self.log(f'LONG CARRY ENTRY EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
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
                if order.ref in self.orders and self.orders[order.ref]['type'] in ['long_carry']:
                    # This is a long exit
                    self.log(f'LONG CARRY EXIT EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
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
                    self.log(f'SHORT CARRY ENTRY EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                    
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
