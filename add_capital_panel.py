import tkinter as tk
from tkinter import messagebox

class AddCapitalPanel(tk.Toplevel):
    def __init__(self, root, db, refresh_callback):
        super().__init__(root)
        self.db = db
        self.refresh_callback = refresh_callback
        self.title("Add Capital")
        self.geometry("300x150")

        tk.Label(self, text="Amount (£):").pack(pady=10)
        self.entry = tk.Entry(self)
        self.entry.pack()

        tk.Button(self, text="Add", command=self.submit).pack(pady=15)

    def submit(self):
        try:
            amount = float(self.entry.get())
            if amount <= 0:
                raise ValueError

            self.db.add_cash(amount)
            self.refresh_callback()
            self.destroy()

        except:
            messagebox.showerror("error", "invalid amount")