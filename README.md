# MATH 600 · Mathematical Knowledge Library

本地数学知识库，按规范数学问题组织文献、课程和复习笔记，支持 MSC2020 检索、Markdown 数学公式、学习覆盖记录和离线备份。

## 课后归档

高效与广泛。每个条目尽量短，保留关键假设、结论和可复用的思想。鼓励长期跨领域积累，不降低评级门槛。正文使用 Markdown 与 LaTeX，系统内只在问题、文献与学习档案间导航。

小课只作为整理材料。数学验收通过后，仍有小课的档案处于「待确认归档」。在学习档案中展开并核对整体正文，确认收齐且同意清理后点击「确认归档并清除小课」，校验备份、清理成功才算已结课。以下为同一操作的命令行方式。维护者先和用户讨论取舍，整理推导、猜想、反例和缺口，完成大课归档。用户实际检查档案并明确同意清理对应小课之后，才可执行第二步。运行 `python -B math600.py compact --target 大课ID` 只预览清单。经确认再附加 `--confirmed-archive 预览返回的digest`。操作限已完成、有取舍记录且不再引用小课文件的档案。先生成校验过的主库或对应测试库备份，再清理该课独立小课正文，保留课次与文献关系。旧版档案需先人工整理。结课成功后用已清理的数据更新本地数据 ZIP。独立迁移包需单独更新，Git 历史不随之删除。

A、B 详情页的 quick 对象字段见 teaching.QUICK 和 sample_course.py。正文直接写在 sections 中，用 Markdown 与 LaTeX。验收大课时先和用户讨论保留范围，经明确确认后填写 retention_confirmed=true 与 retention 取舍说明，再提交通过的 review。未确认请先保留小课，勿假定用户同意。原论文仅在书目信息中留来源，locator 标明原文位置。旧归档无速览时仍可阅读原笔记。

## 安装与使用

安装 Windows 版 Python 3.14，下载并解压源码。在全新目录内运行 `python -B setup_assets.py`，程序从官方来源下载并校验 MSC2020 和两个渲染依赖，建立空库。双击 Start.cmd 打开服务，再访问 http://127.0.0.1:8601/ 。可双击「创建桌面快捷方式.cmd」建立启动图标。离线使用无需 GitHub。录入接口见下文。

## 维护者同步与恢复

主库的「备份与恢复 · GitHub」提供两个独立操作，仅限绑定账号。使用 Git for Windows 自带的 Git Credential Manager 在浏览器授权，Windows 管理凭据。普通下载者无需登录维护者账号。

- **私有数据**　确认后生成并校验完整主库数据 ZIP，保留本地备份，将 latest.zip 提交至指定私有仓库的 main。包含数据库快照、笔记、课程、旧版附件（如有）、分类、MSC、轮询、MATH600_V1_Handoff.md、PROGRESS.md 和 上课指令.md。缺少交接文件时停止私有上传。ZIP 未额外加密，Git 历史保留旧版本。应用限制 95 MiB，超过时请保管本地包并另作异地备份。请确认有权上传全部内容。私有库切勿公开。
- **公开系统**　点击更新按钮，确认文件列表后公开程序、测试、分类样例和说明。请勿将私人内容写进源文件。密钥检查不保证识别全部敏感内容。
- **换机恢复**　从私有库单独下载 latest.zip 放在全新系统源码根目录，执行 `python -B setup_assets.py latest.zip`，校验成功后启动。无需另行初始化。失败时保留原始包并在新目录重试。新版程序会把数据包中的交接手册、开发进度与上课指令恢复至根目录。旧包仍可恢复其中已有的文件。界面原型仅随原设备完整迁移包保存。
- **重新绑定**　仅仓库所有者操作。在根目录另建本机文件 .github-data.json，格式为 `{"repo":"账号/私有仓库名","id":123456}`，按自己的私有库实际名称与 GitHub 数字 ID 填写。系统和数据分别记录 .github-head 与 .github-data-head。请保留这三个本地文件用于换机，不要提交。若只有 GitHub 副本，请先在全新目录核对并恢复最新版本，在数据未变化时重新绑定并点击备份即可复核同步基线。源码与数据使用不同的临时 Git 仓库，远端发生冲突时停止，保留两边副本并人工核对。无强制推送或自动上传。

