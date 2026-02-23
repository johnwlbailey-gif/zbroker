import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta

from price_service import fetch_historical_close_prices

try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.dates as mdates
    HAS_MPL = True
except Exception:
    HAS_MPL = False


class StockDetailPanel(tk.Toplevel):
    def __init__(self, root, db, stock_symbol, refresh_callback, zbroker_controller=None):
        super().__init__(root)
        self.title(f"Stock Details: {stock_symbol}")
        self.geometry("980x560")
        self.db = db
        self.stock_symbol = stock_symbol
        self.refresh_callback = refresh_callback
        self.zbroker_controller = zbroker_controller
        self.chart_canvas = None
        self.chart_range_days = 180

        self.create_widgets()

    def create_widgets(self):
        investments = [inv for inv in self.db.get_all_investments() if inv[1] == self.stock_symbol]
        if not investments:
            tk.Label(self, text="No data found for this stock.").pack(pady=20)
            return

        self.left = tk.Frame(self)
        self.left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        self.right = tk.Frame(self)
        self.right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        total_quantity = sum(inv[4] for inv in investments)
        avg_price = sum(inv[3] * inv[4] for inv in investments) / total_quantity
        current_price = investments[-1][5] if investments[-1][5] else avg_price
        total_invested = avg_price * total_quantity
        total_current_value = current_price * total_quantity
        profit_loss = total_current_value - total_invested
        profit_loss_percent = (profit_loss / total_invested) * 100 if total_invested > 0 else 0

        info_text = (
            f"Stock Symbol: {self.stock_symbol}\n"
            f"Total Quantity: {total_quantity}\n"
            f"Average Buy Price: £{avg_price:.2f}\n"
            f"Current Price: £{current_price:.2f}\n"
            f"Total Invested: £{total_invested:.2f}\n"
            f"Current Value: £{total_current_value:.2f}\n"
            f"Profit/Loss: £{profit_loss:.2f} ({profit_loss_percent:.2f}%)"
        )

        tk.Label(self.left, text=info_text, justify="left").pack(padx=5, pady=(0, 10), anchor="w")

        # action buttons
        tk.Button(self.left, text="Buy More", command=self.buy_more).pack(pady=5, anchor="w")
        tk.Button(self.left, text="Sell Stock", command=self.sell_stock).pack(pady=5, anchor="w")

        # ===== ZBROKER SECTION =====
        tk.Frame(self.left, height=2, bg="#cccccc").pack(fill="x", padx=5, pady=10)

        tk.Label(self.left, text="ZBroker Mode", font=("Arial", 12, "bold")).pack(anchor="w", padx=5)

        if not self.zbroker_controller:
            tk.Label(self.left, text="zbroker controller not connected").pack(anchor="w", padx=5, pady=5)
            tk.Button(self.left, text="Close", command=self.destroy).pack(pady=10, anchor="w")
            self.build_chart_area()
            return

        cfg = self.zbroker_controller.get_config(self.stock_symbol)

        if not cfg:
            tk.Label(self.left, text="Not automated yet.").pack(anchor="w", padx=5, pady=5)
            tk.Button(self.left, text="Set Up ZBroker (Autotrade)", command=self.open_setup).pack(pady=5, anchor="w")
        else:
            (sym, start_date, end_date, N, T, z_buy, z_sell, is_live) = cfg

            status = "LIVE" if is_live else "PAUSED"
            tk.Label(self.left, text=f"Status: {status}").pack(anchor="w", padx=5)

            # lock-in display (not editable)
            tk.Label(self.left, text=f"Lookback Start: {start_date}").pack(anchor="w", padx=5)
            tk.Label(self.left, text=f"Lookback End: {end_date}").pack(anchor="w", padx=5)
            tk.Label(self.left, text=f"N (locked): {N}").pack(anchor="w", padx=5)

            # editable trade params
            form = tk.Frame(self.left)
            form.pack(fill="x", padx=5, pady=8)

            tk.Label(form, text="T").grid(row=0, column=0, sticky="w")
            self.t_entry = tk.Entry(form, width=10)
            self.t_entry.insert(0, str(T))
            self.t_entry.grid(row=0, column=1, padx=5)

            tk.Label(form, text="z_buy").grid(row=1, column=0, sticky="w")
            self.zb_entry = tk.Entry(form, width=10)
            self.zb_entry.insert(0, str(z_buy))
            self.zb_entry.grid(row=1, column=1, padx=5)

            tk.Label(form, text="z_sell").grid(row=2, column=0, sticky="w")
            self.zs_entry = tk.Entry(form, width=10)
            self.zs_entry.insert(0, str(z_sell))
            self.zs_entry.grid(row=2, column=1, padx=5)

            tk.Button(self.left, text="Apply Trade Params", command=self.apply_trade_params).pack(pady=5, anchor="w")

            if is_live:
                tk.Button(self.left, text="Pause Autotrade", command=lambda: self.set_live(False)).pack(pady=2, anchor="w")
            else:
                tk.Button(self.left, text="Resume Autotrade", command=lambda: self.set_live(True)).pack(pady=2, anchor="w")

            tk.Button(self.left, text="Reset Strategy (new dates/N)", command=self.open_setup).pack(pady=5, anchor="w")

            # next move preview
            preview = self.zbroker_controller.get_preview(self.stock_symbol)
            if preview:
                nxt = preview["next_action"]
                cond = preview["condition"]
                mean = preview["mean"]
                std = preview["std"]
                z = preview["z"]
                bt = preview["buy_trigger_price"]
                st = preview["sell_trigger_price"]

                last_z_text = f"{z:.3f}" if z is not None else "N/A"
                txt = (
                    f"\nNext Move: {nxt}\n"
                    f"Condition: {cond}\n"
                    f"Last z: {last_z_text}"
                )

                extra = []
                if mean is not None and std is not None:
                    extra.append(f"Mean: £{mean:.2f}")
                    extra.append(f"Std: £{std:.2f}")
                if bt is not None:
                    extra.append(f"Buy triggers around: £{bt:.2f}")
                if st is not None:
                    extra.append(f"Sell triggers around: £{st:.2f}")

                tk.Label(self.left, text=txt, justify="left").pack(anchor="w", padx=5, pady=(8, 2))
                tk.Label(self.left, text=" | ".join(extra), justify="left").pack(anchor="w", padx=5)

        tk.Button(self.left, text="Close", command=self.destroy).pack(pady=10, anchor="w")

        self.build_chart_area()

    def build_chart_area(self):
        tk.Label(self.right, text="Price Chart", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        controls = tk.Frame(self.right)
        controls.pack(anchor="w", pady=(5, 10))

        for label, days in [("1M", 30), ("3M", 90), ("6M", 180), ("1Y", 365), ("ALL", None)]:
            tk.Button(controls, text=label, command=lambda d=days: self.render_chart(d)).pack(side=tk.LEFT, padx=4)

        self.chart_container = tk.Frame(self.right, bg="white")
        self.chart_container.pack(fill=tk.BOTH, expand=True)

        self.render_chart(self.chart_range_days)

    def _get_initial_buy_info(self):
        investments = [inv for inv in self.db.get_all_investments() if inv[1] == self.stock_symbol]
        if not investments:
            return None, None

        earliest = None
        earliest_price = None
        for inv in investments:
            try:
                inv_date = datetime.fromisoformat(inv[2])
            except Exception:
                continue
            if earliest is None or inv_date < earliest:
                earliest = inv_date
                earliest_price = inv[3]

        return earliest, earliest_price

    def render_chart(self, range_days):
        self.chart_range_days = range_days

        for child in self.chart_container.winfo_children():
            child.destroy()

        if not HAS_MPL:
            tk.Label(self.chart_container, text="Chart requires matplotlib.", bg="white").pack(expand=True)
            return

        end_dt = datetime.today()
        if range_days is None:
            start_dt, _ = self._get_initial_buy_info()
            if start_dt is None:
                start_dt = end_dt - timedelta(days=365)
        else:
            start_dt = end_dt - timedelta(days=int(range_days))

        try:
            data = fetch_historical_close_prices(
                self.stock_symbol,
                start_dt.date().isoformat(),
                end_dt.date().isoformat(),
                interval="1d",
            )
        except Exception as exc:
            tk.Label(self.chart_container, text=f"Chart error: {exc}", bg="white").pack(expand=True)
            return

        if not data:
            tk.Label(self.chart_container, text="No price data for this range.", bg="white").pack(expand=True)
            return

        dates = []
        prices = []
        for d, p in data:
            try:
                dates.append(datetime.fromisoformat(d))
                prices.append(float(p))
            except Exception:
                continue

        if not dates:
            tk.Label(self.chart_container, text="No usable price data.", bg="white").pack(expand=True)
            return

        fig = Figure(figsize=(6.5, 4.2), dpi=100)
        ax = fig.add_subplot(111)
        ax.plot(dates, prices, color="#03dac6", linewidth=2)
        ax.set_title(f"{self.stock_symbol} price")
        ax.set_ylabel("Price")
        ax.grid(True, alpha=0.2)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        fig.autofmt_xdate()

        buy_date, buy_price = self._get_initial_buy_info()
        if buy_date is not None and buy_price is not None:
            if start_dt <= buy_date <= end_dt:
                ax.axvline(buy_date, color="#ff9800", linestyle="--", linewidth=1.5)
                ax.scatter([buy_date], [buy_price], color="#ff9800", zorder=3)
                ax.text(buy_date, buy_price, " Buy", color="#ff9800", fontsize=9, va="bottom")

        canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.chart_canvas = canvas

    def open_setup(self):
        self.zbroker_controller.open_setup_window(prefill_symbol=self.stock_symbol)

    def apply_trade_params(self):
        try:
            T = float(self.t_entry.get())
            z_buy = float(self.zb_entry.get())
            z_sell = float(self.zs_entry.get())
            self.zbroker_controller.update_trade_params(self.stock_symbol, T, z_buy, z_sell)
            messagebox.showinfo("ZBroker", "trade params updated")
            self.destroy()
            self.refresh_callback()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def set_live(self, live):
        self.zbroker_controller.set_live(self.stock_symbol, live)
        self.destroy()
        self.refresh_callback()

    def buy_more(self):
        from investment_panel import BuyInvestmentPanel
        BuyInvestmentPanel(self, self.db, self.refresh_callback)

    def sell_stock(self):
        from sales_panel import SellInvestmentPanel
        SellInvestmentPanel(self, self.db, self.stock_symbol, self.refresh_callback)
