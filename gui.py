"""图形界面模块 — 登录页 + 主监控页 + 设置对话框。"""

import queue
import tkinter as tk
from tkinter import ttk, messagebox

from storage import save_record
from settings import (
    load_settings, save_settings,
    set_auto_start, is_auto_start_enabled,
)

# ── 颜色常量 ───────────────────────────────────────────
_GREEN = "#07C160"
_BG = "#f5f5f5"
_TEXT = "#333333"
_SUB = "#888888"
_WARN = "#e67e22"


class App(tk.Tk):
    def __init__(self, msg_queue: queue.Queue, history: list[dict]):
        super().__init__()
        self.title("微信收款助手")
        self.geometry("720x540")
        self.configure(bg=_BG)
        self.msg_queue = msg_queue
        self.history = history

        # 状态
        self.login_frame: tk.Frame | None = None
        self.main_frame: tk.Frame | None = None
        self.tree: ttk.Treeview | None = None
        self.status_var = tk.StringVar(value="微信状态: 未连接")
        self.login_status_var = tk.StringVar(value="")
        self.connect_btn: tk.Button | None = None
        self.scan_canvas: tk.Canvas | None = None
        self._scan_y = 10
        self._scan_dir = 1

        self._show_login_page()
        self._poll_queue()

    # ================================================================
    #                        登  录  页
    # ================================================================
    def _show_login_page(self):
        if self.main_frame:
            self.main_frame.destroy()
            self.main_frame = None

        self.login_frame = tk.Frame(self, bg=_BG)
        self.login_frame.pack(fill=tk.BOTH, expand=True)

        # 居中容器
        center = tk.Frame(self.login_frame, bg=_BG)
        center.place(relx=0.5, rely=0.45, anchor=tk.CENTER)

        # 标题
        tk.Label(
            center, text="微信收款助手", bg=_BG, fg=_TEXT,
            font=("Microsoft YaHei UI", 22, "bold"),
        ).pack(pady=(0, 24))

        # 扫码框（Canvas 绘制）
        self.scan_canvas = tk.Canvas(
            center, width=200, height=200, bg="white",
            highlightthickness=1, highlightbackground="#ddd",
        )
        self.scan_canvas.pack(pady=(0, 16))
        self._draw_scan_frame()
        self._animate_scan_line()

        # 提示文字
        tk.Label(
            center, text="请打开电脑微信，使用手机扫码登录", bg=_BG, fg=_SUB,
            font=("Microsoft YaHei UI", 11),
        ).pack(pady=(0, 6))

        # IP 警告
        tk.Label(
            center, text="⚠  请勿频繁更换 IP 地址，以免账号受限", bg=_BG, fg=_WARN,
            font=("Microsoft YaHei UI", 10),
        ).pack(pady=(0, 20))

        # 按钮区
        btn_frame = tk.Frame(center, bg=_BG)
        btn_frame.pack(pady=(0, 8))

        self.connect_btn = tk.Button(
            btn_frame, text="  连接微信  ", bg=_GREEN, fg="white",
            activebackground="#05a550", activeforeground="white",
            font=("Microsoft YaHei UI", 12), relief=tk.FLAT,
            cursor="hand2", command=self._on_connect,
        )
        self.connect_btn.pack(side=tk.LEFT, padx=6)

        tk.Button(
            btn_frame, text="跳过，手动录入", bg=_BG, fg=_SUB,
            activebackground=_BG, font=("Microsoft YaHei UI", 10),
            relief=tk.FLAT, cursor="hand2", command=self._on_skip,
        ).pack(side=tk.LEFT, padx=6)

        # 连接状态
        tk.Label(
            center, textvariable=self.login_status_var, bg=_BG, fg=_SUB,
            font=("Microsoft YaHei UI", 9),
        ).pack(pady=(4, 12))

        # 设置入口
        tk.Button(
            center, text="⚙  设置", bg=_BG, fg=_SUB,
            activebackground=_BG, font=("Microsoft YaHei UI", 9),
            relief=tk.FLAT, cursor="hand2", command=self._show_settings,
        ).pack()

    # ── 扫码框绘制 ──────────────────────────────────────
    def _draw_scan_frame(self):
        c = self.scan_canvas
        sz, cl, cw = 200, 30, 3
        for x, y, dx, dy in [
            (2, 2, 1, 1), (sz - 2, 2, -1, 1),
            (2, sz - 2, 1, -1), (sz - 2, sz - 2, -1, -1),
        ]:
            c.create_line(x, y, x + dx * cl, y, fill=_GREEN, width=cw)
            c.create_line(x, y, x, y + dy * cl, fill=_GREEN, width=cw)
        c.create_text(100, 85, text="微信", fill=_GREEN,
                       font=("Microsoft YaHei UI", 22, "bold"))
        c.create_text(100, 120, text="扫码登录", fill=_SUB,
                       font=("Microsoft YaHei UI", 11))

    def _animate_scan_line(self):
        if not self.login_frame or not self.login_frame.winfo_exists():
            return
        c = self.scan_canvas
        c.delete("scanline")
        c.create_line(10, self._scan_y, 190, self._scan_y,
                       fill=_GREEN, width=2, tags="scanline")
        self._scan_y += self._scan_dir * 2
        if self._scan_y >= 190:
            self._scan_dir = -1
        elif self._scan_y <= 10:
            self._scan_dir = 1
        self.after(30, self._animate_scan_line)

    # ── 登录页操作 ──────────────────────────────────────
    def _on_connect(self):
        self.connect_btn.configure(state=tk.DISABLED, text="  连接中…  ")
        self.login_status_var.set("正在连接微信客户端…")
        # 通过队列告诉 main 启动监听
        self.msg_queue.put({"type": "_start_listener"})

    def _on_skip(self):
        self.status_var.set("微信状态: 未连接（手动录入模式）")
        self._switch_to_main()

    # ================================================================
    #                        主  监  控  页
    # ================================================================
    def _switch_to_main(self):
        if self.login_frame:
            self.login_frame.destroy()
            self.login_frame = None

        self.main_frame = tk.Frame(self, bg=_BG)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self._build_status_bar()
        self._build_table()
        self._build_input_area()

        # 加载历史
        for rec in self.history:
            self._insert_record(rec, top=False)

    def _build_status_bar(self):
        bar = tk.Frame(self.main_frame, bg="white", bd=0)
        bar.pack(fill=tk.X)

        tk.Label(
            bar, textvariable=self.status_var, anchor=tk.W,
            bg="white", fg=_TEXT, padx=10, pady=6,
            font=("Microsoft YaHei UI", 10),
        ).pack(side=tk.LEFT)

        tk.Button(
            bar, text="⚙ 设置", bg="white", fg=_SUB,
            activebackground="white", font=("Microsoft YaHei UI", 9),
            relief=tk.FLAT, cursor="hand2", command=self._show_settings,
        ).pack(side=tk.RIGHT, padx=8)

    def _build_table(self):
        cols = ("time", "amount", "remark")
        frame = tk.Frame(self.main_frame)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6, 0))

        self.tree = ttk.Treeview(frame, columns=cols, show="headings",
                                  selectmode="browse")
        self.tree.heading("time", text="时间")
        self.tree.heading("amount", text="金额")
        self.tree.heading("remark", text="备注")
        self.tree.column("time", width=160, anchor=tk.CENTER)
        self.tree.column("amount", width=100, anchor=tk.E)
        self.tree.column("remark", width=320, anchor=tk.W)

        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_input_area(self):
        frame = tk.Frame(self.main_frame, bg=_BG)
        frame.pack(fill=tk.X, padx=8, pady=8)

        tk.Label(frame, text="金额:", bg=_BG).pack(side=tk.LEFT)
        self.amount_entry = tk.Entry(frame, width=12)
        self.amount_entry.pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(frame, text="备注:", bg=_BG).pack(side=tk.LEFT)
        self.remark_entry = tk.Entry(frame, width=30)
        self.remark_entry.pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(frame, text="添加", command=self._on_add).pack(side=tk.LEFT)
        self.remark_entry.bind("<Return>", lambda _: self._on_add())

    # ── 主页操作 ────────────────────────────────────────
    def _on_add(self):
        amount = self.amount_entry.get().strip()
        remark = self.remark_entry.get().strip()
        if not amount:
            messagebox.showwarning("提示", "请输入金额")
            return
        try:
            float(amount)
        except ValueError:
            messagebox.showwarning("提示", "金额必须为数字")
            return

        rec = save_record(amount, remark)
        self._insert_record(rec)
        self.amount_entry.delete(0, tk.END)
        self.remark_entry.delete(0, tk.END)
        self.amount_entry.focus_set()

    def _insert_record(self, rec: dict, top: bool = True):
        if self.tree is None:
            return
        vals = (rec["time"], rec["amount"], rec["remark"])
        if top:
            self.tree.insert("", 0, values=vals)
        else:
            self.tree.insert("", tk.END, values=vals)

    # ================================================================
    #                        设  置  对  话  框
    # ================================================================
    def _show_settings(self):
        dlg = tk.Toplevel(self)
        dlg.title("设置")
        dlg.geometry("320x160")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()

        body = tk.Frame(dlg, padx=20, pady=20)
        body.pack(fill=tk.BOTH, expand=True)

        # 开机自启动
        auto_var = tk.BooleanVar(value=is_auto_start_enabled())
        tk.Checkbutton(
            body, text="开机自动启动", variable=auto_var,
            font=("Microsoft YaHei UI", 11),
        ).pack(anchor=tk.W, pady=(0, 20))

        # 按钮
        btn_frame = tk.Frame(body)
        btn_frame.pack(anchor=tk.E)

        def _save():
            enable = auto_var.get()
            ok = set_auto_start(enable)
            if not ok and enable:
                messagebox.showinfo("提示", "设置自启动需要在 Windows 系统上运行")
            settings = load_settings()
            settings["auto_start"] = enable
            save_settings(settings)
            dlg.destroy()

        tk.Button(btn_frame, text="保存", width=8, command=_save).pack(
            side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="关闭", width=8,
                   command=dlg.destroy).pack(side=tk.LEFT, padx=4)

    # ================================================================
    #                        队  列  轮  询
    # ================================================================
    def _poll_queue(self):
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                t = msg.get("type")
                if t == "connected":
                    self.status_var.set("微信状态: 已连接")
                    if self.login_frame:
                        self._switch_to_main()
                elif t == "connection_failed":
                    if self.login_frame and self.connect_btn:
                        self.connect_btn.configure(
                            state=tk.NORMAL, text="  重新连接  ")
                    self.login_status_var.set(msg.get("text", "连接失败"))
                elif t == "status":
                    self.status_var.set(msg["text"])
                    self.login_status_var.set(msg["text"])
                elif t == "payment":
                    rec = save_record(msg["amount"], msg["remark"])
                    self._insert_record(rec)
        except queue.Empty:
            pass
        self.after(200, self._poll_queue)
