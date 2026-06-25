from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import random
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = "slot_machine_secret_key"

DATABASE = "slot.db"

# 拉霸符號
symbols = ['🍒', '🍋', '🍊', '🍉', '🍌', '🔔', '⭐']

# 初始金額
NORMAL_START_BALANCE = 10000
TEST_START_BALANCE = 10000

# Normal 玩家獎金趴數
NORMAL_PLAYER_PAYOUT_RATE = 0.90

# Jackpot 設定
JACKPOT_START_AMOUNT = 50000
JACKPOT_CONTRIBUTION_RATE = 0.02


# =========================
# 資料庫
# =========================
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def column_exists(conn, table_name, column_name):
    columns = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(column["name"] == column_name for column in columns)


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            normal_balance INTEGER DEFAULT 10000,
            test_balance INTEGER DEFAULT 10000,
            created_at TEXT NOT NULL
        )
    """)

    if not column_exists(conn, "users", "normal_balance"):
        cur.execute("ALTER TABLE users ADD COLUMN normal_balance INTEGER DEFAULT 10000")

    if not column_exists(conn, "users", "test_balance"):
        cur.execute("ALTER TABLE users ADD COLUMN test_balance INTEGER DEFAULT 10000")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            machine_type TEXT NOT NULL,
            bet INTEGER NOT NULL,
            payout INTEGER NOT NULL,
            result TEXT NOT NULL,
            is_win INTEGER NOT NULL,
            jackpot_contribution INTEGER DEFAULT 0,
            jackpot_won INTEGER DEFAULT 0,
            played_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    if not column_exists(conn, "game_records", "jackpot_contribution"):
        cur.execute("ALTER TABLE game_records ADD COLUMN jackpot_contribution INTEGER DEFAULT 0")

    if not column_exists(conn, "game_records", "jackpot_won"):
        cur.execute("ALTER TABLE game_records ADD COLUMN jackpot_won INTEGER DEFAULT 0")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS jackpot (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            amount INTEGER NOT NULL
        )
    """)

    jackpot = cur.execute("SELECT amount FROM jackpot WHERE id = 1").fetchone()

    if jackpot is None:
        cur.execute(
            "INSERT INTO jackpot (id, amount) VALUES (1, ?)",
            (JACKPOT_START_AMOUNT,)
        )

    conn.commit()
    conn.close()


# =========================
# 使用者
# =========================
def login_required():
    return "user_id" in session


def get_current_user():
    if "user_id" not in session:
        return None

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    return user


# =========================
# Jackpot
# =========================
def get_jackpot_amount():
    conn = get_db()
    row = conn.execute(
        "SELECT amount FROM jackpot WHERE id = 1"
    ).fetchone()
    conn.close()

    if row is None:
        return JACKPOT_START_AMOUNT

    return row["amount"]


def add_to_jackpot(amount):
    if amount <= 0:
        return

    conn = get_db()
    conn.execute(
        "UPDATE jackpot SET amount = amount + ? WHERE id = 1",
        (amount,)
    )
    conn.commit()
    conn.close()


def reset_jackpot():
    conn = get_db()
    conn.execute(
        "UPDATE jackpot SET amount = ? WHERE id = 1",
        (JACKPOT_START_AMOUNT,)
    )
    conn.commit()
    conn.close()


# =========================
# 拉霸機率
# =========================
def spin_row(mode):
    # =========================
    # Test 測試機：高中獎率
    # =========================
    if mode == "test":
        if random.random() < 0.80:
            s = random.choice(symbols)

            # 30% 三連，70% 二連
            if random.random() < 0.30:
                return [s, s, s]

            other = random.choice([x for x in symbols if x != s])
            row = [s, s, other]
            random.shuffle(row)
            return row

        return [random.choice(symbols) for _ in range(3)]

    # =========================
    # Normal 正常機：留住人的機率
    # =========================

    r = random.random()

    # 0.02% Jackpot：⭐ ⭐ ⭐
    if r < 0.0002:
        return ['⭐', '⭐', '⭐']

    # 1% 大獎：🔔 🔔 🔔
    elif r < 0.0102:
        return ['🔔', '🔔', '🔔']

    # 4% 中獎：三個水果
    elif r < 0.0502:
        fruit_symbols = ['🍒', '🍋', '🍊', '🍉', '🍌']
        s = random.choice(fruit_symbols)
        return [s, s, s]

    # 20% 小獎：兩個相同
    elif r < 0.2502:
        s = random.choice(symbols)
        other = random.choice([x for x in symbols if x != s])
        row = [s, s, other]
        random.shuffle(row)
        return row

    # 其他：沒中獎，三個都不同
    else:
        return random.sample(symbols, 3)


