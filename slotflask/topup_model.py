from decimal import Decimal
from db import get_db


TOPUP_RATE = Decimal("10")  # 1 元 = 10 點


def create_topup(user_id, amount):
    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("加值金額必須大於 0")

    coins_added = int(amount * TOPUP_RATE)

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        cur.execute(
            """
            SELECT id, normal_balance
            FROM users
            WHERE id = %s
            FOR UPDATE
            """,
            (user_id,)
        )

        user = cur.fetchone()

        if user is None:
            raise ValueError("找不到使用者")

        new_balance = user["normal_balance"] + coins_added

        cur.execute(
            """
            UPDATE users
            SET normal_balance = %s
            WHERE id = %s
            """,
            (new_balance, user_id)
        )

        cur.execute(
            """
            INSERT INTO topups
            (user_id, amount, coins_added, status)
            VALUES (%s, %s, %s, %s)
            """,
            (
                user_id,
                amount,
                coins_added,
                "success"
            )
        )

        conn.commit()

        return {
            "amount": float(amount),
            "coins_added": coins_added,
            "current_balance": new_balance
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


def get_user_topups(user_id, limit=50):
    limit = int(limit)

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        f"""
        SELECT id, amount, coins_added, status, created_at
        FROM topups
        WHERE user_id = %s
        ORDER BY id DESC
        LIMIT {limit}
        """,
        (user_id,)
    )

    records = cur.fetchall()

    cur.close()
    conn.close()

    return records


def get_all_topups(limit=100):
    limit = int(limit)

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        f"""
        SELECT
            topups.id,
            topups.user_id,
            users.username,
            topups.amount,
            topups.coins_added,
            topups.status,
            topups.created_at
        FROM topups
        JOIN users ON users.id = topups.user_id
        ORDER BY topups.id DESC
        LIMIT {limit}
        """
    )

    records = cur.fetchall()

    cur.close()
    conn.close()

    return records
