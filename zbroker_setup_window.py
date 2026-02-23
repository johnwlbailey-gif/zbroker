import tkinter as tk
from tkinter import messagebox


class ZBrokerSetupWindow(tk.Toplevel):
    """
    popup:
    - symbol
    - start_date / end_date
    - N, T, zbuy, zsell
    submit => controller.create_or_reset_strategy(...)
    """
    def __init__(self, root, controller, prefill=None):
        super().__init__(root)
        self.title("ZBroker Setup")
        self.geometry("420x420")
        self.configure(bg="#121212")

        self.controller = controller
        self.prefill = prefill or {}

        self.entries = {}
        self.build()

    def build(self):
        def label(txt):
            tk.Label(self, text=txt, bg="#121212", fg="white").pack(anchor="w", padx=15, pady=(10, 2))

        def entry(key, default=""):
            e = tk.Entry(self)
            e.insert(0, str(self.prefill.get(key, default)))
            e.pack(fill="x", padx=15)
            self.entries[key] = e

        label("Stock Symbol")
        entry("symbol", "AAPL")

        label("Lookback Start Date (YYYY-MM-DD)")
        entry("start_date", "2024-01-01")

        label("Lookback End Date (YYYY-MM-DD)")
        entry("end_date", "2025-01-01")

        label("N (Lookback Window)")
        entry("N", "20")

        label("T (Trade Fraction, e.g. 0.2)")
        entry("T", "0.2")

        label("z_buy (e.g. -1)")
        entry("z_buy", "-1")

        label("z_sell (e.g. 1)")
        entry("z_sell", "1")

        tk.Button(
            self,
            text="Submit / Lock Lookback",
            bg="#03dac6",
            fg="black",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            command=self.submit
        ).pack(pady=20)

        tk.Label(
            self,
            text="note: after locking lookback (dates + N),\nonly T / z thresholds can be edited unless you reset.",
            bg="#121212",
            fg="#b0b0b0"
        ).pack(pady=5)

    def submit(self):
        try:
            symbol = self.entries["symbol"].get().upper().strip()
            start_date = self.entries["start_date"].get().strip()
            end_date = self.entries["end_date"].get().strip()
            N = int(self.entries["N"].get())
            T = float(self.entries["T"].get())
            z_buy = float(self.entries["z_buy"].get())
            z_sell = float(self.entries["z_sell"].get())

            if not symbol:
                raise ValueError("symbol required")
            if N <= 1:
                raise ValueError("N must be > 1")
            if not (0 < T <= 1):
                raise ValueError("T must be between 0 and 1")

            self.controller.create_or_reset_strategy(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                N=N,
                T=T,
                z_buy=z_buy,
                z_sell=z_sell
            )

            messagebox.showinfo("ZBroker", f"strategy locked for {symbol}")
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", str(e))