# =========================
# 獎金計算
# =========================
def get_payout(row, bet, mode):
    payout = 0
    jackpot_won = 0

    # 只有 Normal 可以中 Jackpot
    # Jackpot 不打折
    if mode == "normal" and row[0] == row[1] == row[2] == '⭐':
        payout = get_jackpot_amount()
        jackpot_won = 1
        return payout, jackpot_won

    # 三個相同
    if row[0] == row[1] == row[2]:
        if mode == "normal":
            payout_table = {
                '🍒': 3,
                '🍋': 3,
                '🍊': 4,
                '🍉': 4,
                '🍌': 5,
                '🔔': 10,
                '⭐': 20
            }
        else:
            payout_table = {
                '🍒': 1.5,
                '🍋': 1.5,
                '🍊': 2,
                '🍉': 2,
                '🍌': 2.5,
                '🔔': 3,
                '⭐': 5
            }

        payout = int(bet * payout_table[row[0]])

    # Test 測試機：兩個相同也給小獎
    elif mode == "test":
        if row[0] == row[1] or row[1] == row[2] or row[0] == row[2]:
            payout = int(bet * 0.5)

    # Normal 一般獎金套玩家趴數
    if mode == "normal" and payout > 0:
        payout = int(payout * NORMAL_PLAYER_PAYOUT_RATE)

    return payout, jackpot_won


