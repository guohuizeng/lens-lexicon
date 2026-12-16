# 镜头词条 Lens Lexicon · 项目交接文档

> 这份文档是写给"接手的 AI / 开发者"看的。所有信息按 2026-12-16 的真实状态核对过（git HEAD `fbdc958`）。
> 里面写的每一句功能描述，都在代码里；没做成的、做失败的，单独列在「已知问题」和「走过的死路」两节，**请不要重复尝试**。

---

## 一、这是什么

一个**给自己用的英语学习工具**：拍一张身边环境的照片，程序把画面里的东西、动作、形容词认出来，排成一份词条表（英文 + 音标 + 词性 + 英英释义 + 例句），然后按"先自己说、再核对"的方式逼你回忆。

核心理念来自 Rachel's English 的 **think in English**：不背单词表，而是看着真实场景，先想"这个东西英文叫什么"，想不出来再看答案。

**使用者**：曾国辉（集美大学港口与海岸工程学院 工程管理专业大四，已保研深圳大学土木工程）。重度使用者就他一个，所以功能取舍完全按他的使用习惯来，不是通用产品。

**当前只做电脑版**。手机版早期写过一个雏形（CSS 里有 `@media (max-width:820px)` 的一整套样式和 `.mbar` 底部条），但用户明确说"手机版暂缓"，所以那部分**没有维护、没测过**，不要当成可用功能。

---

## 二、现在能干什么（功能清单）

### 1. 把照片变成词条
- 选本机图片，或直接拖进去，或粘贴。
- 识别走两条路：
  - **云端识别**（默认）：智谱 `glm-4.5v`，能认几十种常见物件，包括蒸笼、汤勺、店招、栏杆这种非 COCO 类别；失败自动降级到 `glm-4v-flash`。
  - **本机识别**：浏览器内跑 DETR，只有 COCO 80 类（杯子、书本、电脑、桌椅、食物、植物、动物、车辆……）。无网或想快的时候用。
- 识别结果会做**跨批次去重**：同一个东西被认成两个词（scooter / motorcycle），按框的重合度和中心距离合并成一条，主词 + 别名（`· 别名`）。

### 2. 四步递进（顺序解锁）
工具条底部四档，必须按顺序走，前一档没完成，后一档是灰的：
1. **东西**（名词，一次识别出 10–20 个）
2. **动作**（动词短语，带 agent：谁在做）
3. **形容**（形容词短语）
4. **说一句**（给一个参考句 + 拼句台，自己先出声说，再揭参考句）

### 3. 编号 + 框
- 照片上每个物体一个**编号圆点**（01、02…），默认是墨色圆底白字。
- 外框**默认不画**（十几个框一起出来会糊住照片）。鼠标停在右边某一条、或光标放进那一格的输入框，左边才亮那一块。
- 工具条有「全部框」开关，可以一次全看。
- 框是双色描边（米白粗线 + 朱红细线）+ 四角括弧。
- 特别大的框（`bigObj`，面积 > 3500 百分比单位）额外画一个小箭头指向它认定的中心点。
- 编号被自动推开过时**不再牵线**（原来有一条细线接回物体真实位置 + 端点小红点，已删）；标签被边界挤开时**也不再牵虚线和箭头**（已删）。原因都是同一条：用户会把线读成"A 指向 B"，方向一含糊就是误导。现在归属只靠"紧贴"表达。
- 仍然保留的唯一箭头：`bigObj` 大框（面积 > 3500）时，从框角指向模型认定的中心点——那个不是"指向某个物体"，是"意思是这一块"，用户没要求删。
- **「换一张」按钮已从设置面板搬到下方固定工具条**（`tb-side` 里，`#btnReset`，`.tb-new` 朱红描边）。每次换图都要点，藏在设置里太麻烦。设置面板里剩下的都是配置项（云端/本机、阈值、中文、同词一次、手机地址）。

