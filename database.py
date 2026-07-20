import sqlite3
from datetime import datetime, timedelta

DB_NAME = "bank.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER DEFAULT 0,
            created_at TEXT,
            referrer_id INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount_rub INTEGER,
            amount_rub_game INTEGER,
            status TEXT DEFAULT 'pending',
            admin_id INTEGER DEFAULT 0,
            created_at TEXT,
            updated_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS promocodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            bonus_rub INTEGER,
            max_uses INTEGER,
            used_count INTEGER DEFAULT 0,
            created_by INTEGER,
            created_at TEXT,
            expires_at TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS promo_uses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            code TEXT,
            bonus_rub INTEGER,
            used_at TEXT
        )
    """)

    conn.commit()
    conn.close()

# ========== USERS ==========
def get_user(user_id: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cur.fetchone()
    conn.close()
    return user

def create_user(user_id: int, username: str, referrer_id: int = 0):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        "INSERT OR IGNORE INTO users (user_id, username, balance, created_at, referrer_id) VALUES (?, ?, 0, ?, ?)",
        (user_id, username, now, referrer_id)
    )
    conn.commit()
    conn.close()

def get_user_balance(user_id: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    result = cur.fetchone()
    conn.close()
    return result[0] if result else 0

def add_balance(user_id: int, amount: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def set_balance(user_id: int, new_balance: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()

# ========== ORDERS ==========
def create_order(user_id: int, amount_rub: int, amount_rub_game: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        "INSERT INTO orders (user_id, amount_rub, amount_rub_game, status, created_at, updated_at) VALUES (?, ?, ?, 'pending', ?, ?)",
        (user_id, amount_rub, amount_rub_game, now, now)
    )
    order_id = cur.lastrowid
    conn.commit()
    conn.close()
    return order_id

def update_order_status(order_id: int, status: str, admin_id: int = 0):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("UPDATE orders SET status = ?, updated_at = ?, admin_id = ? WHERE id = ?",
                (status, now, admin_id, order_id))
    conn.commit()
    conn.close()

def get_order_by_id(order_id: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = cur.fetchone()
    conn.close()
    return order

def get_pending_orders():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE status = 'pending' ORDER BY created_at DESC")
    orders = cur.fetchall()
    conn.close()
    return orders

def get_all_orders(limit=50):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,))
    orders = cur.fetchall()
    conn.close()
    return orders

def get_user_orders(user_id: int, limit=10):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT ?", (user_id, limit))
    orders = cur.fetchall()
    conn.close()
    return orders

def get_total_stats():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM orders WHERE status = 'confirmed'")
    total_confirmed = cur.fetchone()[0]
    cur.execute("SELECT SUM(amount_rub) FROM orders WHERE status = 'confirmed'")
    total_rub = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'")
    pending = cur.fetchone()[0]
    conn.close()
    return total_users, total_confirmed, total_rub, pending

# ========== PROMOCODES ==========
def create_promocode(code: str, bonus_rub: int, max_uses: int, created_by: int, expires_hours: int = 72):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    expires = (datetime.now() + timedelta(hours=expires_hours)).strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute(
            "INSERT INTO promocodes (code, bonus_rub, max_uses, created_by, created_at, expires_at) VALUES (?, ?, ?, ?, ?, ?)",
            (code.upper(), bonus_rub, max_uses, created_by, now, expires)
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def check_promocode(code: str, user_id: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Проверяем промокод
    cur.execute("SELECT * FROM promocodes WHERE code = ? AND is_active = 1", (code.upper(),))
    promo = cur.fetchone()

    if not promo:
        conn.close()
        return None, "not_found"

    if promo[7] and promo[7] < now:  # expires_at
        conn.close()
        return None, "expired"

    if promo[4] >= promo[3]:  # used_count >= max_uses
        conn.close()
        return None, "limit_reached"

    # Проверяем, использовал ли уже этот пользователь
    cur.execute("SELECT id FROM promo_uses WHERE user_id = ? AND code = ?", (user_id, code.upper()))
    if cur.fetchone():
        conn.close()
        return None, "already_used"

    # Активируем
    cur.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = ?", (code.upper(),))
    cur.execute("INSERT INTO promo_uses (user_id, code, bonus_rub, used_at) VALUES (?, ?, ?, ?)",
                (user_id, code.upper(), promo[2], now))
    conn.commit()
    conn.close()

    return promo[2], "ok"  # возвращаем бонус

def get_all_promocodes():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM promocodes ORDER BY created_at DESC LIMIT 20")
    promos = cur.fetchall()
    conn.close()
    return promos

def deactivate_promocode(code: str):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE promocodes SET is_active = 0 WHERE code = ?", (code.upper(),))
    conn.commit()
    conn.close()