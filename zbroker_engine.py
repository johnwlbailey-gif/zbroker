from statistics import pstdev


class ZBrokerEngine:
    def __init__(self, symbol, N, T, z_buy, z_sell, start_date=None, end_date=None):
        self.symbol = symbol
        self.N = int(N)
        self.T = float(T)
        self.z_buy = float(z_buy)
        self.z_sell = float(z_sell)
        self.start_date = start_date
        self.end_date = end_date

        self.history = []
        self.last_price = None
        self.last_mean = None
        self.last_std = None
        self.last_z = None
        self.last_signal = None

        # Not used by the main app, but referenced by the monitor UI.
        self.cash = 0.0
        self.position_qty = 0.0

    def seed_history(self, hist):
        closes = []
        for item in hist or []:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                closes.append(float(item[1]))
            else:
                closes.append(float(item))

        if self.N > 0 and len(closes) > self.N:
            closes = closes[-self.N:]

        self.history = closes
        if self.history:
            self._update_stats(self.history[-1])

    def update_trade_params(self, T=None, z_buy=None, z_sell=None):
        if T is not None:
            self.T = float(T)
        if z_buy is not None:
            self.z_buy = float(z_buy)
        if z_sell is not None:
            self.z_sell = float(z_sell)

    def _window(self):
        if not self.history:
            return []
        if self.N <= 0:
            return list(self.history)
        return self.history[-self.N:]

    def mean(self):
        vals = self._window()
        if not vals:
            return None
        return sum(vals) / len(vals)

    def std(self):
        vals = self._window()
        if len(vals) < 2:
            return None
        return pstdev(vals)

    def z_score(self, price):
        if price is None:
            return None
        mean = self.mean()
        std = self.std()
        if mean is None or std in (None, 0):
            return None
        return (float(price) - mean) / std

    def _update_stats(self, price):
        self.last_mean = self.mean()
        self.last_std = self.std()
        self.last_price = float(price) if price is not None else None
        if self.last_price is None or self.last_mean is None or self.last_std in (None, 0):
            self.last_z = None
        else:
            self.last_z = (self.last_price - self.last_mean) / self.last_std

    def _append_price(self, price):
        if price is None:
            return
        self.history.append(float(price))
        if self.N > 0 and len(self.history) > self.N:
            self.history = self.history[-self.N:]

    def on_live_price(self, price):
        if price is None:
            return "HOLD"

        self._update_stats(price)

        action = "HOLD"
        if self.last_z is not None:
            if self.last_z <= self.z_buy:
                action = "BUY"
            elif self.last_z >= self.z_sell:
                action = "SELL"

        if action in ("BUY", "SELL"):
            self.last_signal = action

        self._append_price(price)
        return action

    def preview(self):
        price = self.last_price
        if price is None and self.history:
            price = self.history[-1]

        mean = self.mean()
        std = self.std()
        z = None
        if price is not None and mean is not None and std not in (None, 0):
            z = (float(price) - mean) / std

        if z is None:
            next_action = "WAIT"
            condition = "insufficient data"
        elif z <= self.z_buy:
            next_action = "BUY"
            condition = f"z <= {self.z_buy}"
        elif z >= self.z_sell:
            next_action = "SELL"
            condition = f"z >= {self.z_sell}"
        else:
            next_action = "HOLD"
            condition = f"{self.z_buy} < z < {self.z_sell}"

        buy_trigger_price = None
        sell_trigger_price = None
        if mean is not None and std not in (None, 0):
            buy_trigger_price = mean + self.z_buy * std
            sell_trigger_price = mean + self.z_sell * std

        return {
            "mean": mean,
            "std": std,
            "z": z,
            "next_action": next_action,
            "condition": condition,
            "buy_trigger_price": buy_trigger_price,
            "sell_trigger_price": sell_trigger_price,
        }

    def portfolio_value(self, price):
        if price is None:
            return self.cash
        return self.cash + (self.position_qty * float(price))
