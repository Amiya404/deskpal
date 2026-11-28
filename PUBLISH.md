# 发布与更新

## 仓库

<https://github.com/Amiya404/deskpal>（public，默认分支 `main`）

## 以后怎么更新

改了 `pet.py` 或皮肤之后，两种方式二选一：

**A. 用项目自带的上传脚本（不依赖 git）**

```bat
set GITHUB_TOKEN=你的token
python tools\upload_fast.py
```

脚本会读 `tools/upload_fast.py` 顶部写死的 `OWNER/REPO`，把整个目录打成一次提交。
token 需要：`Contents: Read and write`（首次建仓还要 `Administration: Read and write`）。

**B. 普通 git**

```bat
git add .
git commit -m "feat: xxx"
git push
```

## 网络受限时

这台机器 `hosts` 把 `github.com` 指到了 `127.0.0.1`，直连必然失败。两个绕法：

1. **给浏览器开小代理**：`python tools/gh_proxy.py`，然后
   `msedge --proxy-server=http://127.0.0.1:8899`
2. **给脚本开直连**：`tools/upload_github.py` 里用「固定 IP + SNI」访问 API，不经过 DNS。

彻底解决要管理员改 `hosts`，删掉指向 `127.0.0.1` 的那几行 github 记录。

## 注意

- `runtime/`、`dist/`、`profile-*/` 都在 `.gitignore` 里，仓库只留代码和皮肤
- 皮肤素材的授权说明见 [NOTICE.md](NOTICE.md)
- token 用完立刻吊销，不要提交到仓库里
