"""给浏览器用的本地 CONNECT 代理。

这台机器 hosts 把 github.com 指到了 127.0.0.1，浏览器直连必然失败。
这里在本地起一个只做转发的代理：碰到 GitHub 域名就换成已知 IP，
其余网站按正常 DNS 解析。只监听 127.0.0.1，用完即关。
"""
import select
import socket
import socketserver
import sys

PORT = 8899
MAP = {
    "github.com": "140.82.112.4",
    "www.github.com": "140.82.112.4",
    "api.github.com": "140.82.112.6",
    "codeload.github.com": "140.82.112.9",
    "gist.github.com": "140.82.112.4",
    "github.githubassets.com": "185.199.108.154",
    "collector.github.com": "140.82.112.9",
    "avatars.githubusercontent.com": "185.199.108.133",
    "raw.githubusercontent.com": "185.199.108.133",
    "objects.githubusercontent.com": "185.199.108.133",
    "user-images.githubusercontent.com": "185.199.108.133",
    "camo.githubusercontent.com": "185.199.108.133",
    "github-cloud.s3.amazonaws.com": "52.216.0.0",
}


def resolve(host: str) -> str:
    return MAP.get(host.lower(), host)


class Tunnel(socketserver.BaseRequestHandler):
    def handle(self):
        client = self.request
        client.settimeout(20)
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = client.recv(4096)
                if not chunk:
                    return
                data += chunk
                if len(data) > 65536:
                    return
            head = data.split(b"\r\n\r\n")[0].decode("latin-1")
            lines = head.split("\r\n")
            method, target, version = lines[0].split(" ")
            if method.upper() != "CONNECT":
                client.sendall(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
                return
            host, _, port = target.partition(":")
            port = int(port or 443)
            upstream = socket.create_connection((resolve(host), port), timeout=20)
        except Exception:
            try:
                client.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            except Exception:
                pass
            return

        client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        client.settimeout(None)
        upstream.settimeout(None)
        sockets = [client, upstream]
        try:
            while True:
                readable, _, errors = select.select(sockets, [], sockets, 60)
                if errors:
                    break
                if not readable:
                    continue
                for sock in readable:
                    other = upstream if sock is client else client
                    chunk = sock.recv(65536)
                    if not chunk:
                        return
                    other.sendall(chunk)
        except Exception:
            pass
        finally:
            upstream.close()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    print("CONNECT proxy on 127.0.0.1:%d" % PORT, flush=True)
    Server(("127.0.0.1", PORT), Tunnel).serve_forever()
