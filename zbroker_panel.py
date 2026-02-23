import tkinter as tk

class ZBrokerPanel(tk.Frame):
    def __init__(self, root, apply_callback):
        super().__init__(root, bg="#1e1e1e", width=280)
        self.apply_callback = apply_callback
        self.build()

    def build(self):
        tk.Label(self, text="ZBroker Strategy", bg="#1e1e1e",
                 fg="white", font=("Segoe UI", 14, "bold")).pack(pady=10)

        self.entries = {}

        fields = {
            "Lookback N": "20",
            "Trade % T": "0.2",
            "Z Buy": "-1",
            "Z Sell": "1"
        }

        for k, v in fields.items():
            tk.Label(self, text=k, bg="#1e1e1e", fg="white").pack(anchor="w", padx=10)
            e = tk.Entry(self)
            e.insert(0, v)
            e.pack(fill=tk.X, padx=10, pady=5)
            self.entries[k] = e

        tk.Button(
            self,
            text="Lock Strategy",
            bg="#03dac6",
            fg="black",
            command=self.lock
        ).pack(pady=15)

    def lock(self):
        params = {
            "N": int(self.entries["Lookback N"].get()),
            "T": float(self.entries["Trade % T"].get()),
            "z_buy": float(self.entries["Z Buy"].get()),
            "z_sell": float(self.entries["Z Sell"].get())
        }
        self.apply_callback(params)
