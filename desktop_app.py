#!/usr/bin/env python3
"""
视频一键通 — macOS 桌面应用入口
使用 pywebview 嵌入 Gradio Web UI，打包为原生 macOS .app
"""
import os
import sys
import time
import threading
import subprocess
import signal

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_DIR)

# 确保输出目录存在
for d in ["output", "output/final", "output/audio", "cookies"]:
    os.makedirs(os.path.join(PROJECT_DIR, d), exist_ok=True)


def start_gradio_server(port=7890):
    """在后台线程启动 Gradio 服务"""
    from app import create_ui

    demo = create_ui()
    demo.queue(max_size=10)

    print(f"[Server] 启动 Gradio 服务于 http://127.0.0.1:{port}")
    demo.launch(
        server_name="127.0.0.1",
        server_port=port,
        share=False,
        show_error=True,
        prevent_thread_lock=True,
        quiet=True,
    )
    print(f"[Server] Gradio 服务已就绪")


def open_native_window():
    """使用 pywebview 打开原生窗口"""
    import webview

    # 等待 Gradio 服务启动
    time.sleep(2)

    title = "视频一键通 — AI数字人口播"
    url = "http://127.0.0.1:7890"

    print(f"[App] 打开原生窗口: {title}")
    webview.create_window(
        title=title,
        url=url,
        width=1280,
        height=900,
        min_size=(1024, 700),
        resizable=True,
        fullscreen=False,
    )
    webview.start(gui="cocoa", debug=False)
    print("[App] 窗口已关闭")


def main():
    print("=" * 50)
    print("   🎬 视频一键通 — macOS 桌面版")
    print("=" * 50)

    # 启动 Gradio 服务（后台线程）
    server_thread = threading.Thread(target=start_gradio_server, args=(7890,), daemon=True)
    server_thread.start()

    # 打开原生窗口
    try:
        open_native_window()
    except ImportError:
        # 如果没有 pywebview，回退到浏览器
        import webbrowser
        print("[App] pywebview 未安装，使用浏览器打开...")
        time.sleep(3)
        webbrowser.open("http://127.0.0.1:7890")
        print("[App] 已在浏览器中打开，按 Ctrl+C 退出")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

    print("[App] 视频一键通已退出")


if __name__ == "__main__":
    main()