### 4. 答题（核心）
- 每条前面一个输入框：想到什么打进来，回车或点「核对」。
- 打对了：词条展开，显示英文、音标、词性、英英释义、例句，可以点「跟读」（正常速读一遍 + 慢速一遍）。
- 想不出来：直接点「答案」，**不用先清空输入框**。
- 揭晓后**不会自动跳到下一行**（早期会自动 focus 下一行，导致框乱跳，已删）。
- 「只看当前」开关（默认开）：答题时图上只留你正在答的那个编号，其余让开。
- **光标停在某一格输入框时，那个编号自己会一闪一闪**：明暗为主（透明度 0.3→1.0，正弦呼吸，1.1 秒一个来回），再带一点点胀缩（0.96→1.06 倍）。暗的时候几乎透明、能看见底下是什么东西，亮的时候清清楚楚是个号码。**不要加外圈、水波纹、光环一类的附加元素——用户明确否决过一版"水波纹"**。离开输入框立刻停，不输入时一帧都不多画。
  - 实现：圆点整块绘制包在 `ctx.save()` + `globalAlpha` 里，半径用 `rr = dotR * (0.96 + 0.1 * pk)`。
  - 循环：`pulseLoop()` + `startPulse()` / `stopPulse()`（focusin / focusout 触发），自适应降频（单帧 > 9ms 就降到约 15fps）。
  - 调试：URL 加 `&focus=词` 假装光标停在那一条；`&pk=1` / `&pk=0` 把亮度钉死在最亮/最暗（截图对比用）；`&pdbg=1` 在照片左上角打印 `focus / quiz / hover`。

### 5. 词条面板
- 词条顺序与图上编号一致（点查出来的词排最后）。
- 每个词有：词头（点击听发音 / 查英英释义）、音标、词性、中文（可关）、例句、收藏星标、朗读键。
- 英英释义来自有道 `dict.youdao.com/jsonapi`，兜底 `api.dictionaryapi.dev`，缓存写进 `dict_cache.json`。
- 筛选栏：全部 / 已收藏 N / 错题 N。

### 6. 错题
三种记录，分开记：
- **不会**（点了「答案」）
- **词认错了**（识别把东西认错词）
- **框指歪了**（框圈错地方，双击图上编号记一笔，不用手动拖框）

可以导出。

### 7. 挤在一起的编号（最近刚做的）
- 两个编号在图上的距离 < 照片宽度的 5.5%（纵向按高宽比折算成宽度）时，认为"分不清"。
- 这一对：图上编号**一个偏青 `#35606B`、一个偏朱红 `#A8331F`**（在上面/左边的偏青）；右边那一行前面一个**同色小圆点**。
- 那一行下面一句方位：`● ← left of 08` / `● ↑ above 05` / `● ↓ below 10` / `● → right of 07`。答题时就显示（不是等揭晓）。
- 鼠标停在带方位的那一条上：图上同时画**红实框**（你看的这个）和**青虚线框 + 编号标签**（那句话里提到的"另一边"）。
- 没挤在一起的编号：不变色、不加字。

---

## 三、在哪、怎么跑

### 文件位置（本机）
```
D:\豆包做的拍照识别单词\lens-lexicon\
├─ index.html          前端全部（HTML+CSS+JS 单文件，4661 行，221 KB）
├─ server.py           本地服务（Python 标准库，487 行，17 KB）
├─ key.txt             智谱 API Key（49 字节，已 .gitignore，绝不外传、绝不入库）
├─ dict_cache.json     词典缓存（自动生成，已 .gitignore）
├─ 启动.bat            双击启动本地服务
├─ 提交.bat            双击 = git add -A + commit + push
├─ README.txt          给使用者看的中文说明（详细）
├─ README.md           GitHub 首页版（精简）
├─ docs/               README 用的两张成品截图
└─ 预览-*.png/jpg      开发过程截图，90 多个约 80 MB，不入库
```

### 启动（唯一可靠的方式）
1. 双击 `启动.bat`
2. 脚本会 `cd` 到项目目录，`python server.py`，然后自动开浏览器
3. 地址：`http://127.0.0.1:8787/`

**端口会自动往后找**：`pick_port(8787, tries=8)`，8787 被占就用 8788、8789……所以如果打不开，看控制台打印的实际地址。

