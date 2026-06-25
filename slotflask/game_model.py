from db import get_db


def get_machine_stats(user_id, mode):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """
        SELECT
            COUNT(*) AS rounds,
            COALESCE(SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END), 0) AS wins,
            COALESCE(SUM(CASE WHEN is_win = 0 THEN 1 ELSE 0 END), 0) AS losses,
            COALESCE(SUM(bet), 0) AS total_bet,
            COALESCE(SUM(payout), 0) AS total_win,
            COALESCE(SUM(jackpot_won), 0) AS jackpot_hits
        FROM game_records
        WHERE user_id = %s AND machine_type = %s
        """,
        (user_id, mode)
    )

    stats = cur.fetchone()

    cur.close()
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