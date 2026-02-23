import sqlite3


class Database:
    def __init__(self, db_name="investments.db"):
        self.db_name = db_name
        self.init_db()
        self.init_cash()
        self.init_zbroker()

    # =========================
    # INIT TABLES
    # =========================
    def init_db(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS investments
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      stock_symbol TEXT NOT NULL,
                      purchase_date TEXT NOT NULL,    
                      purchase_price REAL NOT NULL,   
                      quantity REAL NOT NULL,  
                      current_price REAL,
                      notes TEXT)''')
        conn.commit()
        conn.close()

    def init_cash(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS cash
                     (id INTEGER PRIMARY KEY CHECK (id=1),
                      balance REAL NOT NULL)''')
        c.execute("INSERT OR IGNORE INTO cash (id, balance) VALUES (1, 0.0)")
        conn.commit()
        conn.close()

    def init_zbroker(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS zbroker_configs
                     (stock_symbol TEXT PRIMARY KEY,
                      start_date TEXT NOT NULL,
                      end_date TEXT NOT NULL,
                      N INTEGER NOT NULL,
                      T REAL NOT NULL,
                      z_buy REAL NOT NULL,
                      z_sell REAL NOT NULL,
                      is_live INTEGER NOT NULL DEFAULT 1)''')
        conn.commit()
        conn.close()

    # =========================
    # INVESTMENTS
    # =========================
    def add_investment(self, symbol, date, price, quantity, current_price=None, notes=None):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute('''INSERT INTO investments
                     (stock_symbol, purchase_date, purchase_price, quantity, current_price, notes)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (symbol, date, float(price), float(quantity), current_price, notes))
        conn.commit()
        conn.close()

    def get_all_investments(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("SELECT * FROM investments")
        rows = c.fetchall()
        conn.close()
        return rows

    def delete_investment(self, investment_id):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("DELETE FROM investments WHERE id=?", (investment_id,))
        conn.commit()
        conn.close()

    def update_quantity(self, investment_id, new_quantity):
        """
        If quantity becomes <= 0, delete the row entirely (removes from homescreen).
        """
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        if float(new_quantity) <= 0:
            c.execute("DELETE FROM investments WHERE id=?", (investment_id,))
        else:
            c.execute("UPDATE investments SET quantity=? WHERE id=?", (float(new_quantity), investment_id))
        conn.commit()
        conn.close()

    def get_unique_symbols(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("SELECT DISTINCT stock_symbol FROM investments")
        rows = c.fetchall()
        conn.close()
        return [r[0] for r in rows]

    def update_current_price(self, symbol, price):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("UPDATE investments SET current_price=? WHERE stock_symbol=?", (float(price), symbol))
        conn.commit()
        conn.close()

    # =========================
    # CASH
    # =========================
    def get_cash_balance(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("SELECT balance FROM cash WHERE id=1")
        result = c.fetchone()
        conn.close()
        return result[0] if result else 0.0

    def add_cash(self, amount):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("UPDATE cash SET balance = balance + ? WHERE id=1", (float(amount),))
        conn.commit()
        conn.close()

    def subtract_cash(self, amount):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("UPDATE cash SET balance = balance - ? WHERE id=1", (float(amount),))
        conn.commit()
        conn.close()

    # =========================
    # ZBROKER CONFIGS
    # =========================
    def upsert_zbroker_config(self, symbol, start_date, end_date, N, T, z_buy, z_sell, is_live=1):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute('''INSERT INTO zbroker_configs(stock_symbol,start_date,end_date,N,T,z_buy,z_sell,is_live)
                     VALUES(?,?,?,?,?,?,?,?)
                     ON CONFLICT(stock_symbol) DO UPDATE SET
                        start_date=excluded.start_date,
                        end_date=excluded.end_date,
                        N=excluded.N,
                        T=excluded.T,
                        z_buy=excluded.z_buy,
                        z_sell=excluded.z_sell,
                        is_live=excluded.is_live''',
                  (symbol, start_date, end_date, int(N), float(T), float(z_buy), float(z_sell), int(is_live)))
        conn.commit()
        conn.close()

    def get_zbroker_config(self, symbol):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("""SELECT stock_symbol,start_date,end_date,N,T,z_buy,z_sell,is_live
                     FROM zbroker_configs
                     WHERE stock_symbol=?""", (symbol,))
        row = c.fetchone()
        conn.close()
        return row

    def get_all_zbroker_configs(self):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("""SELECT stock_symbol,start_date,end_date,N,T,z_buy,z_sell,is_live
                     FROM zbroker_configs""")
        rows = c.fetchall()
        conn.close()
        return rows

    def set_zbroker_live(self, symbol, is_live):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("UPDATE zbroker_configs SET is_live=? WHERE stock_symbol=?",
                  (int(is_live), symbol))
        conn.commit()
        conn.close()

    def update_zbroker_trade_params(self, symbol, T, z_buy, z_sell):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("""UPDATE zbroker_configs
                     SET T=?, z_buy=?, z_sell=?
                     WHERE stock_symbol=?""",
                  (float(T), float(z_buy), float(z_sell), symbol))
        conn.commit()
        conn.close()

    def delete_zbroker_config(self, symbol):
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        c.execute("DELETE FROM zbroker_configs WHERE stock_symbol=?", (symbol,))
        conn.commit()
        conn.close()