**局域网访问**（手机上试）：服务绑 `0.0.0.0`，同一 WiFi 下用 `http://<本机内网IP>:8787/`。内网 IP 会变，用 `ipconfig` 查。

**开机自启**：已放快捷方式在
`C:\Users\34586\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\镜头词条-本地服务.lnk`
（最小化启动）

### 启动坑（重要，别踩）
- `Start-Process -WindowStyle Hidden python server.py` → **进程立刻退出**，不生效。
- PowerShell `Start-Job` → 随会话结束就死。
- 唯一稳定：`Start-Process explorer.exe -ArgumentList '"D:\豆包做的拍照识别单词\lens-lexicon\启动.bat"'`
- 服务挂了的恢复：先 `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*server.py*" } | Stop-Process -Force`，再按上面启动，最后 `curl -s -o NUL -w "%{http_code}" http://127.0.0.1:8787/` 应该返回 200。

### 环境
- Windows 10/11，PowerShell
- Python 3（实测 `C:\Python314\python.exe`），**只用标准库，不需要 pip install 任何东西**
- Chrome（无头截图要用）
- Node（只用于跑语法检查脚本，不是运行时依赖）

---

## 四、代码结构

### index.html（单文件，不拆分）
顶部是设计变量和全部 CSS，中部是 DOM 骨架，底部一个 `<script>` 装全部逻辑（约 4000 行）。

**为什么不拆**：用户要求"双击就能开"，单文件最省事，也方便整体发给别的 AI。**继续改的时候也请保持单文件**，别引入打包工具。

主要区块（按出现顺序）：
| 区块 | 干什么 |
|---|---|
| `:root` 设计变量 | 米白 `#E6E4DB` / 纸 `#F5F2E9` / 墨 `#191A16` / 朱红 `#A8331F`；serif（Newsreader + Noto Serif SC）+ mono（IBM Plex Mono） |
| `.masthead` `/ .layout` `/ .stage-col` `/ .lex-col` | 报头 + 大纸布局（左照片右词条，一整张纸，不是两张卡） |
| `.toolbar-dock` | 钉在窗口最底部的四档步骤条 + 自测/设置/导出 |
| `#canvas` | 画布：照片 + 框 + 编号 + 标签 + 连线全画在这上面 |
| 识别相关 | `PROMPT_NOUN` / `PROMPT_VERB_ADJ` / `PROMPT_BOXES`、`parseBoxList()`、`toBox100()`、`normalizeBoxes()` |
| 去重 | `groupOf()` / `boxA()` / `boxMid()` / `mergeDupes()` / `TWINS` |
| 绘制 | `draw()`、`avoidDot()`（编号防重叠）、`placeChipBeside()`（标签八方位避让）、`bigArrows`、`frameOn` |
| 方位 | `bearingOf()` / `pairColorOf()` / `bearHtml()` |
| 词条 | `buildEntries()` / `renderEntries()` / `dictHTML()` / `renderWrong()` |
| 自测 | `state.revealed` / `soloDots` / `checkTyped()` / `askReason()` / `addWrong()` / `addReport()` |

### server.py（只做三件事）
1. 静态文件服务（把项目目录当根）
2. `/api/name`：把图片 DataURL + prompt 转发给智谱，**绕开浏览器跨域**
3. `/api/dict`、`/api/dict-batch`：查词典 + 落盘缓存

关键常量：
```python
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODELS  = ["glm-4.5v", "glm-4v-flash"]   # 可用环境变量 LL_MODEL 覆盖
DICT_API = "https://api.dictionaryapi.dev/api/v2/entries/en/"
```
其他行为：
- `max_tokens: 2000`、`temperature: 0.1`、timeout 90
- 非 `4v-flash` 会塞 `body["thinking"] = {"type": "disabled"}`（关掉思考，否则太慢）
- 单张图 5–7 秒
- CORS 全开 `*`
- 前端**不能直连**智谱（会 400，浏览器直连被拒），必须走本地服务

