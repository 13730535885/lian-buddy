# 黎安通 · Li’an Buddy

面向海南陵水黎安国际教育创新试验区新生和国际学生的多语言校园办事助手。学生可以用自己的语言问“要带什么、去哪办、找谁确认”，从办理清单直接查看依据和更新日期。

A multilingual campus guide for new and international students in Hainan’s Lingshui Li’an International Education Innovation Pilot Zone. Ask what to bring, where to go and whom to contact. Each published checklist links back to its source record.

**公开 Demo / Public demo**　[待填写 / Pending deployment and mainland mobile testing]

[中文介绍](#zh) · [English overview](#en) · [本地运行 / Quick start](#run) · [部署 / Deploy](#deploy) · [维护知识库 / Maintain the guides](#knowledge)

<a id="zh"></a>

## 中文介绍

中国传媒大学三人学生团队参赛作品，参加“创见黎安 FC-OPC Next iCreate 内容创作大赛”B 赛道「校园 AI 搭子」。在黎安，学生既会问园区共享服务，也会问本校手续。例如，“哪里可以选跨校共享课”和“这门课能否计入我的专业学分”需要分别核实。黎安通按问题检索适用条目，资料只覆盖其中一项时，清单展示有出处的部分，并提示仍需确认的内容。

| 学生要做什么 | 页面如何处理 |
| --- | --- |
| 准备办理手续 | 按适用对象、材料、地点、时间、步骤、费用、注意事项和联系部门展示清单。某项没有依据时显示“资料未说明”。 |
| 确认通知是否适用于自己 | 可展开来源，查看原文件名、适用范围、资料日期和知识文件。条目有公开原文链接时可直接打开。 |
| 用熟悉的语言提问 | 支持中、英、德三种界面和 27 种回答语言。学生可以指定回复语言。已审校的清单译文按字段显示，缺译处标记来源原文。 |
| 紧急求助 | 内置规则识别到当前急病、受伤或人身危险时，先提示拨打 120 或 110。首页也提供直接拨号入口。 |

首页有七个常办事项入口，也可直接提问。知识库已收录园区生活、居留、基本医保和各校学籍服务的公开资料；一次性通知到期后自动退出检索。学校专属事项需要说明所属学校。[11 校资料与核验缺口](docs/school-sources.md)

**验证进度**：本地自动化测试和浏览器检查已通过。线上 DeepSeek 调用、大陆手机 4G 访问、母语学生审校和跨校真实用户测试仍待完成。

<a id="en"></a>

## English overview

Li’an Buddy is a three-student project from the Communication University of China for Track B of the FC-OPC Next iCreate competition. A notice about enrolling in a shared course may explain how to register while leaving credit recognition to the student’s home institution. The assistant checks the scope of the available guides, asks for the school when necessary and identifies gaps in the answer.

- **Checklists and sources.** Each checklist covers eligibility, materials, location, hours, steps, fees, notes and the responsible office. Expand its source to see the document title, date, scope and original link when available.
- **Languages.** The interface is available in Chinese, English and German. Students can select from 27 reply languages. Checklist fields use reviewed translations where available and identify fields shown in their original language.
- **Emergency help.** Local rules handle recognized emergency phrases before any model call. Students can also use the home page to dial 120 for an ambulance or 110 for police.
- **Available guides.** The prototype covers shared campus services, immigration, health insurance and school-specific academic records. Dated notices expire automatically. Mainland mobile access, native-speaker reviews and cross-school trials still need field verification. [Sources for the 11 participating Chinese universities](docs/school-sources.md)

### 功能截图 / Screenshots

| 画面 / View | 截图占位 / Screenshot slot |
| --- | --- |
| 手机首页 / Mobile home | [待添加：问题输入、常办事项和紧急拨号 / Add the question box, suggested topics and emergency links] |
| 办事清单与来源 / Checklist and source | [待添加：已发布条目的分步清单、来源标题及日期 / Add a published checklist with its source title and date] |
| 多语言 / Languages | [待添加：语言选择和从右向左的回答 / Add the language selector and a right-to-left reply] |

<a id="run"></a>

## 本地运行 / Quick start

在 VS Code 中打开含有 `app.py` 的项目根目录。以下命令适用于 Windows PowerShell 和 Python 3.12。首次运行时安装依赖；后续只需执行最后一行。

Open the folder containing `app.py` in VS Code. Use Python 3.12 and run these commands in a PowerShell terminal. After the initial setup, the last line starts the app.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe app.py
```

在浏览器打开本机首页，使用 `Ctrl+C` 停止服务。Open the local page in your browser. Press `Ctrl+C` in the terminal to stop the server. [本机首页 / Local app](http://127.0.0.1:8080/)

**无需 Key 即可试用 / Try without an API key**

| 输入 / Input | 预期结果 / Expected result |
| --- | --- |
| `我的证丢了` | 追问证件种类，无需提供号码。 / Asks which document was lost. |
| `My friend is unconscious` | 第一句提示拨打 120，页面提供拨号按钮。 / The reply starts with a prompt to call 120 and offers a call button. |
| `宿舍空调坏了，怎么报修？` | 配置 Key 后应能检索园区维修窗口和来源。/ With a configured backend key, this question should return the shared repair desk and its source. |

**模型配置 / Model configuration**：在本机 `.env` 设置 `DEEPSEEK_API_KEY`，修改后重启。云端使用服务的运行时环境变量。默认模型是 `deepseek-flash`，可用 `DEEPSEEK_MODEL` 修改。Key 只供后端使用；提交到 GitHub 的示例文件里应保留空值。

Set `DEEPSEEK_API_KEY` in your local `.env` or in the hosting service’s runtime environment and restart. Set `DEEPSEEK_MODEL` to override the default. Keep live keys out of browser code, screenshots and Git. [环境变量示例 / Environment example](.env.example)

**运行离线测试 / Run the offline tests**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

测试使用临时知识文件和模拟模型响应，覆盖检索、来源约束、语言、紧急分流、隐私提示和调用限额。The test suite uses temporary guides and simulated provider responses. It runs without a paid API call. [测试代码 / Tests](tests/)

跨校手机试用可按题记录通过、失败和待测项。For cross-campus mobile trials, record each result against the acceptance criteria. [20 题测试集 / 20 acceptance scenarios](tests/test_questions.md)

<a id="deploy"></a>

## 部署 / Deploy

第一次部署可按按钮和命令逐项操作。First-time contributors can follow the Windows walkthrough from repository creation through the mainland mobile demo check. [从零上线操作手册 / Deployment walkthrough (Chinese)](docs/deployment.md)

推荐将整个仓库作为一个容器部署到腾讯云 CloudBase 云托管的中国大陆地域。Flask 同时提供网页和 API，同一份镜像可先在本机试跑。

Deploy the repository as one container to a mainland China region of Tencent CloudBase Run. Flask serves the page and API from the same origin. To try the image locally with Docker, run the following from the project root after creating `.env`.

```powershell
docker build -t lian-buddy .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 lian-buddy
```

1. **构建 / Build.** 创建云托管服务，选择项目根目录和仓库内的 Dockerfile。Create a CloudBase Run service and build from the repository root using the included [Dockerfile](Dockerfile).
2. **配置 / Configure.** 设置容器端口 `8080`，在运行时环境中配置 `DEEPSEEK_API_KEY`。初赛原型使用单实例；每进程维护自己的限额。Set port `8080` and the API key in the service environment. Start with one instance because each process maintains its own counters.
3. **开放入口 / Expose.** 开启公网访问，调试可用默认域名。正式演示配置符合平台要求的已备案自定义域名、HTTPS 和根路径路由，让 `/static/`、`/api/` 和 `/sources/` 均指向该服务。Enable public traffic. Use the default domain for development and configure your eligible custom HTTPS domain for the public demo. Route the full path to the service. [公网访问 / Public access](https://docs.cloudbase.net/run/deploy/networking/public) · [自定义域名 / Custom domains](https://docs.cloudbase.net/run/deploy/networking/custom-domains)
4. **验收 / Verify.** 发布至少一条已核验指南后，让两所学校的学生关闭 Wi-Fi 和 VPN，用手机流量打开同一网址，完成“提问、查看清单、展开来源”。通过后将公开链接填到本页顶部。Once a verified guide is live, ask students from two schools to open the same URL over mobile data with Wi-Fi and VPN off. Confirm they can ask a question, read the checklist and open its source before publishing the demo link above.

<a id="knowledge"></a>

## 添加与更新知识条目 / Maintain the guides

1. 将模板复制到 `knowledge/` 下，用小写英文、数字和连字符命名，一份文件写一个事项。Copy the template to a new Markdown file. Use lowercase letters, digits and hyphens. The filename is the persistent source ID. [知识模板 / Template](knowledge/_template.md)
2. 保留中文二级标题。填入真实学生问法、适用学校或园区范围、材料和办理步骤。无法核实的字段保留 `[待填写]`；该字段将显示为资料未说明。Keep the Chinese section headings, add search aliases and record only the scope and facts supported by the source. An unresolved placeholder suppresses the whole field.
3. 填写原文件标题、资料更新日期（`YYYY-MM-DD`）和可公开的原文链接（如有）。已审校的译文可加在 `## 步骤.en` 等字段下。Record the document title, publication or revision date, and a public URL if available. Add reviewed translations under headings such as `## 步骤.en`.
4. 核实后将 `## 核验状态` 的值从 `草稿` 改为 `已核验`，重启服务或重新部署。用真实问法复查清单，再展开来源核对文件和日期。After review, change the status from `草稿` (draft) to `已核验` (verified), restart or redeploy, and check the answer and source. When a notice expires, update the guide or return it to draft.

可参考的已核验条目 / Published examples: [园区报修 / Dorm repairs](knowledge/dorm-repair.md) · [学习类居留 / Study residence permit](knowledge/residence-permit.md) · [本科电子证明 / Academic records](knowledge/muc-academic-documents.md)

## 实现与隐私 / Implementation and privacy

原生 HTML、CSS、JavaScript → Flask → 本地 Markdown 别称检索 → DeepSeek（仅命中可用资料时）→ 后端校验来源 ID，并从对应文件填充清单。无需数据库。前端限制输入长度并拦截常见敏感号码，后端再次检查。应用不持久化聊天正文。需要模型处理时，后端将问题、提供的学校信息和候选条目发送给 DeepSeek。

The plain HTML/CSS/JavaScript client calls Flask. The backend retrieves verified Markdown entries by keyword and alias, asks DeepSeek to select relevant entries, validates the returned source IDs and renders facts from the local files. The app does not persist chat text. For model-assisted answers it sends the question, any supplied school and candidate entries to DeepSeek. Students should leave out ID numbers, bank details and passwords.

每问最多 500 个字符。单进程内每个连接来源每分钟最多 5 次模型调用，全站每天最多 100 次；重启清零，反向代理可能导致多人共用额度。The limit is 500 characters per question, five model attempts per connection address per minute and 100 per day per process. Counters reset on restart, and users behind a proxy may share a limit. [后端 / Backend](app.py) · [系统提示词 / System prompt](prompts/system.md) · [调用限制 / Limits](safeguards.py)

## 团队与开源协议 / Team and license

中国传媒大学三人学生团队 / Three student contributors from the Communication University of China.

| 成员 / Member | 项目分工 / Contribution |
| --- | --- |
| 窦华毅 | 主要负责 AI 设计与开发 / Lead contributor to AI design and development |
| 张宇辰 | 需求问卷调查 / Student needs survey |
| 谢雨辰 | 试用问卷调查 / User trial feedback survey |

项目代码采用 MIT，方便其他高校保留署名后复用代码、维护自己的指南。第三方图标保留原作者许可，校方及园区通知的权利归原权利人。The code is released under MIT so other campus teams can adapt it while retaining the copyright and license notice. Tabler icons retain their own notice. Source documents remain the property of their respective rights holders. [项目协议 / MIT license](LICENSE) · [Tabler 图标许可 / Icon license](static/icons/LICENSE)
