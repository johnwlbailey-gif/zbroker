import tkinter as tk
from tkinter import ttk, messagebox
import threading
import platform
from datetime import datetime

from database_init import Database
from investment_panel import BuyInvestmentPanel
from add_capital_panel import AddCapitalPanel
from stock_detail_panel import StockDetailPanel
from price_service import fetch_latest_price, fetch_historical_close_prices
from zbroker_setup_window import ZBrokerSetupWindow
from zbroker_engine import ZBrokerEngine


class PortfolioApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Portfolio Simulator")
        self.root.geometry("1100x600")

        if platform.system() == "Linux":
            self.root.attributes("-zoomed", True)
        else:
            self.root.state("zoomed")

        # UI Styling Colors
        self.bg_dark = "#121212"
        self.card_dark = "#1e1e1e"
        self.accent = "#03dac6"
        self.text_main = "#ffffff"
        self.text_dim = "#b0b0b0"
        self.profit_color = "#4da3ff"
        self.loss_color = "#ff5c5c"

        self.root.configure(bg=self.bg_dark)
        self.db = Database("investments.db")

        # zbroker runtime
        self.z_engines = {}          # symbol -> engine
        self.z_live_symbols = set()  # symbols with is_live=1

        self.apply_modern_styles()
        self.setup_ui()
        self.reload_zbroker_from_db()
        self.load_portfolio_data()

        self.start_price_updates()

    def apply_modern_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=self.card_dark,
            foreground=self.text_main,
            fieldbackground=self.card_dark,
            rowheight=35,
            font=("Segoe UI", 11),
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background="#2c2c2c",
            foreground=self.accent,
            font=("Segoe UI", 11, "bold"),
            borderwidth=0
        )

        style.map("Treeview", background=[("selected", "#333333")])

    # ================= UI =================
    def setup_ui(self):
        top = tk.Frame(self.root, bg=self.bg_dark)
        top.pack(fill=tk.X, padx=20, pady=20)

        self.cash_label = tk.Label(top, font=("Segoe UI", 14), bg=self.bg_dark, fg=self.text_dim)
        self.cash_label.pack(side=tk.LEFT, padx=10)

        self.invested_label = tk.Label(top, font=("Segoe UI", 14), bg=self.bg_dark, fg=self.text_dim)
        self.invested_label.pack(side=tk.LEFT, padx=10)

        self.total_label = tk.Label(top, font=("Segoe UI", 16, "bold"), bg=self.bg_dark, fg=self.accent)
        self.total_label.pack(side=tk.LEFT, padx=10)

        btn_style = {"font": ("Segoe UI", 10, "bold"), "relief": "flat", "padx": 15, "pady": 5}

        tk.Button(top, text="ZBroker Setup", command=self.open_setup_window,
                  bg="#ff9800", fg="black", **btn_style).pack(side=tk.RIGHT, padx=5)

        tk.Button(top, text="Update Prices", command=self.manual_price_refresh,
                  bg="#333333", fg="white", **btn_style).pack(side=tk.RIGHT, padx=5)

        tk.Button(top, text="Buy Stock", command=self.open_buy,
                  bg=self.accent, fg="black", **btn_style).pack(side=tk.RIGHT, padx=5)

        tk.Button(top, text="Add Capital", command=self.open_add_capital,
                  bg=self.accent, fg="black", **btn_style).pack(side=tk.RIGHT, padx=5)

        # clearer, user-friendly column names
        columns = ("Auto", "Symbol", "Shares", "Buy Price", "Current Price", "Value", "P/L", "P/L %")

        self.tree = ttk.Treeview(self.root, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            width = 70 if col == "Auto" else 140
            self.tree.column(col, anchor=tk.CENTER, width=width)

        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.tree.bind("<Double-1>", self.open_stock_detail)

        self.tree.tag_configure("profit", foreground=self.profit_color)
        self.tree.tag_configure("loss", foreground=self.loss_color)
        self.tree.tag_configure("neutral", foreground=self.text_main)
        self.tree.tag_configure("zlive", foreground="#ff5c5c")  # red dot will use this by value, not tag

    # ================= PORTFOLIO UI ONLY =================
    def load_portfolio_data(self):
        self.tree.delete(*self.tree.get_children())

        investments = self.db.get_all_investments()
        grouped = {}

        for inv in investments:
            qty = inv[4]
            if qty <= 0:
                continue

            symbol = inv[1]
            buy = inv[3]
            current = inv[5] or buy

            if symbol not in grouped:
                grouped[symbol] = {"qty": 0, "cost": 0, "current": current}

            grouped[symbol]["qty"] += qty
            grouped[symbol]["cost"] += buy * qty
            grouped[symbol]["current"] = current

        invested_total = 0

        for symbol, d in grouped.items():
            avg = d["cost"] / d["qty"]
            value = d["qty"] * d["current"]
            pl = value - d["cost"]
            pl_pct = (pl / d["cost"]) * 100 if d["cost"] else 0

            invested_total += value
            qty_str = f"{d['qty']:.4f}".rstrip("0").rstrip(".")

            tag = "profit" if pl > 0 else "loss" if pl < 0 else "neutral"
            zdot = "ON" if symbol in self.z_live_symbols else ""

            self.tree.insert("", tk.END, values=(
                zdot,
                symbol,
                qty_str,
                f"£{avg:.2f}",
                f"£{d['current']:.2f}",
                f"£{value:.2f}",
                f"£{pl:.2f}",
                f"{pl_pct:.2f}%"
            ), tags=(tag,))

        cash = self.db.get_cash_balance()
        self.cash_label.config(text=f"Cash: £{cash:.2f}")
        self.invested_label.config(text=f"Invested: £{invested_total:.2f}")
        self.total_label.config(text=f"Total Value: £{cash + invested_total:.2f}")

    # ================= ZBROKER CONTROLLER API (used by StockDetailPanel) =================
    def open_setup_window(self, prefill_symbol=None):
        prefill = {}
        if prefill_symbol:
            prefill["symbol"] = prefill_symbol

        ZBrokerSetupWindow(self.root, controller=self, prefill=prefill)

    def create_or_reset_strategy(self, symbol, start_date, end_date, N, T, z_buy, z_sell):
        # fetch historical closes for mean/std window
        hist = fetch_historical_close_prices(symbol, start_date, end_date, interval="1d")

        if not hist:
            raise ValueError(f"No historical data returned for {symbol}. Check symbol + date format.")

        if len(hist) < N:
            raise ValueError(f"Not enough historical data: got {len(hist)} rows, need at least N={N}. Try a longer date range.")


        engine = ZBrokerEngine(symbol=symbol, N=N, T=T, z_buy=z_buy, z_sell=z_sell,
                               start_date=start_date, end_date=end_date)
        engine.seed_history(hist)

        # persist config (locked)
        self.db.upsert_zbroker_config(symbol, start_date, end_date, N, T, z_buy, z_sell, is_live=1)

        self.z_engines[symbol] = engine
        self.reload_zbroker_from_db()
        self.load_portfolio_data()

    def update_trade_params(self, symbol, T, z_buy, z_sell):
        cfg = self.db.get_zbroker_config(symbol)
        if not cfg:
            raise ValueError("no strategy exists for this symbol")

        # update DB
        self.db.update_zbroker_trade_params(symbol, T, z_buy, z_sell)

        # update runtime engine
        if symbol in self.z_engines:
            self.z_engines[symbol].update_trade_params(T=T, z_buy=z_buy, z_sell=z_sell)

        self.reload_zbroker_from_db()
        self.load_portfolio_data()

    def set_live(self, symbol, live):
        self.db.set_zbroker_live(symbol, 1 if live else 0)
        self.reload_zbroker_from_db()
        self.load_portfolio_data()

    def get_config(self, symbol):
        return self.db.get_zbroker_config(symbol)

    def get_preview(self, symbol):
        eng = self.z_engines.get(symbol)
        if not eng:
            return None
        return eng.preview()

    def reload_zbroker_from_db(self):
        self.z_live_symbols.clear()

        configs = self.db.get_all_zbroker_configs()
        for (sym, start_date, end_date, N, T, z_buy, z_sell, is_live) in configs:
            if is_live:
                self.z_live_symbols.add(sym)

            # if app restarted, rebuild engines from stored config + fetch history again
            if sym not in self.z_engines:
                try:
                    hist = fetch_historical_close_prices(sym, start_date, end_date, interval="1d")
                    if len(hist) >= int(N):
                        eng = ZBrokerEngine(sym, N, T, z_buy, z_sell, start_date, end_date)
                        eng.seed_history(hist)
                        self.z_engines[sym] = eng
                except Exception:
                    # if history fails, engine won't run but config still displays
                    pass

    # ================= AUTOTRADING EXECUTION =================
    def _get_symbol_investments(self, symbol):
        return [inv for inv in self.db.get_all_investments() if inv[1] == symbol]

    def _sell_symbol_fraction(self, symbol, price, fraction, fee=0.001):
        investments = self._get_symbol_investments(symbol)
        if not investments:
            return

        total_qty = sum(inv[4] for inv in investments)
        if total_qty <= 0:
            return

        value = total_qty * price
        amount_to_sell = value * fraction
        shares_to_sell = amount_to_sell / price

        remaining_shares = shares_to_sell
        for inv in investments:
            inv_qty = inv[4]
            if remaining_shares <= 0:
                break

            if remaining_shares >= inv_qty:
                self.db.delete_investment(inv[0])
                remaining_shares -= inv_qty
            else:
                self.db.update_quantity(inv[0], inv_qty - remaining_shares)
                remaining_shares = 0

        self.db.add_cash(amount_to_sell * (1 - fee))

    def _buy_symbol_fraction_of_cash(self, symbol, price, fraction, fee=0.001):
        cash = self.db.get_cash_balance()
        spend = cash * fraction
        if spend <= 0:
            return

        qty = (spend * (1 - fee)) / price
        if qty <= 0:
            return

        self.db.add_investment(
            symbol,
            datetime.now().strftime("%Y-%m-%d"),
            price,
            qty,
            price,
            notes="zbroker"
        )
        self.db.subtract_cash(spend)

    # ================= PRICE UPDATES (BACKGROUND ONLY) =================
    def update_prices(self):
        symbols = self.db.get_unique_symbols()

        for symbol in symbols:
            price = fetch_latest_price(symbol)
            if isinstance(price, float):
                self.db.update_current_price(symbol, price)

                # autotrade if live
                if symbol in self.z_live_symbols and symbol in self.z_engines:
                    eng = self.z_engines[symbol]
                    decision = eng.on_live_price(price)

                    if decision == "BUY":
                        self._buy_symbol_fraction_of_cash(symbol, price, eng.T)
                    elif decision == "SELL":
                        self._sell_symbol_fraction(symbol, price, eng.T)

        self.root.after(0, self.load_portfolio_data)

    def start_price_updates(self):
        def loop():
            self.update_prices()
            self.root.after(20000, self.start_price_updates)  # 20s

        threading.Thread(target=loop, daemon=True).start()

    def manual_price_refresh(self):
        threading.Thread(target=self.update_prices, daemon=True).start()

    # ================= PANELS ========
    def open_buy(self):
        BuyInvestmentPanel(self.root, self.db, self.load_portfolio_data)

    def open_add_capital(self):
        AddCapitalPanel(self.root, self.db, self.load_portfolio_data)

    def open_stock_detail(self, event):
        sel = self.tree.selection()
        if not sel:
            return

        # column 1 is Symbol now because col0 is Z dot
        symbol = self.tree.item(sel[0])["values"][1]
        StockDetailPanel(self.root, self.db, symbol, self.load_portfolio_data, zbroker_controller=self)


if __name__ == "__main__":
    root = tk.Tk()
    PortfolioApp(root)
    root.mainloop()
