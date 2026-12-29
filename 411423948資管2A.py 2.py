import time
import random
import math
from datetime import datetime

# ===== 停車場設定 =====
MAX_CAPACITY = 10          # 最大車位數
HOURLY_RATE = 40           # 每小時費率 (元)
FREE_MINUTES = 15          # 免費緩衝時間 (分鐘)

# 資料結構：
# 1. 場內車輛雜湊表 { "車牌號碼": 進場時間戳記 }
parking_lot = {}
# 2. 已出場結算紀錄串列
history_logs = []

def generate_random_plate():
    """模擬 Webcam 隨機辨識出台灣車牌 (格式如 ABC-1234)"""
    letters = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=3))
    numbers = f"{random.randint(0, 9999):04d}"
    return f"{letters}-{numbers}"

def control_gate(action, plate):
    """模擬柵門控制動作"""
    print(f"\n[柵門系統] 辨識車牌：{plate} -> 柵門正在{action}...")
    time.sleep(0.5)
    print(f"[柵門系統] 柵門已{action}，請安全通行。\n")

def calculate_fee(duration_seconds):
    """前 15 分鐘免費；逾時扣除免費緩衝後，未滿一小時以一小時計費。"""
    duration_seconds = max(0, duration_seconds)
    billable_seconds = duration_seconds - FREE_MINUTES * 60
    if billable_seconds <= 0:
        return 0

    hours = math.ceil(billable_seconds / 3600)
    return hours * HOURLY_RATE

def parse_custom_time(prompt):
    """解析 YYYY-MM-DD HH:MM[:SS] 或 HH:MM[:SS]（預設今天）"""
    raw = input(prompt).strip()
    if not raw:
        return None
    now = datetime.now()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).timestamp()
        except ValueError:
            pass
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            t = datetime.strptime(raw, fmt).time()
            return datetime.combine(now.date(), t).timestamp()
        except ValueError:
            pass
    print("[錯誤] 時間格式不正確，請用 YYYY-MM-DD HH:MM 或 HH:MM。")
    return None

def detect_plate(mode_title, allow_random_from_lot=False):
    """模擬 Webcam 偵測車牌：1. 手動輸入 / 2. 隨機產生（或從場內隨機挑）"""
    print(f"\n--- {mode_title} ---")
    print("1. 手動輸入車牌")
    print("2. 模擬 Webcam 隨機辨識車牌")
    choice = input("請選擇 (1/2)：").strip()

    if choice == "1":
        plate = input("請輸入車牌號碼 (例如 ABC-1234)：").strip().upper()
        if not plate:
            print("[錯誤] 車牌不可為空！\n")
            return None
        return plate

    if choice == "2":
        if allow_random_from_lot and parking_lot:
            plate = random.choice(list(parking_lot.keys()))
        else:
            plate = generate_random_plate()
        print(f"[Webcam] 自動辨識結果：{plate}")
        return plate

    print("[錯誤] 無效的選項！\n")
    return None

def vehicle_entry():
    """1. 偵測車牌入場 + 2. 阻擋重複入場"""
    if len(parking_lot) >= MAX_CAPACITY:
        print("\n[系統提示] 車位已滿，阻擋入場！\n")
        return

    plate = detect_plate("車輛進場偵測")
    if plate is None:
        return

    # 阻擋重複入場
    if plate in parking_lot:
        entry_str = datetime.fromtimestamp(parking_lot[plate]).strftime("%Y-%m-%d %H:%M:%S")
        print(f"[阻擋] 車牌 {plate} 已在場內（進場時間：{entry_str}），禁止重複入場！\n")
        return

    # 記錄進場時間（可選手動設定）
    use_custom = input("是否手動設定進場時間？(y/N，留空為現在)：").strip().lower()
    if use_custom == "y":
        entry_time = None
        while entry_time is None:
            entry_time = parse_custom_time("請輸入進場時間 (如 2026-12-28 15:00 或 15:00)：")
    else:
        entry_time = time.time()

    parking_lot[plate] = entry_time
    formatted_time = datetime.fromtimestamp(entry_time).strftime("%Y-%m-%d %H:%M:%S")

    print(f"[入場成功] 車號 {plate} 已記錄 | 進場時間：{formatted_time}")
    control_gate("開啟 (進場)", plate)