## 启动与验收

**Windows 换电脑**　关闭正在运行的服务后复制整个项目文件夹，或将新版完整项目 ZIP 解压到新目录。新电脑安装 Windows 版 Python（推荐 3.14），双击项目根目录的「创建桌面快捷方式.cmd」。看到成功提示后按任意键关闭。以后双击桌面绿色 MATH 600 图标就会自动启动并打开正式主库。无需复制旧的 .lnk。移动项目或更换 Python 后重新运行脚本即可。脚本识别 Windows 当前桌面，包括重定向到 OneDrive 的桌面。默认端口 8601，同一台电脑切换项目副本前请先关闭旧服务。

在项目根目录双击 Start.cmd 或运行 `python -B math600.py serve`，保持窗口打开，访问 http://127.0.0.1:8601/ 。已启动时直接打开网址即可。终端启动的服务用 Ctrl+C 停止。端口被占用时可以加 `--port 8602` 并相应修改网址。本机实测 Windows、Python 3.14.10、SQLite 3.50.4、Edge。后端仅用 Python 标准库。web/vendor 已包含 KaTeX 0.16.22 与 markdown-it 14.1.1 的 npm 发布包及包内许可证。offline.py 校验哈希后只读取所需脚本、样式和字体。静态资源离线可用，原文外链须联网。

