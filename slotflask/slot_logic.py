import random
from config import Config

symbols = ['🍒', '🍋', '🍊', '🍉', '🍌', '🔔', '⭐']


def spin_row(mode, rounds=0):
    """
    Normal：
        動態期望值調整：
        - 初始期望值每百元 60 元 (RTP 60%)
        - 每五次每百元期望值減 5 元
        - 最後降至每百元 30 元 (RTP 30%) 維持
        - 機率依照倍數反比調整（倍數越高，出現率越低）
        - 必須 3 個圖案完全相同才中獎。

    Test：
        高中獎率測試機，不扣錢。
    """

    if mode == "test":
        if random.random() < 0.80:
            s = random.choice(symbols)
            return [s, s, s]
        return [random.choice(symbols) for _ in range(3)]

    # 1. 計算當前目標期望值
    total_target_ev = max(30, 60 - 5 * (rounds // 5))

    # 固定 Jackpot 機率為 0.02%。以 Jackpot 起始值 50000 點計，其佔 10% 期望值。
    # 剩餘期望值由一般獎項動態分配。
    non_jackpot_ev = max(20, total_target_ev - 10)

    # 2. 依照倍數的反比來計算各獎項機率，使得每個獎項對期望值的貢獻均等。
    # 🍒: 5倍, 🍋: 5倍, 🍊: 6倍, 🍉: 6倍, 🍌: 8倍, 🔔: 15倍
    # 對於倍數 m，機率為 k / m
    # 期望值貢獻為 (k / m) * m * 0.90 * 100 = 90k
    # 共有 6 種一般獎項，總期望值為 6 * 90k = 540k -> k = non_jackpot_ev / 540
    k = non_jackpot_ev / 540.0

    p_cherry = k / 5.0
    p_lemon = k / 5.0
    p_orange = k / 6.0
    p_watermelon = k / 6.0
    p_banana = k / 8.0
    p_bell = k / 15.0

    print(f"[Slot Logic] 局數: {rounds} | 目標 EV: {total_target_ev}% | 櫻桃/檸檬: {p_cherry:.4%} | 橘子/西瓜: {p_orange:.4%} | 香蕉: {p_banana:.4%} | 鈴鐺: {p_bell:.4%}")

    r = random.random()

    # 1. Jackpot：0.02%
    if r < 0.0002:
        return ['⭐', '⭐', '⭐']

    current = 0.0002

    # 2. 🍒 櫻桃
    if r < current + p_cherry:
        return ['🍒', '🍒', '🍒']
    current += p_cherry

    # 3. 🍋 檸檬
    if r < current + p_lemon:
        return ['🍋', '🍋', '🍋']
    current += p_lemon

    # 4. 🍊 橘子
    if r < current + p_orange:
        return ['🍊', '🍊', '🍊']
    current += p_orange

    # 5. 🍉 西瓜
    if r < current + p_watermelon:
        return ['🍉', '🍉', '🍉']
    current += p_watermelon

    # 6. 🍌 香蕉
    if r < current + p_banana:
        return ['🍌', '🍌', '🍌']
    current += p_banana

    # 7. 🔔 鈴鐺
    if r < current + p_bell:
        return ['🔔', '🔔', '🔔']
    current += p_bell

    # 8. 沒中獎：畫面隨機產生「二連相同」或「三者不同」以增加真實感
    if random.random() < 0.40:
        s = random.choice(symbols)
        other = random.choice([x for x in symbols if x != s])
        row = [s, s, other]
        random.shuffle(row)
        return row

    return random.sample(symbols, 3)


def calculate_payout(row, bet, mode, jackpot_amount):
    payout = 0
    jackpot_won = 0

    # Jackpot：只有 Normal 可中，且 Jackpot 不打折
    if mode == "normal" and row[0] == row[1] == row[2] == '⭐':
        payout = jackpot_amount
        jackpot_won = 1
        return payout, jackpot_won

    # 必須 3 個完全相同才中獎 (三連線)
    if row[0] == row[1] == row[2]:
        if mode == "normal":
            payout_table = {
                '🍒': 5,
                '🍋': 5,
                '🍊': 6,
                '🍉': 6,
                '🍌': 8,
                '🔔': 15,
                '⭐': 20
            }
        else:
            payout_table = {
                '🍒': 3,
                '🍋': 3,
                '🍊': 4,
                '🍉': 4,
                '🍌': 5,
                '🔔': 8,
                '⭐': 10
            }

        payout = int(bet * payout_table[row[0]])

    # Normal 一般獎金套玩家實領比例 (90%)
    if mode == "normal" and payout > 0:
        payout = int(payout * Config.NORMAL_PLAYER_PAYOUT_RATE)

    return payout, jackpot_won


def get_win_probabilities(mode, rounds=0):
    if mode == "test":
        return {
            "jackpot": 0.0,
            "bell": 80.0 * (1.0 / 7.0),
            "cherry": 80.0 * (1.0 / 7.0),
            "lemon": 80.0 * (1.0 / 7.0),
            "orange": 80.0 * (1.0 / 7.0),
            "watermelon": 80.0 * (1.0 / 7.0),
            "banana": 80.0 * (1.0 / 7.0),
            "total": 80.0
        }

    total_target_ev = max(30, 60 - 5 * (rounds // 5))
    non_jackpot_ev = max(20, total_target_ev - 10)
    k = non_jackpot_ev / 540.0

    p_cherry = (k / 5.0) * 100.0
    p_lemon = (k / 5.0) * 100.0
    p_orange = (k / 6.0) * 100.0
    p_watermelon = (k / 6.0) * 100.0
    p_banana = (k / 8.0) * 100.0
    p_bell = (k / 15.0) * 100.0

    total_p = 0.02 + p_cherry + p_lemon + p_orange + p_watermelon + p_banana + p_bell

    return {
        "jackpot": 0.02,
        "bell": p_bell,
        "cherry": p_cherry,
        "lemon": p_lemon,
        "orange": p_orange,
        "watermelon": p_watermelon,
        "banana": p_banana,
        "total": total_p
    }