### 数据形状
```js
box = {
  word: "tray",
  box:  { xmin, ymin, xmax, ymax },  // 0–100 百分比
  anchor: { x, y },                  // 0–100 百分比，编号挂在这儿
  kind: "n" | "v" | "adj",
  num: 7,                            // 显示编号，由 entries 顺序回填
  count: 1, aliases: [], zh, pos, ipa, eg, agent
}
```
坐标坑：模型可能返回 0–1、0–100、0–1000 三种单位，`normalizeBoxes()` 统一成 0–100。**改动识别解析时务必保持这一点**。

---

## 五、外部依赖

| 依赖 | 用途 | 备注 |
|---|---|---|
| 智谱 GLM（`glm-4.5v`） | 云端识别 | 需要 API Key，放在 `key.txt` 一行。Key 在 https://open.bigmodel.cn 申请，有免费额度 |
| 有道 `dict.youdao.com/jsonapi` | 英英释义 | 需要伪装 UA，否则 403 |
| `api.dictionaryapi.dev` | 词典兜底 | 免费，无需 key |
| Google Fonts 镜像 `miaoda.feishu.cn` | 字体 | 断网时退化成本地字体，不影响功能 |
| DETR（本机识别） | 离线兜底 | 只在页面内跑，不联网 |

**换 key**：直接改 `key.txt` 第一行，重启服务。

---

## 六、已知问题（都是真的，没修）

按严重程度排：

1. **框的精度就是上限**。`glm-4.5v` 的坐标能力有限，会出现"tree 框罩住整栋楼""tray 框和盘里的红薯框几乎重合"这种。试过让它二次复核（`PROMPT_BOXES` + `refineBoxesAsync`），只能略微收紧，解决不了。**这是当前体验的最大短板。**
2. **识别词汇不稳定**。同一张图每次跑，词表会变（10 个、11 个、18 个候选都可能）。因为温度设了 0.1 但模型仍有随机性，且两路 prompt 并发。
3. **"词认错了"反馈后，那个词仍留在列表里、仍算正确答案**。只是记了一笔。要不要当场灰掉/打叉/从图上撤掉，用户还没拍板。
4. **方位提示的判据是几何距离**，不是语义。所以偶尔会给"手套在围裙下面"这种没意义但不算错的提示（已用 5.5% 阈值压到很少）。
5. **两个编号完全重合时，颜色也救不了**（一个圆点只有一层颜色）。只能靠悬停单看。
6. **手机版不可用**（没维护）。
7. `git config user.email` 是占位 `zengguohui@users.noreply.github.com`，提交作者可能不显示为他的 GitHub 账号。
8. **90 多张过程截图约 80 MB 没有上传**（`.gitignore` 排除了）。要留档得另开 `docs/history/` 分批传，或压成对比长图。
9. README 的措辞有时滞后于实现（每次改完要同步，这次已同步到 `fbdc958`）。

---

## 七、走过的死路（**不要重复尝试**）

这些是实际试过、确认没用的，写下来是为了省时间：

- **DETR 降阈值**提高召回 → 只是更多垃圾框
- **2×2 分块识别** → 拼接后坐标错乱，收益抵不过成本
- **OWL-ViT 的 WASM / WebGPU 版本** → 浏览器内跑不动
- **CLIP zero-shot / MobileCLIP** → 类别不受控，认出来的词很怪
- **本机装 torch / ultralytics / onnxruntime** → 用户环境不接受重依赖，且启动慢
- **有道 `webster` / `oxford` 字段** → 加密，解不出来
- **纯编辑距离纠错**（`bestD <= 2`）→ 把 table 误判成 ladle
- **`#canvas max-height` 一屏方案** → 比例算错，图变形
- **glm-5.3 / 4.6 / 4.7 图片输入** → 直接 400
- **glm-5.4** → 框质量确实更好，但**一张 43.7 秒 / 4006 tokens，且思考关不掉**，不可用
- **手动拖框** → 用户明确否决并删除："又不能使下一次识别更准，浪费时间"
- **"把挨得近的几个编号一起显示"** → 用户否决："其他的都隐藏了就你这些显示很突兀"
- **`Start-Process -WindowStyle Hidden` 起 server.py** → 秒退
- **vbs 静默启动** → 不生效
- **GitHub 新建仓库页的可见性下拉** → 点不开，改用 URL 加 `?visibility=private`
- **`--dump-dom` 直接管道给 PowerShell** → 报 "Native execution failed"，必须 `Start-Process -RedirectStandardOutput`

