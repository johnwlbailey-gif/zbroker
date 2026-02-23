import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from price_service import fetch_latest_price


class BuyInvestmentPanel(tk.Toplevel):
    def __init__(self, root, db, refresh_callback):
        super().__init__(root)
        self.title("Buy Stock")
        self.geometry("360x300")

        self.db = db
        self.refresh_callback = refresh_callback
        self.current_price = None

        self.create_widgets()

    def create_widgets(self):
        tk.Label(self, text="Stock Symbol:").pack(pady=5)
        self.symbol_entry = tk.Entry(self)
        self.symbol_entry.pack()

        tk.Button(self, text="Fetch Price", command=self.fetch_price).pack(pady=5)

        self.price_label = tk.Label(self, text="Price per share: N/A")
        self.price_label.pack(pady=5)

        tk.Label(self, text="Quantity:").pack(pady=5)
        self.quantity_entry = tk.Entry(self)
        self.quantity_entry.pack()
        self.quantity_entry.bind("<KeyRelease>", self.update_total)

        self.total_label = tk.Label(self, text="Total cost: N/A")
        self.total_label.pack(pady=10)

        tk.Button(self, text="Buy", command=self.buy).pack(pady=15)

    def fetch_price(self):
        symbol = self.symbol_entry.get().upper().strip()
        if not symbol:
            messagebox.showerror("Error", "Enter a stock symbol first")
            return

        price = fetch_latest_price(symbol)
        if price is None:
            messagebox.showerror("Error", "Could not fetch price")
            return

        self.current_price = price
        self.price_label.config(text=f"Price per share: £{price:.2f}")
        self.update_total()

    def update_total(self, event=None):
        if self.current_price is None:
            return

        try:
            qty = float(self.quantity_entry.get())
            if qty <= 0:
                raise ValueError
            total = qty * self.current_price
            self.total_label.config(text=f"Total cost: £{total:.2f}")
        except:
            self.total_label.config(text="Total cost: N/A")

    def buy(self):
        try:
            symbol = self.symbol_entry.get().upper().strip()
            qty = float(self.quantity_entry.get())

            if not symbol or qty <= 0 or self.current_price is None:
                raise ValueError("invalid input")

            total_cost = qty * self.current_price
            cash = self.db.get_cash_balance()

            if total_cost > cash:
                raise ValueError("not enough cash")

            self.db.add_investment(
                symbol,
                datetime.now().strftime("%Y-%m-%d"),
                self.current_price,
                qty,
                self.current_price
            )

            self.db.subtract_cash(total_cost)
            self.refresh_callback()
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", str(e))
