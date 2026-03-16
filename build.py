"""一键打包脚本 — 在 Windows 上运行: python build.py"""

import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 确保依赖已安装
subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

# PyInstaller 打包
subprocess.check_call([
    sys.executable, "-m", "PyInstaller",
    "--onefile",
    "--windowed",
    "--name", "微信收款助手",
    "--clean",
    "main.py",
])

print("\n打包完成！exe 文件在 dist/微信收款助手.exe")