---

## 八、怎么调、怎么验（接手必读）

### 改完必做：语法检查
```powershell
cd "D:\豆包做的拍照识别单词\lens-lexicon"
node "C:\Users\34586\AppData\Local\Temp\syntax.js"
# 期望：inline scripts: 1
#       script#0 语法 OK (N chars)
```
这个脚本会抽出 `<script>` 内容用 `new Function` 编译，**语法错会直接报行号**。单文件 4600 行，没有它等于闭眼改。

### 截图（视觉验收）
必须**后台跑**，否则会超时：
```powershell
$c="C:\Program Files\Google\Chrome\Application\chrome.exe"
Start-Process -FilePath $c -ArgumentList '--headless=new','--disable-gpu','--hide-scrollbars',
  '--no-first-run','--window-size=1440,1250','--virtual-time-budget=90000',
  ("--user-data-dir="+$env:TEMP+'\llsXX'),
  '--screenshot=D:\...\预览-xx.png',
  'http://127.0.0.1:8787/?img=http://127.0.0.1:8787/_t2.jpg&quiz=1' -Wait -NoNewWindow
```
要点：
- `--virtual-time-budget=90000` 要够（识别要 5–7 秒）
- `--user-data-dir` 每次换新目录，避免缓存
- `_t2.jpg` 是测试图副本（从桌面图复制到项目目录，服务能直接访问）

### 抓 DOM 验证渲染
```powershell
Start-Process -FilePath $c -ArgumentList '--headless=new','--dump-dom',URL `
  -RedirectStandardOutput "D:\...\_dump.html" -Wait -NoNewWindow
