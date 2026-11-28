# 发布到 GitHub

## 一、先说结论

这台机器现在**推不上去**，原因有两个：

1. `hosts` 把 `github.com` / `api.github.com` 全部指到了 `127.0.0.1`，系统代理（FlClash 7890）也没开，`curl` 连百度都返回 000——等于现在是断网状态。
2. 没有你的 GitHub 凭据（PAT 或 SSH key），就算网络通了也只能读、不能推。

所以仓库我按「一条命令就能推」的标准准备好了，你按下面任一种方式发即可。

## 二、方式 A：Git 命令行（推荐）

先装 [Git for Windows](https://git-scm.com/download/win)，然后：

```bat
cd /d "<你的路径>\deskpal"
git init
git add .
git commit -m "feat: DeskPal 独立桌宠 v1.0.0"
git branch -M main

:: 先在网页上新建一个空仓库（不要勾 README / .gitignore / license）
git remote add origin https://github.com/<你的用户名>/deskpal.git
git push -u origin main
```

推送时如果卡住/超时，说明 GitHub 被墙：

```bat
git config --global http.proxy http://127.0.0.1:7890
git config --global https.proxy http://127.0.0.1:7890
```

并把代理软件切成 **全局 / TUN 模式**（规则模式下 GitHub 常被直连，直连又会撞上 hosts）。

## 三、方式 B：GitHub Desktop（不想碰命令行）

1. 装 [GitHub Desktop](https://desktop.github.com/)
2. `File → Add local repository` 选 `deskpal` 目录，它会提示 `create a repository`，点创建
3. 填提交信息 → `Publish repository`（取消勾选 "Keep this code private" 如果想公开）

## 四、方式 C：网页上传（不推荐）

仓库里 `skins/closure/frames` 有 386 个 PNG（约 71MB），网页拖拽上传一次最多 100 个文件，
得分四五批传，容易漏。除非你先把皮肤压成 release 附件，否则建议走 A 或 B。

## 五、提交前检查清单

- [ ] `.gitignore` 已排除 `runtime/`、`dist/`（仓库里不该有 200MB 的运行时）
- [ ] `NOTICE.md` 里写清楚素材来源与使用范围
- [ ] `docs/screenshot.png` 可以公开（截图里别带个人信息）
- [ ] 仓库体积约 72MB，首次 push 会慢，属正常

## 六、想让我代传的话

把这两件事准备好，我可以直接推：

1. 代理切全局，确认 `curl -x http://127.0.0.1:7890 https://api.github.com/` 能通
2. 给一个 **Fine-grained token**（只勾这一个仓库的 `Contents: Read and write`），用完记得吊销

token 属于敏感信息，不想给也完全正常——按方式 A/B 自己推更稳。