直接进入 [模拟验收库](http://127.0.0.1:8601/demo)。文献列表右侧快速复习，点击「进入大课」阅读学习档案。待整理的小课记录可就地展开。点击问题标签核对实际范围、工具与共享关系，再经“全部文献”筛选 B-S 查看交流笔记。模拟课程仅演示存储与复习。其问题、分级、年份、角色、授权与验收均为测试设定，外部链接仅定位相关概念。仅包含模拟库的安装可用此入口。

1. 查看 Yamabe Problem 的 A 代表。点击蓝色工具标签进入 Positive Mass Theorem，确认暂无代表、覆盖未评估。此页两篇文献各计一次，Lee–Parker 是工具关联。
2. “全部文献”中输入 Parker、正质量定理或 GRH。搜索框跨问题搜索，选择问题时重置筛选。GRH 的规范问题入口可点击，目前没有已核实的对应文献。
3. 展开 MSC2020，选择 53 → 53C → 53C21 或输入学科名称。点击编码筛选，点击结果上方的 × 清除。筛选包括文献直接编码及关联问题的编码。问题编码为辅助检索拟定，全部待核实。论文编码留空。
4. 用阅读等级与状态组合筛选。D 默认跳过。主库没有 C、B-S 和真实学习成果。新增数据后点“刷新数据”。

## 数据与接口

- 根目录原始手册为准，policy/CLASSIFICATION.md 保存 §2、3、13 原文。seed.json 来源为手册 §3、13，含拟定的问题表述、别名、索引。没有导入原型脚本数据。没有自动判级、预读或排课。
- data/library.sqlite 为结构化主库，data/problems 下按稳定 ID 生成问题索引。data/C.tsv 无表头，每篇一行，依次为 ID、问题、作者、年份、标题、一句话、链接、文献 MSC。data/MSC2020.md 可独立阅读。索引由 CLI 更新，已手改的文件发生冲突时停止，先人工核对。单次数据库写入有事务，文件与数据库不能保证在断电时同步提交。不要并行写入或直接修改数据库。
- 官方 [MSC2020](https://msc2020.org/) 的 [原表](https://msc2020.org/MSC_2020.csv) 已保留为 MSC_2020.csv。按 Latin-1 和制表符解析。源文件 SHA-256 固定在 library.py 及 metadata 表中。两位和三位导航去除 -XX 和 xx，保留 00-01 等五位编码。英文名称全量，中文为 63 个大类及部分细目提供的非官方辅助译名。
- 日常无需重新初始化。仅在新建独立库时使用 `python -B math600.py init --root tests/fresh --file seed.json`。省略 --file 可建空文献库。已初始化时拒绝重建。若原表缺失，从上方官方地址下载到同名位置后初始化，校验不匹配时先核对版本。所有数据路径相对于项目根目录。
- 浏览器可查阅、导出和恢复副本，模拟库另可演练轮询。HTTP 仅绑定回环地址。供有项目权限的本机 Codex 使用的命令如下。除 serve 外输出 UTF-8 JSON，成功有 ok=true 和 result，错误有 ok=false 和 error，退出码 1。默认 --root data。

```powershell
python -B math600.py query --problem GRH
python -B math600.py query --msc 53C --grade A --state 待阅读
python -B math600.py query --q Parker
python -B math600.py msc --q geometry
python -B math600.py export
```

query 返回 selected、关联问题字典、文献、计数。msc 查编码或名称。export 仅生成可读索引。register --file 接收项目内相对路径的 UTF-8 JSON 对象或数组，省略文件则读取标准输入。字段见 seed.json。写入前对可能 A/B 的条目按手册查询历史，人工或 AI 负责数学判断，不因编码自动新增问题。

- problem 的 aliases 将别名或变体映射到谱系角色。文献 main 接受 ID 或名称，related 用问题 ID 映射到 role 为 tool 或 other 的对象。msc 数组首项为主，其余为次，未提供 msc_source 时待核实。
- 文献 grade 使用 A/B/C/D，可另填 initial、intrinsic。B-S 必须由用户亲自指定后才允许同时传 bs=true 与 user_authorized=true。程序依赖操作者如实提供授权。C 可批量写入，未知归属时省略 main 并提供 msc。已有记录按 DOI、arXiv、稳定 ID 或相同链接匹配，补充标识与版本，不重写原评级。
- A 占据主要问题唯一代表位置。替换须传 replace 为旧 ID 及 reason，旧文献与变更历史保留。已有充分覆盖还须提供 correction，学习中继续已有课程。登记文献只能创建未评估关联。共享 A 须在逐问题验收时确认。
- 测试运行 `python -B -m unittest -v`。启动主服务后运行 `python -B browser_test.py`，需 Windows 默认位置的 Edge 和可用端口 18607、18608。临时数据和浏览器独立配置位于 tests，截图为 tests/phase4-1440.png 与 tests/phase4-390.png。测试不会向主库写入文献。
## Phase 2 本机 Codex 接口

主库已升级至 schema 3，data/before-phase3.sqlite 为本次升级前的本地安全副本。无需重复 upgrade。其他旧库须停止写入后再按相对路径单独运行 upgrade，遇到同名副本或版本不符会停止。

```powershell
python -B math600.py check --problem "Positive Mass Theorem"
python -B math600.py courses --root tests/demo
python -B math600.py query --root tests/demo --problem triangle
python -B math600.py note --root tests/demo --path notes/anchor/A.md
```

1. 课前或初评 A/B 时，使用 check 按规范名、别名或稳定 ID 取得代表、历史、邻近问题、课程状态、最近知识缺口及复核提示。结合 query 的课程、学科和文献链接核查实际覆盖。语义判断与 §13.2 的独立性证据由 AI 按规则写入 reason，降级保留 initial 与 intrinsic。应用不会根据 Topic 或 MSC 自动作数学价值判断。D 默认跳过，直接 C 无须知识重合查询。
2. 课程写入命令为 `python -B math600.py study --root 相对库目录 --file 相对文件.json`，也可以从标准输入读取 UTF-8 JSON。支持单对象或顺序执行的操作数组。sample_course.py 中 example 与 readings 展示完整数据结构。teaching.py 的 FIELDS 列明不同模板必填中文栏目。命令返回生成的 ID 或相对路径。卡片及索引按文献 ID 共享笔记，主库与 tests/demo 分开。
3. type=alias 用 problem、name、relation、reason 注册同源名称。type=link 在开课前按文献 doc、problem、role（tool 或 other）和 reason 增加联系。type=plan 需据真实预读填写 preread、problem、doc、title、goal、scope、prerequisites、dependencies、categories、criteria、lessons 数组、budget 总分钟及可选 papers。每节建议 90–120 分钟。超过 10 节须 user_approved=true。
4. type=session 按 course、seq、title、minutes、locator、sections、papers 保存小课。可用 page 指向 PDF 页码。最后一节进入待验收。type=extend 仅在用户批准时附 user_approved=true、reason、追加 minutes 或 lessons；时间和课次分别受限。
5. type=review 携带 course、accepted、verdict、locator、sections 与 assessments。提前通过须写 early_reason。每项包含 problem、coverage（未评估、已接触、部分覆盖、充分覆盖），评估后还须有 scope、evidence、gaps。主要问题达到充分覆盖方可完成。附带问题确认达到 A 要求须另传 confirmed=true，转为覆盖角色且无代表时共享该 A。原计划角色保留。未通过使用 Review 栏目，保留缺口，补课后再验收。
6. type=reading 携带 doc、kind（B 或 B-S）、locator 与 sections。B-S 需 questions 数组三至五项，已有文献可通过 type=authorize_bs、doc、user_authorized=true 登记用户明确指定的交流模式。授权与验收字段只能按真实决定填写。C 单行仍由 register 写入，不生成独立常规笔记。
7. courses/课程ID/index.md 与 Session 文件按大课归档，notes/文献ID 下保存 A、B 和 B-S 笔记。查看时直接读取 Markdown。支持美元符及反斜线圆括号、方括号公式，KaTeX 不支持的命令保留源码。手改笔记不会同步改写既有验收结论。生成索引发生手工编辑冲突时停止，不覆盖。断电或磁盘写满可能使文件与数据库暂时不同步，须核对后处理。

## Phase 3 验收与迁移

- [模拟轮询](http://127.0.0.1:8601/demo#queue) 展示两个共享 A 的问题。选择可检索的问题，先点“模拟失败”，确认起点保留，再点“模拟成功”，确认下一次起点随之更新。模拟成功后该问题等待下次计划。模拟操作只对带有模拟标记的库开放。主库没有完成课程时队列为空。所有检索窗口时间为 UTC。
- [模拟库备份](http://127.0.0.1:8601/demo#backup) 可生成 ZIP、校验、恢复至新目录、查看恢复副本的课程和笔记。主库的[备份与恢复](http://127.0.0.1:8601/#backup)与模拟库分开。主库默认使用 backups 和 restored，其他库使用各自根目录下的同名子目录。操作一次生成一份独立文件，页面可重开已恢复的只读副本。模拟库的完整迁移包启动时仍会显示模拟标识。
- 数据包中有 data/、policy/CLASSIFICATION.md、MSC_2020.csv 和 manifest.json。主库同时备份交接手册、进度文件和上课指令，模拟数据包不含这三份文件。完整项目包额外包含源码、标准库启动与恢复入口、离线渲染依赖、开发规范、进度、说明和测试源码。每次仅导出当前库。生产包不夹带模拟库、旧数据库、其他备份、活动 WAL、环境或缓存。未登记的私人文件不随包迁移。受管理的 Markdown、PDF 及数据库内容可能属于私人资料，ZIP 未加密。请只在可信设备保管，不要把凭据写入笔记、源码或进度文件。
- Python 3.14 + SQLite 环境实测。取可信的完整项目包，在新电脑解压到全新目录，核对 manifest.json 与 data/ 在同一层，双击 Start.cmd。在该目录打开 Codex，先读 PROGRESS.md 和交接手册。可运行下方查询核对结果。仅数据 ZIP 需配合同版本应用。用已有应用恢复后，运行 `python -B math600.py serve --root restored/实际目录名/data --port 8602` 查看。默认不会替换原库，核对无误后再选择启用位置。
- 命令行可将可信 ZIP 放到项目下，执行 `Restore.cmd backups/实际文件名.zip`。也可在网页上选中备份。恢复检查解压路径与链接、大小、清单、逐文件 SHA-256、规则与数据库版本、表结构、SQLite 完整性、外键和托管文件。单包解压总量上限为 16 GiB，校验需额外临时空间。哈希用于发现损坏，不证明包的来源。不要运行不可信 ZIP 的代码。
- 备份时锁定该库的应用写入并通过 SQLite backup API 生成快照，检查采集前后文件哈希，闭合后再实际解压校验。请勿在此期间手工修改文件。CLI study 每次成功提交含小课的批次生成一份数据快照，与大课归档、手动数据备份和 GitHub 数据上传前的本地快照共用 latest-data.zip。完整迁移包单独更新 latest-project.zip。主库和模拟库分开。新包通过解压与数据库校验后才替换，不能依靠本地 ZIP 回退到更早版本。若返回 backup_error，归档已提交，只需重试 backup，不要重复记课。

### 轮询和备份接口

```powershell
python -B math600.py queue --limit 3
python -B math600.py queue --root tests/demo --problem triangle
python -B math600.py backup --kind data
python -B math600.py backup --kind project
python -B math600.py verify --file backups/实际文件名.zip
python -B math600.py restore --file backups/实际文件名.zip --target restored/指定的新目录
```

- 在 review 的每项 assessments 里为适合持续关注的问题传入 monitor=true，可另传 keywords 数组和 interval_days；完成并充分覆盖后自动入队。已有成果通过 `python -B math600.py poll --file 项目内请求.json` 或标准输入配置。例 `{"type":"configure","problem":"triangle","enabled":true,"interval_days":5,"keywords":["triangle inequality"],"msc":["46C05"]}` 只适用于 --root tests/demo。首选基线为首次充分覆盖课程的完成时间，也可在首次配置时提供 baseline。due 可显式指定，所有日期须带 Z 或 UTC 偏移。暂停、重新启用、间隔调整不会重写基线与成功时间。
- queue 返回 queue、tasks、history。按最久未处理优先轮换，默认每组 3 个，间隔默认 7 天。组大小和检查间隔不限定查询窗口。AI 领取 tasks 后在外部执行查找，从 since 到 until 全段覆盖。将任务的 problem、since、until、revision 原样传回 poll，另加 type=record、ok 布尔值、detail 和可选 papers 数组。没有结果也要明确成功。失败不提交论文、不推进水位，过期或断档任务被拒绝。程序不访问 arXiv，也未调整现有定时任务。
- C 按 register 格式只保存独立新增信息，缺省关联当前问题。D 跳过。A/B 需要 title、url、reason，先比对已有问题、同源代表和证据，再保存候选供复核。已有 DOI 或 arXiv 的版本变化保留同一文献 ID 和历史，候选不自动排课。历史中可核对每次任务、状态与结果。
停止新增 PDF 附件。所有笔记直接在系统内排版阅读，历史附件仅作兼容。
- 仅当用户明确授权目标和资料范围后，执行 backup 时才可追加 --authorized-destination 指向已有本地目录，包括已由用户配置的同步目录。只复制已闭合校验的 ZIP，不保存绝对目的地。返回 local_copy 仅说明本地副本已核验，copy_error 时原备份仍在。网络同步须由用户的网盘客户端独立核实。网盘复制与 GitHub 程序同步彼此独立。