Select-String -Path _dump.html -Encoding utf8 -Pattern 'class="bear"'
```

### 调试用 URL 参数（正式使用用不到）
| 参数 | 作用 |
|---|---|
| `?img=<url>` | 直接加载一张图 |
| `?quiz=1` | 进答题态（词遮住） |
| `?reveal=1` | 全部揭晓 |
| `?scene=objects\|actions\|adjectives\|sentence` | 指定档位 |
| `?hover=词` | 模拟鼠标停在某条上 |
| `?frames=1` | 打开全部框 |
| `?labels=1` | 贴出全部词标签 |
| `?unlock=1` | 解锁全部步骤 |
| `?build=1` / `?sp=1` | 拼句台 / 说一句 |
| `?try=词` | 预填某个词 |
| `?def=1` | 展开释义 |

完整列表 grep `URLSearchParams` 就能看全。

### 本地存储
```
lens-lexicon.mode.ver    识别模式
lens-lexicon.quiz.v1     自测开关
lens-lexicon.solo.v1     只看当前
lens-lexicon.frames.v1   全部框
lens-lexicon.labels.v1   全部词
lens-lexicon.tap.v1      点图查词
```

---

## 九、Git 与 GitHub

- 仓库：**https://github.com/guohuizeng/lens-lexicon**（**私有**）
- 分支：`main`，HEAD = `fbdc958`
- 凭证：Windows Git Credential Manager 已缓存，`git push` 不需要重新登录
- 配置：`core.autocrlf false`、`core.quotepath false`、`user.name "Zeng Guohui"`
- 钩子：`.git/hooks/pre-commit` 会拦 `key.txt`（实测 `git add -f key.txt` 会被拒）
- 一键提交：双击 `提交.bat`，或在命令行 `git add -A && git commit -m "..." && git push`

**历史（8 次提交）**：
```
fbdc958  方位改成比实物：悬停时同时框出两边的东西
5a52cb8  挤在一起的编号改成一青一红，答题时给方位
e30f284  挤在一起的两个编号，词下面给一句方位暗示
751f831  标签定位重写：八方位紧贴编号、默认只贴当前词
c36fb08  修五处：错题入口、追问、词认错了、解锁提示、只看当前
061e7e4  README 补充开机自启
9deeb0f  添加一键提交脚本与密钥钩子
8cf897f  init: 镜头词条第一版
```

---

## 十、这个用户要什么（比代码更重要的部分）

接手的人最容易在这些地方翻车，列清楚：

### 工作方式
- **要"说到做到"**：做不到就说做不到，不许编。他会逐条验收，编一个细节就会失去信任。
- **先看截图再验收**：改完必须自己截图看，不能只说"改好了"。
- **导师式共创**：他要的是"帮我判断 + 讲清代价"，不是"你说什么我做什么"。**明确说过"不要只是附和我"**。方案有坑要直接说。
- **结构化**：对比就给清单，解释就给分层，别糊成一段话。

### 审美（必须遵守）
- 米白纸感 + 墨色 + 朱红，serif + mono，**标本/词典批注**风格
- **不要 emoji**
- 不要渐变、不要圆角卡片堆、不要"AI 味"（蓝紫渐变、发光、玻璃拟态）
- 重细节：字号、行高、间距、对齐，他能一眼看出"这里歪了"

### 他反复强调过的规则
- 点击/悬停只亮框，揭晓靠核对
- 外框只看范围，**不能当点击热区**
- 点图查词必须是开关，默认关
- 同一单词只标一次，同物异名只给一个编号
- **不要让人手动拖框**
- 揭答案后不得自动跳下一行
- 电脑端图片必须一屏看完，不用滚
- 标签必须能看出指哪个物体
- 错题入口不能孤立在最上面
- 追问不能被重绘吞掉
- 提示语不能挤歪照片区
- 答题时只显示当前序号（有开关）
- "全部词"不默认打开
- **不要把挨得近的几个编号一起显示**

### 他最近在纠结的
- 识别框不准这件事，他已经知道"不可避免"，但希望有补救手段
- 方位提示要不要更"像人话"（用中文名先说是什么东西），他还没定
- 要不要把仓库改公开当作品集

---

## 十一、未决问题（等他拍板）

1. 「词认错了」之后，那个词要不要当场灰掉 / 从图上撤掉？
2. 答题时要不要直接给中文名（`tray → 托盘`）？给了难度降一档，但符合 think-in-English 的"先认物"。
3. 仓库要不要从私有改公开（他有保研/求职作品集需求）？
4. 提示浮层（toast）固定 4.6 秒，要不要改成 7 秒或"点一下才消失"？
5. 90 多张过程截图要不要留档上传？

---

## 十二、如果要继续做，建议的下一步

按性价比排：

1. **换更好的视觉定位模型**（这是最大瓶颈）。重点看：Qwen-VL 系列、GPT-4o 级别的 grounding、或专门的 open-vocabulary detector 的云端 API。要求：单图 < 8 秒、能返回多个框、坐标够准。换的时候只需改 `server.py` 的 `API_URL` / 请求体，前端 `normalizeBoxes()` 不用动。
2. **把"框指歪了"的数据用起来**：现在已经记下来了，但没有反馈回路。可以让它在下次识别同一张图时，把用户否认的框降权或重算。
3. **识别结果缓存**：同一张图重复识别，直接给上次的结果（加个"重新识别"按钮），省时间和 token。
4. **做真正的手机版**：现在是半成品。要做的话得重排布局（拍照优先、结果卡片化），不能沿用电脑端的双栏。
5. **加"复习"模式**：错题本现在是记录，不是复习。可以做成"隔天再考一遍"。

---

## 十三、一句话交接

> 单文件前端 + 标准库 Python 代理，跑在 `127.0.0.1:8787`，靠智谱 `glm-4.5v` 认图、有道查释义，把一张照片变成"编号 + 词条 + 四步自测"。框架和交互已经很细，短板只有一个：**框不够准**。改之前先读第十节，那个比代码重要。

---

*文档生成时间：2026-12-16 ｜ 对应 commit `fbdc958` ｜ 维护者：曾国辉*