def vehicle_exit():
    """3. 偵測車牌出場 + 4. 阻擋不在場車牌 + 5. 結算時間與金額"""
    if not parking_lot:
        print("\n[系統提示] 目前場內沒有車輛，無法出場！\n")
        return

    print("\n場內目前車輛：", ", ".join(parking_lot.keys()))
    plate = detect_plate("車輛出場偵測", allow_random_from_lot=True)
    if plate is None:
        return

    # 阻擋不在場車牌出場
    if plate not in parking_lot:
        print(f"[阻擋] 車牌 {plate} 不在場內，無進場紀錄，禁止出場！\n")
        return

    entry_time = parking_lot[plate]

    # 記錄出場時間（可選手動設定）
    use_custom_exit = input("是否手動設定出場時間？(y/N，留空為現在)：").strip().lower()
    if use_custom_exit == "y":
        exit_time = None
        while exit_time is None:
            exit_time = parse_custom_time("請輸入出場時間 (如 2026-12-28 16:30 或 16:30)：")
    else:
        exit_time = time.time()

    if exit_time < entry_time:
        print("[警告] 出場時間早於進場時間，停車時間將以 0 秒計算。")

    duration_sec = max(0, exit_time - entry_time)
    mins, secs = divmod(int(duration_sec), 60)
    hours, mins = divmod(mins, 60)
    fee = calculate_fee(duration_sec)

    # 結算完成後才從場內移除並寫入歷史紀錄
    parking_lot.pop(plate)
    history_logs.append({
        "plate": plate,
        "entry_time": entry_time,
        "exit_time": exit_time,
        "duration_sec": duration_sec,
        "fee": fee,
    })

    print("\n========= 出場結算明細 =========")
    print(f"車牌號碼：{plate}")
    print(f"進場時間：{datetime.fromtimestamp(entry_time).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"出場時間：{datetime.fromtimestamp(exit_time).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"停車時間：{hours} 小時 {mins} 分 {secs} 秒")
    print(f"應繳金額：{fee} 元 (前 {FREE_MINUTES} 分鐘免費，每小時 {HOURLY_RATE} 元)")
    print("================================")

    control_gate("開啟 (出場)", plate)

def show_status():
    """顯示目前停車場狀態與累計營收"""
    total_revenue = sum(item["fee"] for item in history_logs)
    print("\n========= 停車場目前狀態 =========")
    print(f"剩餘車位：{MAX_CAPACITY - len(parking_lot)} / {MAX_CAPACITY}")
    print(f"已出場結算：{len(history_logs)} 筆 | 累計金額：{total_revenue} 元")
    if not parking_lot:
        print("目前無車輛停放。")
    else:
        for idx, (plate, entry_time) in enumerate(parking_lot.items(), 1):
            t_str = datetime.fromtimestamp(entry_time).strftime("%Y-%m-%d %H:%M:%S")
            print(f"{idx}. 車牌：{plate} | 進場時間：{t_str}")
    print("==================================\n")

def main():
    while True:
        print("===== 智慧停車場管理系統 =====")
        print("1. 車輛進場")
        print("2. 車輛出場")
        print("3. 查看場內狀態")
        print("4. 結束系統")
        choice = input("請選擇功能 (1-4)：").strip()

        if choice == "1":
            vehicle_entry()
        elif choice == "2":
            vehicle_exit()
        elif choice == "3":
            show_status()
        elif choice == "4":
            print("系統已關閉，感謝使用！")
            break
        else:
            print("[錯誤] 請輸入 1 到 4 之間的數字。\n")

if __name__ == "__main__":
    main()