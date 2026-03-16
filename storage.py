"""数据存储模块 — 每笔收款保存为 txt，启动时加载历史记录。"""

import os
import re
import sys
from datetime import datetime

# PyInstaller --onefile 时 __file__ 指向临时目录，需用 sys.executable
if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(_BASE_DIR, "data")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def save_record(amount: str, remark: str, dt: datetime | None = None) -> dict:
    """保存一条收款记录，返回 dict{time, amount, remark, path}。"""
    _ensure_data_dir()
    if dt is None:
        dt = datetime.now()

    time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
    fname = f"{dt.strftime('%Y%m%d_%H%M%S')}_{amount}.txt"
    path = os.path.join(DATA_DIR, fname)

    content = f"时间: {time_str}\n金额: {amount}\n备注: {remark}\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    return {"time": time_str, "amount": amount, "remark": remark, "path": path}


def load_history() -> list[dict]:
    """扫描 data/ 目录加载所有历史记录，按时间倒序返回。"""
    _ensure_data_dir()
    records = []
    pattern = re.compile(r"^(\d{8}_\d{6})_(.+)\.txt$")

    for fname in os.listdir(DATA_DIR):
        m = pattern.match(fname)
        if not m:
            continue
        path = os.path.join(DATA_DIR, fname)
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.read().strip().splitlines()
            rec = {"time": "", "amount": "", "remark": "", "path": path}
            for line in lines:
                if line.startswith("时间:"):
                    rec["time"] = line.split(":", 1)[1].strip()
                elif line.startswith("金额:"):
                    rec["amount"] = line.split(":", 1)[1].strip()
                elif line.startswith("备注:"):
                    rec["remark"] = line.split(":", 1)[1].strip()
            records.append(rec)
        except Exception:
            continue

    # 按时间倒序
    records.sort(key=lambda r: r["time"], reverse=True)
    return records
