# 黎安通从零上线手册

适用于 Windows、VS Code 和 PowerShell。一名队员按下列顺序完成首次部署，另一所学校的同学用手机验收。最终保留两个网址：**GitHub 仓库首页**供评委看代码，**公开 HTTPS Demo 首页**填入报名表。操作时请以自己账号控制台显示的地域、套餐和域名条件为准。

## 1. 在 GitHub 建一个空仓库

1. 登录 GitHub，打开新建仓库页面。若由团队组织管理，先在 **Owner** 里选该组织；个人账号也可以担任所有者。[新建仓库](https://github.com/new)
2. **Repository name** 填 `lian-buddy`，可见性选 **Public**。README、.gitignore 和 License 都选择不在网页初始化，本项目已经有这三个文件。
3. 点 **Create repository**。在 **Quick setup** 选 **HTTPS**，复制以 `.git` 结尾的地址，留到第 4 节使用。[GitHub 官方导入指南](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

## 2. 用 VS Code 在本机跑通

打开 VS Code → **文件 → 打开文件夹**，选择桌面上的 **校园共创**。左侧应能直接看见 `app.py`、`Dockerfile` 和 `knowledge`。点 **终端 → 新建终端**，终端类型选 **PowerShell**。在这里运行：

```powershell
py -3.12 --version
git --version
Test-Path -LiteralPath .\app.py
```

预期依次显示 Python 3.12 的版本、Git 版本和 `True`。新电脑缺少工具时，先安装 Python 3.12（含 Windows Python Launcher）和 Git for Windows，再重新打开 VS Code 终端。[Python Windows 下载](https://www.python.org/downloads/windows/) · [Git for Windows](https://gitforwindows.org/)

```powershell
if (!(Test-Path -LiteralPath .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

等测试显示 `OK`，最后一行会启动服务并占用终端。打开本机首页，输入 **我的证丢了**，应看到追问证件种类。再点 **新问题**，输入 **My friend is unconscious**，应先看到 120 急救提示；测试时只观察按钮。以上均可在 Key 留空时完成。[打开本机首页](http://127.0.0.1:8080/)

## 3. 配置 DeepSeek，并验证一次真实问答

1. 登录 DeepSeek 开放平台，进入 **API keys → 创建 API key**，可命名为 `lian-buddy-demo`。确认账户有可调用额度。在 VS Code 左侧打开本机 `.env`，只把密钥粘贴到 `DEEPSEEK_API_KEY=` 的等号后，保存。`DEEPSEEK_MODEL` 可保留示例默认值。请始终让 `.env.example` 的 Key 一栏保持空白。[DeepSeek API Keys](https://platform.deepseek.com/api_keys) · [官方接口说明](https://api-docs.deepseek.com/)
2. 仓库已附带经公开原文核验的办事条目。首次测试可选宿舍报修，用北语海南校区指南核对窗口和咨询电话。新增资料按模板标明来源、日期和适用范围。[各校资料索引](school-sources.md) · [知识模板](../knowledge/_template.md)
3. 在运行服务的终端按 **Ctrl+C**，重新输入 `.\.venv\Scripts\python.exe app.py`。服务在启动时读取知识文件和本地环境配置。
4. 刷新网页，选择 **宿舍报修** 再点 **发送**，核对窗口、来源标题和日期。接着问某校的学生证补办，按提示补充学校，并确认来源属于该校。

## 4. 只把公开项目文件推到 GitHub

在 VS Code 点终端右上角 **＋** 新开一个 PowerShell。以下是本项目第一次推送到空仓库的流程；若本地已建仓，先运行 `git status` 和 `git remote -v` 核对当前分支及仓库地址，然后沿用它们。

```powershell
git init -b main
git add -- .gitignore .dockerignore .env.example Dockerfile LICENSE README.md requirements.txt
git add -- app.py check_deepseek.py deepseek_client.py retrieval.py safeguards.py language_support.py
git add -- static prompts knowledge locales tests docs
git diff --cached --name-only
git check-ignore -- .env
```

最后一行应显示 `.env`，表示忽略规则已生效。检查前一行的待提交列表：应有空 Key 的 `.env.example`、本次手册和代码，私钥、本机 `.env`、虚拟环境、内部参赛 Word 手册均应留在本机。若暂存列表意外出现真实 `.env`，先运行 `git rm --cached -- .env`，保留本机文件后再检查。已经公开过的 Key 应在 DeepSeek 平台撤销并更换。

```powershell
git commit -m "Publish Li'an Buddy campus assistant prototype"
$repoUrl = Read-Host '粘贴 GitHub 空仓库的 HTTPS 地址'
git remote add origin $repoUrl
git remote -v
git push -u origin main
```

如果提交时出现 `Author identity unknown`，执行下面两行，按提示输入团队成员希望公开在提交记录中的名字和邮箱（可用 GitHub 提供的 noreply 地址），然后重试提交。首次推送如弹出浏览器登录窗口，使用有该仓库写权限的 GitHub 账号登录即可。

```powershell
git config --local user.name (Read-Host '提交署名')
git config --local user.email (Read-Host '提交邮箱')
```

**完成标志**：刷新 GitHub 仓库网页，可以看到 README、Dockerfile 和知识文件；从 **Code → HTTPS** 还能复制仓库地址。另两名队员若需推送，在仓库 **Settings → Collaborators**（组织仓库可能显示团队选项）中邀请他们。后续修改知识条目后，提交改过的文件并 `git push`。

## 5. 在腾讯云 CloudBase 云托管部署

这条路线由平台从公开 GitHub 仓库构建容器，本机无需安装 Docker。先登录云开发控制台，选择或创建中国大陆地域的环境，查看开通页面显示的费用及云托管权益。进入该环境的 **云托管**，创建服务，选择 **通过公开 Git 仓库地址部署**。如已有服务，在服务详情中创建新版本。具体按钮可能随控制台版本变化。[云开发控制台](https://tcb.cloud.tencent.com/) · [官方部署方式与参数](https://docs.cloudbase.net/run/deploy/deploy/introduce)

| 控制台字段 | 黎安通填写值 |
| --- | --- |
| 服务名称 | `lian-buddy`（若名称已占用，换一个可用名称） |
| 公开 Git 仓库、分支 | 粘贴第 4 节的 HTTPS 仓库地址；分支填 `main` |
| Dockerfile 目录、名称 | 项目根目录（保留默认）；名称为 `Dockerfile` |
| 容器访问端口 | `8080` |
| 启动命令 / 参数 | 留空，沿用 Dockerfile 中的 `python app.py` |
| **运行时环境变量** | 新增键 `DEEPSEEK_API_KEY`，值粘贴真实 Key；模型名需要覆盖时才设 `DEEPSEEK_MODEL` |
| 实例与公网 | 原型最大实例数设为 `1`，开启公网访问。容器已配置监听 `0.0.0.0:8080` |

点 **保存并部署**，打开构建日志。等版本运行正常；若页面有流量分配选项，让要演示的版本接收流量。打开服务 **概览** 或 **网络访问**，复制平台显示的完整 HTTPS 默认域名，在无痕窗口打开。若关闭了公网，可在 **服务详情 → 服务设置 → 网络访问** 开启。[公网访问说明](https://docs.cloudbase.net/run/deploy/networking/public)

**如果平台拉取 GitHub 失败**：可在项目终端运行下列命令，将**最近一次提交**导出到一个新的临时目录。在云托管选 **本地代码部署 → 文件夹**，上传命令最后显示的目录；端口、运行时密钥等仍按上表配置。先确认第 4 节的提交内容已经过检查。[官方本地源码部署说明](https://docs.cloudbase.net/run/deploy/deploy/deploying-source-code)

```powershell
$uploadDir = Join-Path $env:TEMP ("lian-source-" + [guid]::NewGuid())
$zipFile = "$uploadDir.zip"
git archive --format=zip -o $zipFile HEAD
if ($LASTEXITCODE -ne 0) { throw '导出失败，请确认已经完成首次提交' }
Expand-Archive -LiteralPath $zipFile -DestinationPath $uploadDir
Get-Item -LiteralPath (Join-Path $uploadDir 'Dockerfile') | Select-Object DirectoryName
```

## 6. 取得可交给评委的 HTTPS 链接

1. 默认域名用于开发测试，浏览器可能出现访问提示。准备正式参赛入口时，向学院或团队域名管理员取得可用于该大陆云服务的已备案子域名，并准备匹配的 HTTPS 证书。域名备案、接入和证书状态以当前账号的控制台为准。[腾讯云自定义域名说明](https://docs.cloudbase.net/run/deploy/networking/custom-domains)
2. 在云开发环境进入 **HTTP 网关 → 自定义域名 → 添加域名**，填写子域名、选择证书。按控制台给出的主机记录、类型和目标值，在域名托管方添加解析，等验证通过。
3. 在 **HTTP 网关 → 路由管理 → 新建**，关联资源选 **云托管**，选本次服务和域名；触发路径填 `/`，开启**路径透传**。为公开比赛 Demo 选择允许匿名访问的设置。这样首页、`/static/`、`/api/` 和 `/sources/` 都会到同一服务。
4. 在第二个 PowerShell 验证待提交的链接。粘贴 HTTPS 首页地址；第一条结果应为 `200`，第二条应为当前语言选项数 `27`。再用无痕窗口点开同一个地址确认首页实际显示黎安通。

```powershell
$demoUrl = (Read-Host '粘贴公开 HTTPS 首页地址').Trim().TrimEnd('/')
(Invoke-WebRequest -UseBasicParsing -Uri "$demoUrl/").StatusCode
$languages = Invoke-RestMethod -Uri "$demoUrl/api/languages"
$languages.Count
```

## 7. 手机 4G 验收与报名回填

让两所学校的同学各自打开手机系统浏览器（若评委可能从微信进入，再用微信测一次）。关闭 Wi-Fi、VPN 和代理，使用大陆运营商移动数据；用 4G 验收时确认状态栏显示 4G。测试时用同一个拟提交的网址和一个已核验条目。

| 操作 | 通过标准 |
| --- | --- |
| 从消息中点开 HTTPS 首页 | 无需登录或 VPN，页面、图片、语言按钮可用；记录首次打开耗时及是否出现平台中间页 |
| 选常用语言，问一条已发布的事项 | 能完成追问、看到清单或有依据的部分回答；真实请求得到结果 |
| 点“查看来源”，再点“查看来源记录” | 可看到对应文件、日期、适用范围；有公开原文时，原文链接也能打开 |
| 问一个资料未覆盖的事项 | 明确显示资料不足；页面不会给出编造的电话、时间或材料 |

每次记录“日期、学校、运营商、4G/5G、浏览器、测试事项、首页耗时、回答耗时、来源能否打开、遇到的问题”。不记录姓名、手机号或证件信息。修复后请原测试者用同一网址复测。两校记录应反映实际完成的结果。

**提交位置**：12 月 5 日报名前，把通过手机验收的 **HTTPS 首页地址**填入报名表 Demo 栏，同时替换 [README 顶部的 Demo 占位](../README.md)。12 月 7 日提交初赛作品时可另附 **GitHub 仓库首页**。12 月 18 日路演前，再从现场设备打开报名表中的原链接走一遍问答和来源。

### 常见故障

| 现象 | 下一步 |
| --- | --- |
| 本地提示找不到文件或模块 | 用 `Test-Path .\app.py` 核对终端目录，使用第 2 节的虚拟环境解释器安装依赖和启动。 |
| 网页能打开，普通提问始终“资料不足” | 用“宿舍空调坏了，怎么报修”复测。核对部署版本是否包含 knowledge 目录，条目的状态、来源日期、有效期、适用范围和搜索词是否匹配。更新后重启本地服务或重新部署。 |
| 已核验条目返回 503 | 先核对当前运行版本是否设置了后端 Key，再查 DeepSeek 额度、模型权限和云端出网情况。急救提示或首页正常不能证明模型已连通。 |
| 返回 429 | 按响应提示等待。当前实现每个连接来源每分钟限 5 次模型调用，每进程每日限 100 次；同一代理出口可能共用额度。 |
| 电脑上可以，本校以外或手机流量打不开 | 核对提交的是公网 HTTPS 首页，检查公网开关、证书和 DNS；若首页可见但提问或来源 404，检查根路径路由及路径透传。 |
| GitHub 已更新，线上还是旧答复 | 在云托管核对部署分支、提交版本及流量指向。手动部署方式需要再次构建发布。 |
