"""微信收款助手 — 入口文件。"""

import queue

from storage import load_history
from gui import App
from wechat_listener import start_listener


def main():
    msg_queue = queue.Queue()
    history = load_history()
    app = App(msg_queue, history)

    # GUI 通过队列发 _start_listener 信号时才启动监听线程
    def _check_start():
        try:
            while True:
                msg = msg_queue.get_nowait()
                if msg.get("type") == "_start_listener":
                    # 用新队列把后续消息转发给 GUI
                    start_listener(msg_queue)
                else:
                    # 不是启动信号，放回队列让 GUI 处理
                    msg_queue.put(msg)
        except queue.Empty:
            pass
        app.after(100, _check_start)

    app.after(100, _check_start)
    app.mainloop()


if __name__ == "__main__":
    main()
