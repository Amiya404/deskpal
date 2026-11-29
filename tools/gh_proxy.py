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
# 每个域名给一串候选 IP，谁先连上就用谁（GitHub 的 IP 经常变，单个写死容易挂）
MAP = {
    "github.com": ["20.205.243.166", "140.82.112.4", "140.82.113.4", "140.82.114.4"],
    "www.github.com": ["20.205.243.166", "140.82.112.4"],
    "api.github.com": ["20.205.243.168", "140.82.112.6", "140.82.113.6"],
    "codeload.github.com": ["20.205.243.166", "140.82.112.9"],
    "gist.github.com": ["20.205.243.166", "140.82.112.4"],
    "github.githubassets.com": ["185.199.108.154", "185.199.109.154"],
    "collector.github.com": ["20.205.243.166"],
    "avatars.githubusercontent.com": ["185.199.108.133", "185.199.109.133"],
    "raw.githubusercontent.com": ["185.199.108.133", "185.199.109.133"],
    "objects.githubusercontent.com": ["185.199.108.133"],
    "user-images.githubusercontent.com": ["185.199.108.133"],
    "camo.githubusercontent.com": ["185.199.108.133"],
    "uploads.github.com": ["172.182.252.130"],
    "github-cloud.s3.amazonaws.com": ["52.216.0.0"],
}


def resolve(host: str):
    """返回可用的 IP 列表（先测连通性，都不行就按原样返回）。"""
    candidates = MAP.get(host.lower())
    if not candidates:
        return [host]
    for ip in candidates:
        try:
            probe = socket.create_connection((ip, 443), timeout=2.5)
            probe.close()
            return [ip] + [x for x in candidates if x != ip]
        except Exception:
            continue
    return candidates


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
            upstream = None
            for ip in resolve(host):
                try:
                    upstream = socket.create_connection((ip, port), timeout=8)
                    break
                except Exception:
                    continue
            if upstream is None:
                raise OSError("no route for %s" % host)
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
