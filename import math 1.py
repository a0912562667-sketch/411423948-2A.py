import math
import random
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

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


def calculate_fee(duration_seconds):
    """前 15 分鐘免費；逾時扣除免費緩衝後，未滿一小時以一小時計費。"""
    duration_seconds = max(0, duration_seconds)
    billable_seconds = duration_seconds - FREE_MINUTES * 60
    if billable_seconds <= 0:
        return 0
    hours = math.ceil(billable_seconds / 3600)
    return hours * HOURLY_RATE


def parse_custom_time(raw_text):
    """解析 YYYY-MM-DD HH:MM[:SS] 或 HH:MM[:SS]（預設今天）"""
    raw = raw_text.strip()
    if not raw:
        raise ValueError("時間不可為空")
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
    raise ValueError("請使用 YYYY-MM-DD HH:MM 或 HH:MM 格式")


class SmartParkingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("智慧停車場管理系統 (Tkinter 展示版)")
        self.root.geometry("1080x660")
        self.root.configure(bg="#111827")

        self.gate_job = None
        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        # 頂部標題列
        header = tk.Frame(self.root, bg="#1f2937", padx=18, pady=12)
        header.pack(fill="x")
        tk.Label(
            header,
            text="智慧停車場閘道監控系統",
            font=("Microsoft JhengHei UI", 18, "bold"),
            fg="#f9fafb",
            bg="#1f2937",
        ).pack(side="left")
        self.kpi_label = tk.Label(
            header,
            text="",
            font=("Microsoft JhengHei UI", 11),
            fg="#93c5fd",
            bg="#1f2937",
        )
        self.kpi_label.pack(side="right")

        # 主三欄配置
        main = tk.Frame(self.root, bg="#111827", padx=14, pady=14)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1, minsize=300)
        main.columnconfigure(1, weight=1, minsize=320)
        main.columnconfigure(2, weight=1, minsize=340)
        main.rowconfigure(0, weight=1)

        # 左欄：模擬 Webcam 辨識與操作區
        cam_panel = tk.LabelFrame(
            main,
            text=" 模擬 Webcam 與閘道控制 ",
            font=("Microsoft JhengHei UI", 11, "bold"),
            fg="#e5e7eb",
            bg="#1f2937",
            padx=14,
            pady=12,
        )
        cam_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.cam_box = tk.Label(
            cam_panel,
            text="[ CAM READY ]\n等待車牌辨識",
            font=("Consolas", 14, "bold"),
            fg="#34d399",
            bg="#030712",
            height=5,
            relief="solid",
            bd=1,
        )
        self.cam_box.pack(fill="x", pady=(0, 10))

        self.conf_label = tk.Label(
            cam_panel,
            text="辨識信心度：--",
            font=("Microsoft JhengHei UI", 10),
            fg="#9ca3af",
            bg="#1f2937",
            anchor="w",
        )
        self.conf_label.pack(fill="x")

        tk.Label(
            cam_panel,
            text="車牌號碼：",
            font=("Microsoft JhengHei UI", 10),
            fg="#f3f4f6",
            bg="#1f2937",
            anchor="w",
        ).pack(fill="x", pady=(8, 2))

        self.plate_var = tk.StringVar()
        plate_entry = tk.Entry(
            cam_panel,
            textvariable=self.plate_var,
            font=("Consolas", 14, "bold"),
            justify="center",
        )
        plate_entry.pack(fill="x", ipady=4)

        btn_row = tk.Frame(cam_panel, bg="#1f2937")
        btn_row.pack(fill="x", pady=8)
        tk.Button(
            btn_row,
            text="隨機抓拍 (新車牌)",
            command=self.snap_random_plate,
            bg="#374151",
            fg="#f9fafb",
            relief="flat",
            pady=6,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(
            btn_row,
            text="場內隨機挑車",
            command=self.snap_lot_plate,
            bg="#374151",
            fg="#f9fafb",
            relief="flat",
            pady=6,
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

        # 自訂時間設定
        self.use_custom_time = tk.BooleanVar(value=False)
        tk.Checkbutton(
            cam_panel,
            text="手動設定進 / 出場時間",
            variable=self.use_custom_time,
            command=self.toggle_time_input,
            font=("Microsoft JhengHei UI", 10),
            fg="#f3f4f6",
            bg="#1f2937",
            selectcolor="#111827",
            activebackground="#1f2937",
            activeforeground="#f3f4f6",
        ).pack(anchor="w", pady=(6, 2))

        self.time_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.time_entry = tk.Entry(
            cam_panel,
            textvariable=self.time_var,
            font=("Consolas", 11),
            state="disabled",
        )
        self.time_entry.pack(fill="x", ipady=3, pady=(0, 10))

        # 進出場主按鈕
        tk.Button(
            cam_panel,
            text="偵測車牌入場",
            command=self.handle_entry,
            font=("Microsoft JhengHei UI", 11, "bold"),
            bg="#059669",
            fg="white",
            relief="flat",
            pady=9,
        ).pack(fill="x", pady=(0, 6))

        tk.Button(
            cam_panel,
            text="偵測車牌出場並結算",
            command=self.handle_exit,
            font=("Microsoft JhengHei UI", 11, "bold"),
            bg="#2563eb",
            fg="white",
            relief="flat",
            pady=9,
        ).pack(fill="x")

        # 中欄：柵門狀態、車位格子與事件日誌
        mid_panel = tk.LabelFrame(
            main,
            text=" 柵門狀態與車位看板 ",
            font=("Microsoft JhengHei UI", 11, "bold"),
            fg="#e5e7eb",
            bg="#1f2937",
            padx=14,
            pady=12,
        )
        mid_panel.grid(row=0, column=1, sticky="nsew", padx=4)

        self.gate_label = tk.Label(
            mid_panel,
            text="柵門狀態：CLOSED（關閉）",
            font=("Microsoft JhengHei UI", 12, "bold"),
            fg="#fca5a5",
            bg="#450a0a",
            pady=10,
        )
        self.gate_label.pack(fill="x", pady=(0, 10))

        spots_frame = tk.Frame(mid_panel, bg="#1f2937")
        spots_frame.pack(fill="x", pady=(0, 10))
        self.spot_labels = []
        for i in range(MAX_CAPACITY):
            lbl = tk.Label(
                spots_frame,
                text=f"P{i + 1:02d}\n空位",
                font=("Microsoft JhengHei UI", 9, "bold"),
                fg="#d1d5db",
                bg="#065f46",
                width=9,
                height=2,
                relief="ridge",
                bd=1,
            )
            lbl.grid(row=i // 2, column=i % 2, padx=3, pady=3, sticky="ew")
            self.spot_labels.append(lbl)
        spots_frame.columnconfigure(0, weight=1)
        spots_frame.columnconfigure(1, weight=1)

        tk.Label(
            mid_panel,
            text="閘道事件紀錄：",
            font=("Microsoft JhengHei UI", 10),
            fg="#f3f4f6",
            bg="#1f2937",
            anchor="w",
        ).pack(fill="x")

        self.log_text = tk.Text(
            mid_panel,
            height=9,
            font=("Consolas", 9),
            bg="#030712",
            fg="#e5e7eb",
            state="disabled",
        )
        self.log_text.pack(fill="both", expand=True, pady=(4, 0))

        # 右欄：場內車輛清單與結算明細
        right_panel = tk.LabelFrame(
            main,
            text=" 場內車輛與結算明細 ",
            font=("Microsoft JhengHei UI", 11, "bold"),
            fg="#e5e7eb",
            bg="#1f2937",
            padx=14,
            pady=12,
        )
        right_panel.grid(row=0, column=2, sticky="nsew", padx=(8, 0))

        columns = ("plate", "entry_time")
        self.tree = ttk.Treeview(right_panel, columns=columns, show="headings", height=11)
        self.tree.heading("plate", text="車牌號碼")
        self.tree.heading("entry_time", text="進場時間")
        self.tree.column("plate", width=115, anchor="center")
        self.tree.column("entry_time", width=165, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        tk.Label(
            right_panel,
            text="最新出場結算明細：",
            font=("Microsoft JhengHei UI", 10, "bold"),
            fg="#f3f4f6",
            bg="#1f2937",
            anchor="w",
        ).pack(fill="x", pady=(10, 4))

        self.receipt_box = tk.Text(
            right_panel,
            height=10,
            font=("Microsoft JhengHei UI", 10),
            bg="#030712",
            fg="#fef08a",
            state="disabled",
        )
        self.receipt_box.pack(fill="both", expand=True)
        self._set_receipt(
            f"費率規則：前 {FREE_MINUTES} 分鐘免費\n"
            f"逾時扣緩衝後，未滿 1 小時以 {HOURLY_RATE} 元計費。"
        )

    def toggle_time_input(self):
        state = "normal" if self.use_custom_time.get() else "disabled"
        self.time_entry.configure(state=state)

    def snap_random_plate(self):
        plate = generate_random_plate()
        self.plate_var.set(plate)
        conf = random.uniform(96.2, 99.8)
        self.cam_box.configure(text=f"[ CAM SNAP ]\n{plate}", fg="#34d399")
        self.conf_label.configure(text=f"辨識信心度：{conf:.1f}%（隨機模擬）")

    def snap_lot_plate(self):
        if not parking_lot:
            messagebox.showinfo("提示", "目前場內沒有車輛可隨機辨識。")
            return
        plate = random.choice(list(parking_lot.keys()))
        self.plate_var.set(plate)
        conf = random.uniform(95.5, 99.6)
        self.cam_box.configure(text=f"[ CAM EXIT ]\n{plate}", fg="#60a5fa")
        self.conf_label.configure(text=f"辨識信心度：{conf:.1f}%（場內比對）")

    def on_tree_select(self, _event):
        selected = self.tree.selection()
        if selected:
            plate = self.tree.item(selected[0], "values")[0]
            self.plate_var.set(plate)

    def _get_action_timestamp(self):
        if not self.use_custom_time.get():
            return datetime.now().timestamp()
        return parse_custom_time(self.time_var.get())

    def _set_gate(self, status_text, bg_color, fg_color, auto_close_ms=1800):
        if self.gate_job:
            self.root.after_cancel(self.gate_job)
            self.gate_job = None
        self.gate_label.configure(text=status_text, bg=bg_color, fg=fg_color)
        if auto_close_ms:
            self.gate_job = self.root.after(
                auto_close_ms,
                lambda: self.gate_label.configure(
                    text="柵門狀態：CLOSED（關閉）", bg="#450a0a", fg="#fca5a5"
                ),
            )

    def _append_log(self, msg):
        now_str = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{now_str}] {msg}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_receipt(self, text):
        self.receipt_box.configure(state="normal")
        self.receipt_box.delete("1.0", "end")
        self.receipt_box.insert("1.0", text)
        self.receipt_box.configure(state="disabled")

    def handle_entry(self):
        plate = self.plate_var.get().strip().upper()
        if not plate:
            messagebox.showwarning("輸入錯誤", "請先輸入或隨機產生車牌號碼。")
            return

        if len(parking_lot) >= MAX_CAPACITY:
            self._append_log(f"[阻擋] {plate} 嘗試入場，但車位已滿。")
            messagebox.showwarning("車位已滿", "目前車位已滿，阻擋入場！")
            return

        if plate in parking_lot:
            entry_str = datetime.fromtimestamp(parking_lot[plate]).strftime("%Y-%m-%d %H:%M:%S")
            self._append_log(f"[阻擋] {plate} 重複入場（已於 {entry_str} 進場）。")
            messagebox.showwarning("重複入場", f"車牌 {plate} 已在場內，禁止重複入場！")
            return

        try:
            entry_time = self._get_action_timestamp()
        except ValueError as exc:
            messagebox.showerror("時間格式錯誤", str(exc))
            return

        parking_lot[plate] = entry_time
        entry_str = datetime.fromtimestamp(entry_time).strftime("%Y-%m-%d %H:%M:%S")
        self.cam_box.configure(text=f"[ CAM-IN ]\n{plate}", fg="#34d399")
        self._set_gate(f"柵門狀態：OPENING -> OPEN（{plate} 進場）", "#065f46", "#d1fae5")
        self._append_log(f"[入場成功] {plate} | {entry_str}")
        self.plate_var.set("")
        self.refresh_all()

    def handle_exit(self):
        plate = self.plate_var.get().strip().upper()
        if not plate:
            messagebox.showwarning("輸入錯誤", "請先輸入或選擇要出場的車牌號碼。")
            return

        if plate not in parking_lot:
            self._append_log(f"[阻擋] {plate} 不在場內，禁止出場。")
            messagebox.showwarning("不在場內", f"找不到車牌 {plate} 的進場紀錄，阻擋出場！")
            return

        entry_time = parking_lot[plate]
        try:
            exit_time = self._get_action_timestamp()
        except ValueError as exc:
            messagebox.showerror("時間格式錯誤", str(exc))
            return

        if exit_time < entry_time:
            messagebox.showwarning("時間提醒", "出場時間早於進場時間，停車時數將以 0 秒計算。")

        duration_sec = max(0, exit_time - entry_time)
        mins, secs = divmod(int(duration_sec), 60)
        hours, mins = divmod(mins, 60)
        fee = calculate_fee(duration_sec)

        parking_lot.pop(plate)
        history_logs.append(
            {
                "plate": plate,
                "entry_time": entry_time,
                "exit_time": exit_time,
                "duration_sec": duration_sec,
                "fee": fee,
            }
        )

        entry_str = datetime.fromtimestamp(entry_time).strftime("%Y-%m-%d %H:%M:%S")
        exit_str = datetime.fromtimestamp(exit_time).strftime("%Y-%m-%d %H:%M:%S")
        receipt = (
            f"車牌號碼：{plate}\n"
            f"進場時間：{entry_str}\n"
            f"出場時間：{exit_str}\n"
            f"停車時間：{hours} 小時 {mins} 分 {secs} 秒\n"
            f"應繳金額：{fee} 元"
        )
        self._set_receipt(receipt)
        self.cam_box.configure(text=f"[ CAM-OUT ]\n{plate}", fg="#60a5fa")
        self._set_gate(f"柵門狀態：OPENING -> OPEN（{plate} 出場）", "#1d4ed8", "#dbeafe")
        self._append_log(f"[出場結算] {plate} | {hours}h{mins}m{secs}s | {fee} 元")
        self.plate_var.set("")
        self.refresh_all()

    def refresh_all(self):
        used = len(parking_lot)
        revenue = sum(item["fee"] for item in history_logs)
        self.kpi_label.configure(
            text=f"剩餘車位：{MAX_CAPACITY - used}/{MAX_CAPACITY} | 已結算：{len(history_logs)} 筆 | 累計金額：{revenue} 元"
        )

        plates = list(parking_lot.keys())
        for i, lbl in enumerate(self.spot_labels):
            if i < len(plates):
                lbl.configure(text=f"P{i + 1:02d}\n{plates[i]}", bg="#991b1b", fg="#fef2f2")
            else:
                lbl.configure(text=f"P{i + 1:02d}\n空位", bg="#065f46", fg="#d1fae5")

        for item in self.tree.get_children():
            self.tree.delete(item)
        for plate, entry_time in parking_lot.items():
            t_str = datetime.fromtimestamp(entry_time).strftime("%Y-%m-%d %H:%M:%S")
            self.tree.insert("", "end", values=(plate, t_str))


def main():
    root = tk.Tk()
    app = SmartParkingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()