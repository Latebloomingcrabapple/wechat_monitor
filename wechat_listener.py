"""微信消息监听模块 — 通过 wcferry 监听收款消息。"""

import queue
import re
import threading
import xml.etree.ElementTree as ET


def _parse_payment_xml(xml_str: str) -> dict | None:
    """从微信支付消息 XML 中提取金额和备注。"""
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return None

    amount = None
    remark = ""

    for tag in ("feedesc", ".//feedesc"):
        node = root.find(tag)
        if node is not None and node.text:
            amount = re.sub(r"[￥¥]", "", node.text).strip()
            break

    for tag in ("pay_memo", ".//pay_memo"):
        node = root.find(tag)
        if node is not None and node.text:
            remark = node.text.strip()
            break

    if amount is None:
        return None
    return {"amount": amount, "remark": remark}


def start_listener(msg_queue: queue.Queue) -> threading.Thread:
    """启动后台线程：连接微信 → 监听收款消息。

    通过 msg_queue 发送:
      {"type": "connected"}
      {"type": "connection_failed", "text": "..."}
      {"type": "payment", "amount": "...", "remark": "..."}
    """
    def _run():
        # 1) 导入 wcferry
        try:
            from wcferry import Wcf
        except ImportError:
            msg_queue.put({
                "type": "connection_failed",
                "text": "wcferry 库未安装，请先 pip install wcferry",
            })
            return

        # 2) 连接微信
        try:
            wcf = Wcf()
        except Exception as e:
            msg_queue.put({
                "type": "connection_failed",
                "text": f"连接失败: {e}",
            })
            return

        # 3) 检查登录
        try:
            if not wcf.is_login():
                msg_queue.put({
                    "type": "connection_failed",
                    "text": "微信未登录，请先在电脑微信扫码登录后重试",
                })
                return
        except Exception:
            pass  # 某些版本无此方法，继续尝试

        msg_queue.put({"type": "connected"})

        # 4) 开始监听
        wcf.enable_receiving_msg()
        while wcf.is_receiving_msg():
            try:
                msg = wcf.get_msg()
            except Exception:
                continue

            sender = getattr(msg, "sender", "") or ""
            if "weixin" not in sender and "wxpay" not in sender:
                continue

            content = getattr(msg, "content", "") or ""
            result = _parse_payment_xml(content)
            if result:
                msg_queue.put({
                    "type": "payment",
                    "amount": result["amount"],
                    "remark": result["remark"],
                })

    t = threading.Thread(target=_run, daemon=True, name="wechat-listener")
    t.start()
    return t
