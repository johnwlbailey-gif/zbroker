

import tkinter as tk
from datetime import datetime

class ZBrokerMonitor(tk.Toplevel):
    def __init__(self, root, engine, get_live_price_fn):
        super().__init__(root)
        self.title("ZBroker Monitor")
        self.geometry("420x520")
        self.configure(bg="#121212")

        self.engine = engine
        self.get_live_price = get_live_price_fn
        self.labels = {}

        self.build_ui()
        self.update_loop()

    def build_ui(self):
        def section(title):
            tk.Label(self, text=title, fg="#03dac6", bg="#121212",
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=15, pady=(20,5))

        def row(label):
            frame = tk.Frame(self, bg="#121212")
            frame.pack(fill=tk.X, padx=15, pady=2)
            tk.Label(frame, text=label, fg="#b0b0b0", bg="#121212").pack(side=tk.LEFT)
            value = tk.Label(frame, text="N/A", fg="white", bg="#121212")
            value.pack(side=tk.RIGHT)
            self.labels[label] = value

        # sections
        for sec, fields in [
            ("Strategy Parameters", ["Lookback N","Trade Fraction T","Z Buy Threshold","Z Sell Threshold"]),
            ("Live Statistics", ["Live Price","Rolling Mean","Rolling Std","Z-Score"]),
            ("Position State", ["Cash","Position Qty","Portfolio Value"]),
            ("Decision Logic", ["Next Action","Trigger Condition","Last Signal"]),
            ("System", ["Last Update"])
        ]:
            section(sec)
            for f in fields:
                row(f)

    def update_loop(self):
        price = self.get_live_price()
        now = datetime.utcnow().strftime("%H:%M:%S")

        mean = std = z = None
        if price is not None and len(self.engine.history) >= 2:
            mean = self.engine.mean()
            std = self.engine.std()
            z = self.engine.z_score(price)

        # params
        self.labels["Lookback N"].config(text=str(self.engine.N))
        self.labels["Trade Fraction T"].config(text=str(self.engine.T))
        self.labels["Z Buy Threshold"].config(text=str(self.engine.z_buy))
        self.labels["Z Sell Threshold"].config(text=str(self.engine.z_sell))

        # stats
        self.labels["Live Price"].config(text=f"{price:.2f}" if price is not None else "N/A")
        self.labels["Rolling Mean"].config(text=f"{mean:.2f}" if mean is not None else "N/A")
        self.labels["Rolling Std"].config(text=f"{std:.2f}" if std is not None else "N/A")
        self.labels["Z-Score"].config(text=f"{z:.3f}" if z is not None else "N/A")

        # position
        self.labels["Cash"].config(text=f"{self.engine.cash:.2f}")
        self.labels["Position Qty"].config(text=f"{self.engine.position_qty:.6f}")
        self.labels["Portfolio Value"].config(text=f"{self.engine.portfolio_value(price):.2f}" if price is not None else "N/A")

        # decision
        if z is not None:
            if z <= self.engine.z_buy:
                action, trigger = "BUY", f"z <= {self.engine.z_buy}"
            elif z >= self.engine.z_sell:
                action, trigger = "SELL", f"z >= {self.engine.z_sell}"
            else:
                action, trigger = "HOLD", f"{self.engine.z_buy} < z < {self.engine.z_sell}"
        else:
            action, trigger = "WAIT", "insufficient data"

        self.labels["Next Action"].config(text=action)
        self.labels["Trigger Condition"].config(text=trigger)
        self.labels["Last Signal"].config(text=self.engine.last_signal or "N/A")
        self.labels["Last Update"].config(text=now)

        self.after(1000, self.update_loop)