# =========================
# 路由
# =========================
@app.route("/")
def home():
    if not login_required():
        return redirect(url_for("login"))
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("請輸入帳號和密碼")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        try:
            conn = get_db()
            conn.execute(
                """
                INSERT INTO users
                (username, password, normal_balance, test_balance, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    username,
                    hashed_password,
                    NORMAL_START_BALANCE,
                    TEST_START_BALANCE,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )
            conn.commit()
            conn.close()

            flash("註冊成功，請登入")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("這個帳號已經被使用")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session.pop("mode", None)
            return redirect(url_for("index"))

        flash("帳號或密碼錯誤")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/index")
def index():
    if not login_required():
        return redirect(url_for("login"))

    user = get_current_user()

    if user is None:
        session.clear()
        flash("登入資料已失效，請重新登入")
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        user=user,
        jackpot_amount=get_jackpot_amount()
    )


@app.route("/start", methods=["POST"])
def start():
    if not login_required():
        return redirect(url_for("login"))

    mode = request.form.get("mode")

    if mode not in ["normal", "test"]:
        flash("請選擇正確的機台")
        return redirect(url_for("index"))

    session["mode"] = mode
    return redirect(url_for("game"))


@app.route("/game", methods=["GET", "POST"])
def game():
    if not login_required():
        return redirect(url_for("login"))

    if "mode" not in session:
        return redirect(url_for("index"))

    user = get_current_user()

    if user is None:
        session.clear()
        flash("登入資料已失效，請重新登入")
        return redirect(url_for("login"))

    mode = session["mode"]

    row = None
    payout = 0
    message = ""

    if mode == "normal":
        current_balance = user["normal_balance"]
    else:
        current_balance = user["test_balance"]

    if request.method == "POST":
        try:
            bet = int(request.form.get("bet", 0))
        except ValueError:
            bet = 0

        if bet <= 0:
            message = "請輸入大於 0 的下注金額。"

        elif mode == "normal" and bet > user["normal_balance"]:
            message = "Normal 餘額不足，請降低下注金額。"

        else:
            jackpot_contribution = 0

            # 只有 Normal 下注會讓 Jackpot 增加
            # 不顯示給玩家看
            if mode == "normal":
                jackpot_contribution = int(bet * JACKPOT_CONTRIBUTION_RATE)

                if jackpot_contribution < 1:
                    jackpot_contribution = 1

                add_to_jackpot(jackpot_contribution)

            row = spin_row(mode)
            payout, jackpot_won = get_payout(row, bet, mode)

            conn = get_db()

            if mode == "normal":
                new_balance = user["normal_balance"] - bet + payout

                conn.execute(
                    "UPDATE users SET normal_balance = ? WHERE id = ?",
                    (new_balance, user["id"])
                )

                current_balance = new_balance

            else:
                # Test 不扣錢，不影響 Jackpot
                current_balance = user["test_balance"]
                jackpot_won = 0
                jackpot_contribution = 0

            is_win = 1 if payout > 0 else 0
            result_text = " | ".join(row)

            conn.execute(
                """
                INSERT INTO game_records
                (user_id, machine_type, bet, payout, result, is_win,
                 jackpot_contribution, jackpot_won, played_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["id"],
                    mode,
                    bet,
                    payout,
                    result_text,
                    is_win,
                    jackpot_contribution,
                    jackpot_won,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )

            conn.commit()
            conn.close()

            if mode == "normal" and jackpot_won == 1:
                reset_jackpot()

            user = get_current_user()

            if mode == "normal":
                current_balance = user["normal_balance"]
            else:
                current_balance = user["test_balance"]

            if jackpot_won == 1:
                message = f"💰 JACKPOT！你中了大獎 ${payout}！"
            elif payout > 0:
                if mode == "normal":
                    message = f"🎉 中獎！你獲得 ${payout}。"
                else:
                    message = f"🧪 Test 中獎！你獲得 ${payout}，但 Test 不扣餘額。"
            else:
                if mode == "normal":
                    message = "😢 沒中獎，已扣除下注金額。"
                else:
                    message = "🧪 Test 沒中獎，但不扣餘額，可以繼續測試。"

    stats = get_machine_stats(user["id"], mode)

    return render_template(
        "game.html",
        user=user,
        mode=mode,
        row=row,
        payout=payout,
        message=message,
        stats=stats,
        current_balance=current_balance,
        normal_player_payout_rate=int(NORMAL_PLAYER_PAYOUT_RATE * 100),
        jackpot_amount=get_jackpot_amount()
    )


def get_machine_stats(user_id, mode):
    conn = get_db()

    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS rounds,
            COALESCE(SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END), 0) AS wins,
            COALESCE(SUM(CASE WHEN is_win = 0 THEN 1 ELSE 0 END), 0) AS losses,
            COALESCE(SUM(bet), 0) AS total_bet,
            COALESCE(SUM(payout), 0) AS total_win,
            COALESCE(SUM(jackpot_won), 0) AS jackpot_hits
        FROM game_records
        WHERE user_id = ? AND machine_type = ?
        """,
        (user_id, mode)
    ).fetchone()

    conn.close()

    rounds = stats["rounds"]
    wins = stats["wins"]
    losses = stats["losses"]
    total_bet = stats["total_bet"]
    total_win = stats["total_win"]
    jackpot_hits = stats["jackpot_hits"]

    profit = total_win - total_bet

    return {
        "rounds": rounds,
        "wins": wins,
        "losses": losses,
        "total_bet": total_bet,
        "total_win": total_win,
        "profit": profit,
        "jackpot_hits": jackpot_hits
    }


@app.route("/reset")
def reset():
    if not login_required():
        return redirect(url_for("login"))

    session.pop("mode", None)
    return redirect(url_for("index"))


@app.route("/refill")
def refill():
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute(
        "UPDATE users SET normal_balance = normal_balance + 10000 WHERE id = ?",
        (session["user_id"],)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("game"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)