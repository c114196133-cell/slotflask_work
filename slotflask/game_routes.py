from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db
from config import Config
from user_model import get_user_by_id, add_normal_balance
from jackpot_model import get_jackpot_amount
from game_model import get_machine_stats
from slot_logic import spin_row, calculate_payout, get_win_probabilities

game_bp = Blueprint("game", __name__)


def login_required():
    return "user_id" in session


def current_user_or_none():
    if not login_required():
        return None

    return get_user_by_id(session["user_id"])


@game_bp.route("/")
def home():
    if not login_required():
        return redirect(url_for("auth.login"))

    return redirect(url_for("game.index"))


@game_bp.route("/index")
def index():
    user = current_user_or_none()

    if user is None:
        session.clear()
        return redirect(url_for("auth.login"))

    return render_template(
        "index.html",
        user=user,
        jackpot_amount=get_jackpot_amount()
    )


@game_bp.route("/start", methods=["POST"])
def start():
    if not login_required():
        return redirect(url_for("auth.login"))

    mode = request.form.get("mode")

    if mode not in ["normal", "test"]:
        flash("請選擇正確的機台")
        return redirect(url_for("game.index"))

    session["mode"] = mode
    return redirect(url_for("game.game"))


@game_bp.route("/game", methods=["GET", "POST"])
def game():
    user = current_user_or_none()

    if user is None:
        session.clear()
        flash("登入資料已失效，請重新登入")
        return redirect(url_for("auth.login"))

    if "mode" not in session:
        return redirect(url_for("game.index"))

    mode = session["mode"]

    row = None
    payout = 0
    message = ""

    current_balance = user["normal_balance"] if mode == "normal" else user["test_balance"]

    if request.method == "POST":
        try:
            bet = int(request.form.get("bet", 0))
        except ValueError:
            bet = 0

        if bet <= 0:
            message = "請輸入大於 0 的下注金額。"

        else:
            conn = get_db()
            cur = conn.cursor(dictionary=True)

            try:
                conn.start_transaction()

                # 鎖定玩家，避免多人或連點導致餘額錯亂
                cur.execute(
                    "SELECT * FROM users WHERE id = %s FOR UPDATE",
                    (user["id"],)
                )
                locked_user = cur.fetchone()

                if locked_user is None:
                    conn.rollback()
                    session.clear()
                    flash("登入資料已失效，請重新登入")
                    return redirect(url_for("auth.login"))

                if mode == "normal" and bet > locked_user["normal_balance"]:
                    conn.rollback()
                    message = "Normal 餘額不足，請降低下注金額。"

                else:
                    jackpot_contribution = 0
                    jackpot_won = 0
                    jackpot_amount_for_payout = get_jackpot_amount()

                    # Normal 才會增加 Jackpot
                    if mode == "normal":
                        cur.execute(
                            "SELECT amount FROM jackpot WHERE id = 1 FOR UPDATE"
                        )
                        jackpot_row = cur.fetchone()

                        if jackpot_row is None:
                            cur.execute(
                                "INSERT INTO jackpot (id, amount) VALUES (1, %s)",
                                (Config.JACKPOT_START_AMOUNT,)
                            )
                            jackpot_amount = Config.JACKPOT_START_AMOUNT
                        else:
                            jackpot_amount = jackpot_row["amount"]

                        jackpot_contribution = int(bet * Config.JACKPOT_CONTRIBUTION_RATE)

                        if jackpot_contribution < 1:
                            jackpot_contribution = 1

                        jackpot_amount_for_payout = jackpot_amount + jackpot_contribution

                        cur.execute(
                            """
                            UPDATE jackpot
                            SET amount = amount + %s
                            WHERE id = 1
                            """,
                            (jackpot_contribution,)
                        )

                    rounds_played = 0
                    if mode == "normal":
                        cur.execute(
                            """
                            SELECT COUNT(*) AS rounds
                            FROM game_records
                            WHERE user_id = %s AND machine_type = 'normal'
                            """,
                            (locked_user["id"],)
                        )
                        rounds_row = cur.fetchone()
                        if rounds_row:
                            rounds_played = rounds_row["rounds"]

                    row = spin_row(mode, rounds_played)
                    payout, jackpot_won = calculate_payout(
                        row=row,
                        bet=bet,
                        mode=mode,
                        jackpot_amount=jackpot_amount_for_payout
                    )

                    if mode == "normal":
                        new_balance = locked_user["normal_balance"] - bet + payout

                        cur.execute(
                            """
                            UPDATE users
                            SET normal_balance = %s
                            WHERE id = %s
                            """,
                            (new_balance, locked_user["id"])
                        )

                        current_balance = new_balance

                        if jackpot_won == 1:
                            cur.execute(
                                """
                                UPDATE jackpot
                                SET amount = %s
                                WHERE id = 1
                                """,
                                (Config.JACKPOT_START_AMOUNT,)
                            )

                    else:
                        # Test 不扣錢、不影響 Jackpot
                        jackpot_won = 0
                        jackpot_contribution = 0
                        current_balance = locked_user["test_balance"]

                    result_text = " | ".join(row)
                    is_win = 1 if payout > 0 else 0

                    cur.execute(
                        """
                        INSERT INTO game_records
                        (
                            user_id,
                            machine_type,
                            bet,
                            payout,
                            result_text,
                            is_win,
                            jackpot_contribution,
                            jackpot_won
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            locked_user["id"],
                            mode,
                            bet,
                            payout,
                            result_text,
                            is_win,
                            jackpot_contribution,
                            jackpot_won
                        )
                    )

                    conn.commit()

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

            except Exception as e:
                conn.rollback()
                print("Game error:", e)
                message = "系統忙碌或資料庫錯誤，請稍後再試。"

            finally:
                cur.close()
                conn.close()

    fresh_user = get_user_by_id(user["id"])

    if fresh_user is None:
        session.clear()
        flash("登入資料已失效，請重新登入")
        return redirect(url_for("auth.login"))

    current_balance = fresh_user["normal_balance"] if mode == "normal" else fresh_user["test_balance"]
    stats = get_machine_stats(fresh_user["id"], mode)
    probs = get_win_probabilities(mode, stats["rounds"])

    return render_template(
        "game.html",
        user=fresh_user,
        mode=mode,
        row=row,
        payout=payout,
        message=message,
        stats=stats,
        current_balance=current_balance,
        jackpot_amount=get_jackpot_amount(),
        probs=probs
    )


@game_bp.route("/reset")
def reset():
    if not login_required():
        return redirect(url_for("auth.login"))

    session.pop("mode", None)
    return redirect(url_for("game.index"))


@game_bp.route("/refill")
def refill():
    if not login_required():
        return redirect(url_for("auth.login"))

    add_normal_balance(session["user_id"], 10000)

    return redirect(url_for("game.game"))