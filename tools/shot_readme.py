"""极简 Markdown → HTML（够 README 用），再让 Edge 无头截图。"""
import html
import os
import re
import subprocess

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
MD = os.path.join(BASE, "README.md")
HTML = os.path.join(BASE, "tools", "_readme.html")
PNG = os.path.join(BASE, "docs", "readme_preview.png")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\b(https?://[^\s<]+)", r'<a href="\1">\1</a>', text)
    return text


def image(m):
    src = m.group(1)
    if src.startswith("docs/"):
        src = "file:///" + os.path.join(BASE, src).replace("\\", "/")
    return '<img src="%s"%s>' % (src, m.group(2) or "")


def render(md):
    out = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
            continue

        if stripped.startswith("<"):
            # 原样放行 HTML（img/p/table 之类）
            buf = [line]
            i += 1
            while i < len(lines) and lines[i].strip():
                buf.append(lines[i])
                i += 1
            block = "\n".join(buf)
            block = re.sub(r'<img src="([^"]+)"([^>]*)>', image, block)
            block = re.sub(r"docs/([A-Za-z0-9_./-]+)", lambda m2: "file:///" + os.path.join(BASE, "docs", m2.group(1)).replace("\\", "/"), block)
            out.append(block)
            continue

        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append("<li>%s</li>" % inline(lines[i].strip()[2:]))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
            continue

        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) >= 2 and set(rows[1][0]) <= set("-: "):
                head, body = rows[0], rows[2:]
                t = ["<table><thead><tr>"]
                t += ["<th>%s</th>" % inline(c) for c in head]
                t.append("</tr></thead><tbody>")
                for r in body:
                    t.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
                t.append("</tbody></table>")
                out.append("".join(t))
            else:
                out.append("<table>%s</table>" % "".join(
                    "<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in rows))
            continue

        out.append("<p>%s</p>" % inline(stripped))
        i += 1
    return "\n".join(out)


css = """
body { margin:0; padding:32px 44px; font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
       font-size:16px; line-height:1.65; color:#1f2328; background:#fff; width:960px; }
h1 { font-size:2em; border-bottom:1px solid #d1d9e0; padding-bottom:.3em; margin:0 0 16px; }
h2 { font-size:1.5em; border-bottom:1px solid #d1d9e0; padding-bottom:.3em; margin:28px 0 12px; }
a { color:#0969da; text-decoration:none; }
img { max-width:100%; vertical-align:middle; }
p { margin:12px 0; }
code { background:#f6f8fa; padding:.2em .4em; border-radius:6px; font-size:85%; }
table { border-collapse:collapse; margin:14px 0; }
th,td { border:1px solid #d1d9e0; padding:6px 13px; text-align:left; }
th { background:#f6f8fa; }
hr { border:0; border-top:1px solid #d1d9e0; margin:24px 0; }
ul { margin:10px 0 10px 0; padding-left:26px; }
li { margin:4px 0; }
"""

body = render(open(MD, encoding="utf-8").read())
open(HTML, "w", encoding="utf-8").write(
    "<!doctype html><html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>"
    % (css, body)
)

cmd = [
    EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
    "--user-data-dir=%s" % os.path.join(BASE, "profile-shot"),
    "--window-size=1000,2600",
    "--screenshot=%s" % PNG,
    "file:///%s" % HTML.replace("\\", "/"),
]
res = subprocess.run(cmd, capture_output=True, timeout=180)
print("edge rc", res.returncode, res.stderr.decode("utf-8", "replace")[-300:])
print("png", os.path.getsize(PNG) if os.path.isfile(PNG) else "MISSING")
