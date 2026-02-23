import tkinter as tk
from tkinter import messagebox

class SellInvestmentPanel(tk.Toplevel):
    def __init__(self, root, db, stock_symbol, refresh_callback):
        super().__init__(root)
        self.title(f"Sell {stock_symbol}")
        self.geometry("400x260")

        self.db = db
        self.stock_symbol = stock_symbol
        self.refresh_callback = refresh_callback

        self.investments = [i for i in db.get_all_investments() if i[1] == stock_symbol]

        self.total_qty = sum(i[4] for i in self.investments)
        self.current_price = self.investments[-1][5] or self.investments[-1][3]
        self.total_value = self.total_qty * self.current_price

        self.create_widgets()

    def create_widgets(self):
        tk.Label(self, text=f"Sell {self.stock_symbol}", font=("Arial", 12)).pack(pady=10)

        tk.Label(self, text="Amount to sell (£):").pack()
        self.amount_entry = tk.Entry(self)
        self.amount_entry.pack(pady=5)

        # ===== PERCENTAGE BUTTONS =====
        pct_frame = tk.Frame(self)
        pct_frame.pack(pady=10)

        for pct in (25, 50, 75, 100):
            tk.Button(
                pct_frame,
                text=f"{pct}%",
                width=6,
                command=lambda p=pct: self.fill_percentage(p)
            ).pack(side=tk.LEFT, padx=5)

        tk.Button(self, text="Sell", command=self.sell).pack(pady=15)

    def fill_percentage(self, pct):
        amount = self.total_value * (pct / 100)
        self.amount_entry.delete(0, tk.END)
        self.amount_entry.insert(0, f"{amount:.2f}")

    def sell(self):
        try:
            amount = float(self.amount_entry.get())

            if amount <= 0 or amount > self.total_value:
                raise ValueError("invalid amount")

            remaining = amount

            for inv in self.investments:
                inv_price = inv[5] or inv[3]
                inv_value = inv[4] * inv_price

                if remaining >= inv_value:
                    self.db.delete_investment(inv[0])
                    remaining -= inv_value
                else:
                    qty_remove = remaining / inv_price
                    self.db.update_quantity(inv[0], inv[4] - qty_remove)
                    break

            self.db.add_cash(amount)
            self.refresh_callback()
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", str(e))
