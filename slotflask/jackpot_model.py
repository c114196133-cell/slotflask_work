from db import get_db
from config import Config


def get_jackpot_amount():
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT amount FROM jackpot WHERE id = 1")
    row = cur.fetchone()

    cur.close()
    conn.close()

    if row is None:
        return Config.JACKPOT_START_AMOUNT

    return row["amount"]
