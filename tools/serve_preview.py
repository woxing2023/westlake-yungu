#!/usr/bin/env python3
"""Serve the self-contained model preview, bound to localhost by default."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import mimetypes
import webbrowser


def main():
    parser = argparse.ArgumentParser(description="西湖大学云谷校园模型本地查看器")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1", help="默认只监听本机；局域网分享可设为 0.0.0.0")
    parser.add_argument("--open", action="store_true", help="自动打开默认浏览器")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    mimetypes.add_type("model/gltf-binary", ".glb")
    mimetypes.add_type("text/javascript", ".js")
    server = ThreadingHTTPServer((args.host, args.port), partial(SimpleHTTPRequestHandler, directory=str(root)))
    url = f"http://{'127.0.0.1' if args.host == '0.0.0.0' else args.host}:{server.server_port}/preview/"
    print(f"云谷校园查看器：{url}", flush=True)
    if not (root / "model" / "westlake_yungu.glb").is_file():
        print("提示：model/westlake_yungu.glb 尚未生成；页面会提示模型未就绪。", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止查看器。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
