from db import get_db
from config import Config


def create_user(username, password_hash):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute(
            """
            INSERT INTO users
            (username, password_hash, normal_balance, test_balance)
            VALUES (%s, %s, %s, %s)
            """,
            (
                username,
                password_hash,
                Config.NORMAL_START_BALANCE,
                Config.TEST_START_BALANCE
            )
        )

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


def get_user_by_username(username):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM users WHERE username = %s",
        (username,)
    )

    user = cur.fetchone()

    cur.close()
    conn.close()

    return user


def get_user_by_id(user_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM users WHERE id = %s",
        (user_id,)
    )

    user = cur.fetchone()

    cur.close()
    conn.close()

    return user


def add_normal_balance(user_id, amount):
    conn = get_db()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            UPDATE users
            SET normal_balance = normal_balance + %s
            WHERE id = %s
            """,
            (amount, user_id)
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


def update_user_password(username, password_hash):
    conn = get_db()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE username = %s
            """,
            (password_hash, username)
        )

        conn.commit()
        return cur.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()