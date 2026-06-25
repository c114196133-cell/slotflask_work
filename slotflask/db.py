import mysql.connector
from mysql.connector import pooling
from config import Config


pool = pooling.MySQLConnectionPool(
    pool_name="slot_pool",
    pool_size=10,
    host=Config.MYSQL_HOST,
    port=Config.MYSQL_PORT,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DATABASE,
    charset="utf8mb4",
    collation="utf8mb4_unicode_ci",
    autocommit=False
)


def get_db():
    return pool.get_connection()


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            normal_balance INT NOT NULL DEFAULT 10000,
            test_balance INT NOT NULL DEFAULT 10000,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_records (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            machine_type ENUM('normal', 'test') NOT NULL,
            bet INT NOT NULL,
            payout INT NOT NULL,
            result_text VARCHAR(100) NOT NULL,
            is_win TINYINT NOT NULL,
            jackpot_contribution INT NOT NULL DEFAULT 0,
            jackpot_won TINYINT NOT NULL DEFAULT 0,
            played_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_user_machine (user_id, machine_type),
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS jackpot (
            id INT PRIMARY KEY,
            amount INT NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    cur.execute("SELECT amount FROM jackpot WHERE id = 1")
    jackpot = cur.fetchone()

    if jackpot is None:
        cur.execute(
            "INSERT INTO jackpot (id, amount) VALUES (1, %s)",
            (Config.JACKPOT_START_AMOUNT,)
        )

    conn.commit()
    cur.close()
    conn.close()