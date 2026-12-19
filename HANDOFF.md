# 镜头词条 Lens Lexicon · 项目交接文档

> 这份文档是写给接手的 AI / 开发者看的。原主体记录了 2026-12-16 至 2026-12-17 的设计决策与历史试错；后来项目继续增加了手机端实现，原文若与第十七节冲突，以第十七节和当前代码为准。
> 当前核对日期：2026-12-19（Asia/Shanghai）；当前 HEAD：`50f73be`。工作区还有未提交改动和本机测试资料，接手前先看 `git status --short`，不要清理或用 `git add -A` 一键提交。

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
- **场景是识别完之后的一行注解，不是流程里的关卡**：右栏照片信息下面有一行小字 `这张图 · 菜市场　改`，点开才展开标签（菜市场 / 厨房 / 商店 / 街道 / 工地 / 室内 / 其他…）。改了就整批重跑，编号全变。
  - **为什么不做成上传后必答的弹窗**：做过对照实测，同图同 prompt，只改场景这一个变量——
    - 不告诉它场景：`red apron` / `shiny counter` / `wrapped corn`，三条全成立；
    - 告诉它「菜市场」：几乎一样；
    - 故意告诉它「工地」：变成 `red apron with white text` / `red sweet potatoes` / `wrapped corn cobs` / `shiny counter surface`，词变啰嗦。
    - 结论：治好 `steaming sweet potatoes` 这类编造的是**提示词判据 + `why` 字段 + 回来对账**，不是场景。场景给错反而让词长出多余修饰。所以它只配做一个「事后可改的修正开关」，不配在每次传图时挡一道。
  - 选过的记在 `localStorage` 的 `lens-lexicon.place.v1`，下次同图默认沿用。
  - 调试：`?place=stall` 直接指定，`?place=厨房` 这类任意字符串也吃；`?popen=1` 让标签一开始就是展开的。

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
- 特别大的框（`bigObj`，面积 > 3500 百分比单位）以前会补一个小箭头指向中心点，**已删**（用户说"怎么还在啊这个箭线"）。
- 编号被自动推开过时**不再牵线**（原来有一条细线接回物体真实位置 + 端点小红点，已删）；标签被边界挤开时**也不再牵虚线和箭头**（已删）。原因都是同一条：用户会把线读成"A 指向 B"，方向一含糊就是误导。现在归属只靠"紧贴"表达。
- **画面上现在一根线、一个箭头都没有了。** 不要再加任何"指向性"的辅助线。
- **「换一张」按钮已从设置面板搬到下方固定工具条**（`tb-side` 里，`#btnReset`，`.tb-new` 朱红描边）。每次换图都要点，藏在设置里太麻烦。设置面板里剩下的都是配置项（云端/本机、阈值、中文、同词一次、手机地址）。

### 4. 答题（核心）
- 每条前面一个输入框：想到什么打进来，回车或点「核对」。
- 打对了：词条展开，显示英文、音标、词性、英英释义、例句，可以点「跟读」（正常速读一遍 + 慢速一遍）。
- **打对了会自动把光标送到下一条还没答的输入框**（`focusNextPending()`），手不用离开键盘；跳到哪一条，左边就亮哪一条的框、并开始闪。答完这一档会提示"这一档已经全部答完了"。
- 想不出来：直接点「答案」，**不用先清空输入框**。点「答案」和打错都**不跳**——那时候你还没学会，跳走就是在催。拼写差一点（`quizMatch` 命中但不算对）也不跳。
- 「只看当前」开关（默认开）：答题时图上只留你正在答的那个编号，其余让开。
  - 历史坑：早期版本**揭晓后一律自动 focus 下一行**，导致左边框乱跳，已删；现在是"只有答对才跳"，两个行为要分清，别再改成无条件跳。
- **光标停在某一格输入框时，那个编号自己会一闪一闪**：明暗为主（透明度 0.3→1.0，正弦呼吸，1.1 秒一个来回），再带一点点胀缩（0.96→1.06 倍）。暗的时候几乎透明、能看见底下是什么东西，亮的时候清清楚楚是个号码。**不要加外圈、水波纹、光环一类的附加元素——用户明确否决过一版"水波纹"**。离开输入框立刻停，不输入时一帧都不多画。
  - 实现：圆点整块绘制包在 `ctx.save()` + `globalAlpha` 里，半径用 `rr = dotR * (0.96 + 0.1 * pk)`。
  - 循环：`pulseLoop()` + `startPulse()` / `stopPulse()`（focusin / focusout 触发），自适应降频（单帧 > 9ms 就降到约 15fps）。
  - 调试：URL 加 `&focus=词` 假装光标停在那一条；`&pk=1` / `&pk=0` 把亮度钉死在最亮/最暗（截图对比用）；`&pdbg=1` 在照片左上角打印 `focus / quiz / hover`；`&autoanswer=3` 自动答对前 3 条、用来验证"答对自动跳下一条"（**不要和 `&unlock=1` 一起用**，unlock 会把全部词先揭开，测试失效）。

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

### 7. 挤在一起的编号 —— 做过一版，**已全部撤掉**

曾经做过：两个编号距离 < 5.5% 时判为"分不清"，图上给一青一红双色圆点 + 右边词条给方位词（`↑ above 04` / `↓ below 03`）+ 悬停时同时框出两个真实物体（红实框 + 青虚线参照框）。

**用户连续三轮否决，现已全部删除**：
1. 第一版"只把挨得近的两个一起显示" → 否决："其他的都隐藏了就你这些显示，不是很奇怪吗"。
2. 第二版"给方位词 + 双色" → 否决："这个位置关系和颜色算了吧，去掉，感觉你根本没明白我说的意思"。
3. 用户真正想要的是**图中真实事物的相对位置**，不是**编号之间的相对位置**——我第三次才理解对，但那时他已经不想在这个方向继续投入了。

现状：所有编号一律墨色 `rgba(20,20,17,.92)`，只有"正在答的那一个"是朱红 + 闪烁。方位色、方位词、参照框一根不剩。函数 `bearingOf` / `pairColorOf` / `bearHtml` 保留在文件里但已停用（有 ⚠️ 注释），**不要再调用**。

这说明一件事：用户不接受"用额外标注去解释标注"的方案。他觉得这是叠床架屋。如果以后还要解决"两个东西离太近分不清"，应该从**识别层**下手（让模型给更准的中心点、或干脆不给挨得太近的第二项），而不是在画面上再加一层。

### 7.5 动作和形容为什么会"不符合场景"，已经怎么治

用户原话："动作还有形容我觉得是不是需要改进一下，我感觉就是有时候可能会不符合这个场景。"实测确有两类：

| 症状 | 例子（菜市场测试图） | 根因 |
| --- | --- | --- |
| 拿常识补，不是看图说话 | `steaming sweet potatoes`——托盘里的红薯是凉的 | 模型按"红薯摊应该热气腾腾"的先验填 |
| 动作飘到别人身上 | `arranging the tray`——框标在包炸物的人身上，托盘根本不在他手边 | 两路并发，动作那一路不知道名词那一路认出了什么 |

已经落地的四道堵口（都在 `index.html`）：

1. **场景可选**（见 §二.1）：选了就拼进两路 prompt 的 `placeHead()`，不选就不写。注意这是**可选修正**，不是必需前提——对照实测里它对出词质量没有可测影响，别把它当成解决方案去优化。
2. **判据进 prompt**（`PROMPT_VERB_ADJ`）：
   - "写每一条之前先问自己一句：这条我能用手在图上指出来吗？"
   - 禁止靠常识补的词（热、香、新鲜、刚出锅、整齐），除非看得见热气/水汽/污渍。
   - 只写**定格这一秒**正在发生的：手里还空着就是 `reaching for`，不是 `picking up`。
   - `arranging / sorting / organizing / tidying / cleaning / wiping` 这类"整理"动词，看不见东西被搬动或被擦就一条都不许写（`arranging the tray` 就是这么禁掉的）。
   - `a` 只留三种看得见的状态：包裹 / 表面反光或潮湿 / 颜色；禁温度、气味、评价、`marbled` 这类生僻词。
3. **要求每条带 `why`**：一句中文写"凭什么这么报"，凑不出证据就不许报。这是抑制编造最有效的一条。
4. **回来对账** `auditVerbsAdj()`：动作的框中心必须落在某个已确认的东西里（允许 12% 宽容），落在谁身上就把 `agent` 覆盖成那个词；形容的框也得跟东西有实质重叠，**但面积 > 1200（占画面 12% 以上）的台面、墙面不追究**。对不上的整条打 `b.drop`，`boxesForScene()` 遇到 `drop` 直接跳过。
   - 关掉对账：`?audit=0`。

实测（同一张菜市场图，`place=stall`）：

- 形容档：`steaming sweet potatoes`、`marbled countertop` 消失，换成 `red apron` / `stacked sweet potatoes` / `shiny counter` / `wrapped corn`，四条全部能在图上指出来。
- 动作档：`arranging the tray` 消失，留下 `holding a plastic bag` / `standing behind the counter` / `reaching for the pastries`，三条全部成立。代价是条数从 3–4 掉到 2–3——宁缺勿错。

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
| 绘制 | `draw()`、`avoidDot()`（编号防重叠）、`placeChipBeside()`（标签八方位避让）、`frameOn`、`pulseLoop()`（编号闪烁） |
| 方位（**已停用，勿调用**） | `bearingOf()` / `pairColorOf()` / `bearHtml()` |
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
4. ~~方位提示的判据是几何距离，不是语义~~ —— 整套方位功能已删，这条作废。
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
| `?quiz=0` | 强制关掉自测，直接看词（对比动作/形容质量时用） |
| `?place=stall` | 直接指定场景，也可写 `?place=食堂窗口` 这种任意字符串 |
| `?popen=1` | 场景标签一开始就是展开的（核排版用） |
| `?audit=0` | 关掉动作/形容的回来对账，看模型原始输出 |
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
lens-lexicon.place.v1    这张图是哪儿（场景标签，写进提示词用）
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
- **画面上不许有任何引线、箭头**（标签箭头、编号接回线、大框小箭头，三类全删过）。理由：线一出来就会被读成"A 指向 B"，方向含糊就是误导
- **不许在画面上再叠一层解释性标注**（方位词、青红双色、参照虚线框都被否决过）
- 正在答的那个编号要"自己闪"，不要在旁边加光圈/水波纹
- 常用按钮（如「换一张」）不要藏在设置里

### 他最近在纠结的
- 识别框不准这件事，他已经知道"不可避免"，但希望有补救手段
- **"两个实物挨太近分不清"这个问题，他已经明确拒绝"在画面上再加标注"这条路**（方位词、双色、参照框全被否决）。以后要碰，只能从识别结果本身想办法
- 要不要把仓库改公开当作品集

---

## 十一、手机端（2026-12-17）

### 为什么要做
他原话：「这个东西本来就是手机用的，随拍随用，电脑上的话还得导入照片太麻烦了。」
所以手机端不是"把桌面缩一缩"，是主场景。

### 怎么用（给他自己的操作步骤）

> ⚠️ **这段是旧方案，已被第十二节取代。** 下面是"电脑开服务 + 同 WiFi"那套，只作为本地开发/没有网络时的退路保留。他真正日常用的是 `https://guohuizeng.github.io/lens-lexicon/`，不需要电脑、不需要同一个 WiFi。

1. 电脑上双击 `启动.bat`，页面打开后，空态选图按钮下面会显示一行：`手机打开 172.22.163.30:8787　点一下复制`
2. 手机连**同一个 WiFi**，浏览器地址栏输 `172.22.163.30:8787`（或从电脑上复制）
3. 页面上点「相册 / 拍照」，选完自动识别，跟电脑上一样答题
4. 建议在手机浏览器里"添加到主屏幕"，下次点图标就进

**打不开就是防火墙**：Windows 只放行了旧路径的 `D:\programs\python313\python.exe`，
而实际跑服务的是 `C:\Python314\python.exe`，路径不匹配 → 入站被拦。
双击 `手机连不上点我.bat`（弹 UAC 点"是"），加一条**按端口**的规则 `镜头词条 8787`，以后换 Python 路径也不失效。

### 布局方案（`@media (max-width: 820px)`）
整页**不滚**，分三段：
- 报头：只留「镜头词条」，`brand-line` / `mast-meta` / `h1 em` 全隐藏
- 照片：`.stage-col` 固定 `flex:0 0 auto`，`#canvas{max-height:40dvh}`
- 词条：`.lex-col` 是**唯一滚动容器**，`padding-bottom:calc(104px + env(safe-area-inset-bottom))` 给底部条让位
- 底部：`.toolbar-dock` 仍 `position:fixed`，两行——四档 tab（东西/动作/形容/说一句）+ 一排（自测 / 换一张 / 设置 / 导出），四个按钮 `flex:1 1 0` 均分

### 手机专属改动
| 改动 | 原因 |
|---|---|
| `<meta viewport>` 加 `interactive-widget=resizes-content` | 安卓弹键盘时把视口压小，输入框不被遮 |
| 空态按钮文案改成「相册 / 拍照」（`.btn-txt[data-m]`） | 手机上「选择照片」打开的就是相册，写着"选择照片"名不副实 |
| `.qb-sub` 那段说明加「怎么用 / 收起」开关，手机首次进来自动收起 | 不收起来首屏一条词都看不到（实测：844 高的屏，说明占了 160px） |
| `LEXICON` 和「词条」并成一行，`.lex-total small` 隐藏，`.caption` 压到 8.5px | 竖向空间金贵，省出约 50px 给词条 |
| `.qin` 加 `autocorrect="off" enterkeyhint="done" inputmode="text"` | iOS 自动纠错/首字母大写会把 `tray` 变成 `Tray`，核对直接判错 |
| `#canvas{touch-action:manipulation}` | 双击编号记一笔别被浏览器当成缩放 |
| 点编号后 `li.scrollIntoView` | 手机上词条在照片下面，不滚过去只听见声音看不到字 |
| `.dz-lan` 只在桌面显示 | 手机已经在用了，不需要再看地址 |

### 截图/验证的坑（重要）
**Chrome headless 的 `--window-size` 有最小宽度 ≈ 504px**，写 `390,844` 实际视口是 504，截图却裁成 390 宽 → 右边 114px 被切掉，看起来像"横向溢出"，其实是假象。
判据：`?diag=1` 会把 `vw=` 写进 `document.title`，`--dump-dom` 抓 `<title>` 就能看到真实视口。

**要真验 390 宽，用 `_shot.html`**：一个 390×844 的 iframe 包住主页面，
`chrome --window-size=390,844 --screenshot ... "file:///.../_shot.html?<参数>"`。
代价是 iframe 里等不到云端识别结果（virtual-time 管不到 iframe 的网络请求），
所以**有内容的布局用 `--window-size=504,844` 截**（504 宽 ≈ 横向手机，样式同档），
**无内容/排版用 `_shot.html` 截 390**。

### 没做的（他知道）
- 手机上没有「框指歪了」的入口：桌面靠双击，iOS 触屏 `dblclick` 不稳，得改成**长按 600ms**
- 识别一次 20–30 秒，手机上干等没有进度条（overlay 只有文字）
- 同一张图重复识别没有缓存，切档（东西→动作）要重跑一遍
- IP 是 DHCP 分的，路由器重启可能变；要么配静态 IP，要么页面自动发现

---

## 十二、从局域网到真应用：GitHub Pages + 自己填 key（2026-12-17）

### 为什么要改

他原话：「手机端不就是一个网页吗，我要的是一个应用能做到吗，而且还要什么同一个 wifi，还要电脑在旁边才能使用？？？限制这么多我咋用啊？」

一句话总结：**之前那套（电脑开服务 + 同 WiFi + 防火墙放行）是架构选错，不是手机的限制**。要能真正随拍随用，页面必须有一个公网地址。

### 实测出来的硬约束（别推翻，这些是跑出来的，不是猜的）

| 服务 | 浏览器直连 | 证据 |
|---|---|---|
| 智谱 `open.bigmodel.cn` | ❌ 不行 | 响应里**没有** `Access-Control-Allow-Origin`，浏览器直接拦 |
| 硅基流动 `api.siliconflow.cn` | ✅ 可以 | OPTIONS 回 `access-control-allow-origin: *`；假 key 实测回 `401 {"code":30014,"Token is invalid."}`（说明请求真的发出去了） |
| 阿里百炼 `dashscope.aliyuncs.com/compatible-mode/v1` | ✅ 可以 | 同上；假 key 回 `401 Incorrect API key provided` |
| `api.dictionaryapi.dev` | ✅ 可以 | 查音标/释义/发音，`access-control-allow-origin: *` |

**关键认知**（跟他解释过，他一度以为"用我自己的 key 是不是就能连智谱"）：CORS 是**服务端开门**，跟 key 是谁的无关。智谱不给任何网页开门，他自己注册的 key 一样被拦。所以他"让大家填自己的 key"这个产品思路完全成立，但**只能选硅基流动或阿里百炼**，智谱只能留在本地代理里。

### 现在的架构

纯静态单文件前端，**没有任何后端**：

- 页面托管在 GitHub Pages（HTTPS，公网可访问）
- 用户在设置里选服务商、填自己的 key
- 浏览器直接 `fetch` 服务商的 OpenAI 兼容接口
- key 只存在这台设备的 `localStorage`（键 `lens-lexicon.api.v1`），不上传、不经过任何中间服务器
- 他自己手机测试时用的 key 和将来别人用的 key 完全隔离 —— 每个人花自己的额度

### 代码里的关键位置（改之前读这里）

- `PROVIDERS`：三档服务商定义（`silicon` / `dashscope` / `proxy`），位置在 `const CLOUD_BASE` 附近
- `apiCfg` + `loadApiCfg()` / `saveApiCfg()` / `apiReady()` / `apiBaseUrl()` / `apiModelName()`
- `fetchNameDirect()`：直连版识别请求，OpenAI 兼容格式，`temperature:0.1`，`max_tokens:2000`
- `fetchNameText()`：分流器 —— 直连走 `fetchNameDirect`（2 次重试），否则走旧的 `/api/name`
- `fetchDictDirect()`：查 `api.dictionaryapi.dev`，归一成和原来一样的 `{word, found, ipa, audio, meanings}`
- `prefetchDicts()`：直连模式下直接 return（那个服务没有批量接口）
- `pingCloud()` / `updateCloudUI()` / `testApi()`：直连模式不探测本机服务，只判断 key 在不在

`proxy` 这一档保留着，是为了本地开发（`server.py` + 智谱）不废掉。

### 部署到 GitHub Pages 的完整步骤（已做完，留作复现）

1. 仓库 `guohuizeng/lens-lexicon` 从 private 改 public（Settings → 页面最底 Danger Zone → Change visibility → 三步确认 → **要重新输 GitHub 密码**）
2. Settings → Pages → Source 选 `Deploy from a branch` → 分支 `main` / 目录 `/ (root)` → Save
3. 等 1–2 分钟，地址是 `https://guohuizeng.github.io/lens-lexicon/`

**操作坑（下次别浪费时间）**：

- GitHub 那个 `Change visibility` 按钮**用普通 click 点不开**（React 菜单），要用 JS 直接 `document.getElementById('visibility_menu-button').click()`，菜单才出来
- 确认弹窗是**三级**，每一级按钮都是同一个 id：`repo-visibility-proceed-button-public`
- 最后一级会跳 `settings/set_visibility` 要求**重新验证身份（Sudo mode）**，必须用户本人输密码，Agent 做不了

### 实测性能（决定了为什么必须加缓存）

- 首页 275KB，gzip 后 87KB，`Cache-Control: max-age=600`
- **国内访问 `guohuizeng.github.io` 每次 5–12 秒**（多次实测：9.4s / 5.4s / 10.3s / 12.3s），不是首次慢，是链路本身慢
- 手机上每次点开都等十秒是不能忍的 → 所以加了 `sw.js` 做离线缓存

### `sw.js` 的约定（改完 index.html 必须做的一件事）

策略：同源 GET → **cache-first，命中立刻返回，同时后台静默拉新版**；跨域（API）一律放行、不拦截、不缓存。
注册条件：`location.protocol === 'https:'` —— 本地 `http://127.0.0.1` 不注册，开发不受影响。
缓存清单：`./`、`index.html`、`manifest.json`、`icon.svg`、`icon-180/192/512.png`。

**改完 `index.html` 之后，一定要把 `sw.js` 里的 `VERSION` 从 `v1` 改成 `v2`（再 `v3`…）**，否则浏览器认为 sw.js 没变、不会重新拉 shell，用户手机上永远看旧版。这个坑很隐蔽，已经踩过一次：页面被 `max-age=600` 的旧缓存顶着，`document.querySelectorAll('script').length` 只有 2 个（新版应该是 3 个），差点误判成"注册代码没生效"。

### 密钥安全（他反复强调过）

- `key.txt`、`dict_cache.json` 从来没进过仓库：`git log --all --full-history -- key.txt dict_cache.json` 为空
- 线上验证：`https://guohuizeng.github.io/lens-lexicon/key.txt` → **404**
- `.git/hooks/pre-commit` 会拦 `key.txt`
- **公开仓库意味着 `index.html` 里的提示词（`PROMPT_NOUN` / `PROMPT_VERB_ADJ` / `PROMPT_BOXES` / 四档出题词）和全部前端逻辑，任何人都能 F12 看到**。他表态：「先 A 吧，反正做的又不好，先公开没人会在意的」—— 接受这个代价，但这是他拍板的，不是你替他决定的
- `server.py` 一并公开（含智谱 endpoint 和 prompt 结构），不含 key

### 手机上怎么用（他真正会走的那条路）

1. iPhone Safari 打开 `https://guohuizeng.github.io/lens-lexicon/`
2. 分享 → 添加到主屏幕
3. 从主屏图标进入（`display:standalone`，没有地址栏）
4. 第一次进去点「设置」→ 模型服务选「硅基流动」→ 粘贴自己的 key → 保存 → 「测一下」
5. 之后拍照 / 相册选图即可；第二次起走本地缓存，不再等链路

**没验证的**：iPhone 上的实际观感（本机没有 iPhone）；`<input capture>` 能否直接调起相机；standalone 全屏下底部 `env(safe-area-inset-bottom)` 是否贴合。

### 还没解决的

- ~~用户手上没有可用的 key~~（已于 2026-12-17 晚解决，见第十六节：硅基流动 + `Qwen3-VL-8B` 已跑通，名词 4.1 s、动作 7.2 s）
- 国内访问 GitHub Pages 慢（5–12 秒）。若他手机实测不可接受，备选是 Cloudflare Pages / Vercel（国内都不稳），真正的解法是国内 CDN + 已备案域名
- `fetchDictDirect` 只验了 CORS 头，没在页面里真跑过一次释义渲染

---

## 十三、未决问题（等他拍板）

1. 「词认错了」之后，那个词要不要当场灰掉 / 从图上撤掉？
2. 答题时要不要直接给中文名（`tray → 托盘`）？给了难度降一档，但符合 think-in-English 的"先认物"。
3. 仓库要不要从私有改公开（他有保研/求职作品集需求）？
4. 提示浮层（toast）固定 4.6 秒，要不要改成 7 秒或"点一下才消失"？
5. 90 多张过程截图要不要留档上传？

---

## 十四、如果要继续做，建议的下一步

按性价比排：

1. **换更好的视觉定位模型**（这是最大瓶颈）。重点看：Qwen-VL 系列、GPT-4o 级别的 grounding、或专门的 open-vocabulary detector 的云端 API。要求：单图 < 8 秒、能返回多个框、坐标够准。换的时候只需改 `server.py` 的 `API_URL` / 请求体，前端 `normalizeBoxes()` 不用动。
2. **把"框指歪了"的数据用起来**：现在已经记下来了，但没有反馈回路。可以让它在下次识别同一张图时，把用户否认的框降权或重算。
3. **识别结果缓存**：同一张图重复识别，直接给上次的结果（加个"重新识别"按钮），省时间和 token。
4. **手机端再往前一步**：布局已经有了（见第十一节），缺的是这三样——① 触屏长按替代双击，做「框指歪了」的入口；② 识别那 20–30 秒给个真进度（现在只有一行字）；③ 同图缓存，切档不再重跑。
5. **加"复习"模式**：错题本现在是记录，不是复习。可以做成"隔天再考一遍"。

---

## 十五、一句话交接

> 单文件前端，托管在 `https://guohuizeng.github.io/lens-lexicon/`，用户自己填硅基流动/阿里百炼的 key，浏览器直连，没有任何后端。把一张照片变成"编号 + 词条 + 四步自测"。框架和交互已经很细，识别质量已经验过（硅基流动 `Qwen3-VL-8B`，名词 4.1 s、动作 7.2 s，书桌图 v 正确给 0 条、菜市场图给出 reaching for / handing over）。剩下的短板是**框不够紧**（`wooden desk` 这种会框住半张桌子）和**没有真机验证**（iPhone 上的观感、相机调起、安全区都没试过）。改之前先读第十节，那个比代码重要。

---

## 十六、换到硅基流动：模型选型实测与动作档定稿（2026-12-17 晚）

### 平台现状

- 用户拿到硅基流动 key（`pk-` 前缀，不是 `sk-`，实测可调通）
- `GET /v1/models` 返回 91 个模型
- **`Qwen/Qwen2.5-VL-72B-Instruct` 已从列表消失** —— 代码里原先写死的那个模型早就下线了
- 当前可用视觉模型：`Qwen/Qwen3-VL-32B-Instruct`、`Qwen/Qwen3-VL-30B-A3B-Instruct`、`Qwen/Qwen3-VL-8B-Instruct`、`Qwen/Qwen3-Omni-30B-A3B-Instruct`、`PaddlePaddle/PaddleOCR-VL-1.5`（OCR 专用）
- 硅基流动 `Access-Control-Allow-Origin: *`，浏览器可直连
- 送 16 元代金券，**需实名认证才到账**；余额为负时代金券冻结

### 关键结论：32B 输给 8B

同一个 prompt（10–12 条、贴边外框、0–1000 坐标），同一张书桌图：

| 模型 | 耗时 | 条数 | 质量 |
|---|---|---|---|
| `Qwen3-VL-32B-Instruct` | **87.8 s** | **60+** | 严重跑飞：`corner` `light` `shadow` `side` `top` `object` `item` `image` `photo` 全来了，completion 打满 2000 token |
| `Qwen3-VL-8B-Instruct` | **7.2 s** | **10** | 全部是真东西：laptop / desk / chair / plant / book / cup / bottle / phone / keyboard / window |

32B 的框和 8B 前 10 条几乎一致（定位能力不是问题），**问题在指令服从**：它把"列出物体"理解成"描述这张图里一切名词"。参数量大不等于听话。

**结论：`PROVIDERS.silicon.model` 定为 `Qwen/Qwen3-VL-8B-Instruct`。**

### 动作档：把"活人门槛"写进 prompt

旧版 prompt 在 8B 上同样失败——书桌图没人，它却给了 6 条：

```
resting on the desk / sitting on the windowsill / placed beside the laptop
standing on the desk / lying on the desk / placed next to the phone
```

`agent` 字段全是 laptop / plant / cup / phone。**把"某物在某处"当成动作**，这是视觉模型的通病，不是某一个模型的问题。

新判据（已写入 `PROMPT_VERB_ADJ`）：

1. **两步走**：先明确判断"图里有没有活人在做事"，再输出
2. **套句式**：把每条 v 套进「___ is ___」——填进去是 laptop / cup / plant / tray，就不是动作，删
3. **负面清单**：`resting on / sitting on / placed beside / standing on / lying on / hanging on / leaning against` 全部点名禁止
4. **无人图 v=0**：明确写"图里没有活人，v 就是 0 条，一个都不给，别凑"

实测：

| 图 | v | a |
|---|---|---|
| 书桌（没人） | **0 条** | 5 条：wooden desk / open book / stacked books / green plant / glass bottle |
| 菜市场（有人） | **2 条**：reaching for the pastries、handing over a bag | 2 条：wrapped corn、stacked sweet potatoes |

线上端到端（`https://guohuizeng.github.io/lens-lexicon/`）复验通过，`auditVerbsAdj` 没有误删。

### 名词档：补负面清单

8B 在无约束时同样会输出 `corner / light / shadow / side / object / item`。已在 `PROMPT_NOUN` 里点名禁止，并加了"只给 10–12 条，第 13 条开始一条都不要"。

菜市场图线上结果 14 条：person / tray / sweet potato / corn / bag / apron / hat / mask / hairnet / sign / light / ceiling / window / counter —— `tray` 没被叫成 plate，`hairnet`、`sweet potato` 都对。`light` / `ceiling` / `counter` 是画面里真实存在的东西，算合格。

### 顺手改的一处规则

旧 prompt 写"画面里有五个人，就只写一次 person"，但实测模型会给 3 个不同位置的 person——那其实是**更好的行为**（每个编号对一个人）。已改为："同一样东西重复要合并，但人是例外，三个能分开站的人就标三个。"

### 已知行为（不是 bug，但会让人困惑）

`boxesForScene()` 的档位映射是：

```js
objects / sentence → kind "n"
actions            → kind "v"
adjectives         → kind "a"
```

所以**"动作"档只放 v，"形容"档只放 a**。当一张图没有任何动作（书桌、静物、空房间），点"动作"会看到 0 条，代码自动跳回"东西"档并提示"这一档在这张图里没找到能标的"（`setScene` 第 2610 行、`cloudRecognize` 第 3009 行两处兜底）。

这是有意设计（别让人对着空画布），但如果觉得"点动作跳回东西"突兀，可以改成"留在动作档，显示一句：这张图里没有人在做事"。

### 手机上怎么用

1. 手机 Safari 打开 `https://guohuizeng.github.io/lens-lexicon/`
2. 底部「设置」→「模型服务」选 **硅基流动 · 网页直连** → 粘贴自己的 key →「保存」→「测一下」
3. 返回，点「相册 / 拍照」上传照片
4. 分享菜单 →「添加到主屏幕」，之后像 App 一样打开

key 只存在手机浏览器本地 `localStorage['lens-lexicon.api.v1']`，不上传、不进仓库。已核验 `git log --all -S"pk-uqpy..."` 无命中。

---

*历史主体生成时间：2026-12-16 ｜ 历史主体最后更新：2026-12-17 晚 ｜ 维护者：曾国辉。当前接手摘要见第十七节。*

---

## 十七、当前接手摘要（2026-12-19，以本节为准）

### A. 产品目标

Lens Lexicon 是一个给英语学习者使用的手机优先工具。用户拍下身边的真实场景，工具识别照片中可以学习的东西，直接在照片上放编号，再给出英文、中文、音标、词性、英英释义和例句。用户先看图自己想英文，再输入答案核对，逐步练习名词、动作、形容和完整句子。

核心目标是帮助用户形成 think in English 的习惯：把现实画面直接连接到英文词，而不是先背一张脱离场景的单词表。

### B. 当前架构

- 前端是 `index.html` 单文件，内含 HTML、CSS、JavaScript；没有框架、没有构建步骤。
- GitHub Pages 线上地址：`https://guohuizeng.github.io/lens-lexicon/`。
- 手机端默认使用浏览器直连视觉模型：硅基流动 `Qwen/Qwen3-VL-8B-Instruct`，或阿里百炼 `qwen3-vl-plus`。用户在设置中填写自己的 key，key 只存在本机 `localStorage`，不上传到项目服务器。
- `proxy` 选项保留给本地开发：双击 `启动.bat`，由 `server.py` 转发到智谱。智谱不支持浏览器跨域直连，因此线上不能直接用智谱 key。
- `sw.js` 为同源资源做离线缓存。每次修改 `index.html`，必须递增 `sw.js` 顶部的 `VERSION`，否则手机可能继续使用旧页面。
- 词典优先走浏览器直连的 `dictionaryapi.dev`，本地代理模式可使用 `server.py` 的 `/api/dict` 和 `/api/dict-batch`。

### C. 当前未提交工作区

执行 `git status --short` 时应预期看到：

```text
 M index.html
 M sw.js
?? _probe/
?? docs/手机答题卡.png
```

`_probe/` 是历史测试截图、请求和响应样本；`docs/手机答题卡.png` 是用户资料。它们不是垃圾文件，除非用户明确要求，否则保留。

当前 `index.html` / `sw.js` 的未提交改动包含：

- 首次空状态增加“本机先试 / 云端扩展”说明；
- 云端请求接入 `AbortController`，识别浮层可以取消，重试等待也会被取消；
- 云端识别浮层按“识别物体 / 补充细节 / 整理结果”显示阶段；
- 手机答题卡增加拖动提示、档位任务提示和更大的“看答案”触控热区；
- 答题卡会根据当前目标框在照片中的上下位置自动避让，同时保留手动拖动；
- 手机长按编号或标签可以记录“不会这个词 / 词认错了 / 框指歪了”；
- Service Worker 已从 `v9` 升为 `v10`。

这批改动已经通过 JavaScript 语法检查和 390×844 headless 空状态截图检查，但还没有在真实 iPhone Safari 上验证。识别质量本身在本轮没有重新解决；用户在 2026-12-19 明确要求先停止继续开发，转交项目说明。

### D. 识别链路，按代码顺序

1. `handleSource()` 读取照片，创建取消控制器，进入云端或本机模式。
2. 云端模式调用 `cloudRecognize()`。
3. `cloudNameAll()` 并发调用两个视觉 prompt：`PROMPT_NOUN` 负责场景句 + 名词，`PROMPT_VERB_ADJ` 负责动作 + 形容。
4. 模型返回后由 `parseSceneResp()` / `parseCloudJSON()` / `normalizeItems()` 解析。
5. `buildCloudBoxes()` 把模型结果统一成 `box` 数据结构；坐标最终为 0–100 百分比。
6. 名词不足 10 个时，最多补两轮名词请求；这一步是当前误报的重要来源之一，因为“至少 6 个、宁多勿少”的补词 prompt 会逼模型继续凑细节。
7. `mergeDupes()` 合并同义词、同词重复和高度重叠框。
8. 如果浏览器里已经加载 DETR，本机结果通过 `snapToLocal()` 只校准名词框位置，不负责决定云端词名。
9. `auditVerbsAdj()` 检查动作和形容框是否能落到名词对象上；对不上时设置 `drop`。
10. `boxesForScene()` 按四档筛选；`applyCloud()` 建词条、画布和词条列表。
11. `refineBoxesAsync()` 在结果上屏后再发一次只问坐标的请求，尝试收紧名词框；它只接受面积不超过原框 1.8 倍、面积不少于 15、中心位移不超过 32 的结果。

本链路的关键事实：当前系统对“识别词是什么”和“框在哪里”主要信任同一个视觉大模型；本机 DETR 只在匹配到相同词时校准位置。因此如果模型把托盘认成盘子，或把不存在的人认出来，前端很难完全纠正。

### E. 当前最主要的问题

用户最新反馈是“识别太垃圾、太鸡肋、错误太多”。这条反馈应被视为当前最高优先级。

已知原因和证据：

- 当前模型的框坐标仍然不稳定，尤其是物体上下叠放或相互遮挡时；二次框复核只能缓解，不能根治。
- 名词 prompt 和补词逻辑仍有“宁多勿少 / 10–12 个 / 不足 10 个继续补”的倾向，会把背景和不重要的细节也加入学习目标。
- `light`、`ceiling`、`window`、`counter` 这类词在某些照片中可能是真实可见物体，但用户未必想把它们当作主要学习对象；后续应该区分“核心对象”和“背景对象”，而不是单纯追求数量。
- 当前默认名词结果不是固定的；同一张图重复识别可能得到不同数量和不同命名。
- 当前 `词认错了` / `框指歪了` 反馈只保存在本地错题和报告列表，没有真正回流到模型或同图重识别策略。
- 用户明确拒绝通过箭头、引线、双色编号、方位词、参照虚线框或手动拖框解决定位问题。改进必须优先在识别、筛选、裁切、重试或交互聚焦层解决。

### F. 建议下一个 AI 先做什么

不要马上大改 UI，也不要只继续堆 prompt。建议按下面顺序做一轮可验证的识别实验：

1. 使用 `_probe/user-0.jpg`、`_probe/user-1.jpg`、`_probe/desk.jpg` 和项目里的 `预览-小吃摊.jpg` 作为固定测试集。
2. 保存每张图的原始模型 JSON、解析后的 `allBoxes`、最终 `state.boxes` 和用户认为错误的项目，形成前后对比，而不是凭感觉看一张截图。
3. 先把目标从“识别 10–20 个”改成“优先 5–8 个最确定、边界清楚、适合学习的核心对象”；“发现更多”应由用户主动点击，而不是默认补两轮凑数。
4. 对每个对象增加置信/证据判据：没有清晰可见主体、框过大、框与多个对象重叠、模型只给出背景词时，宁可丢弃并提示“这处不确定”，不要直接上屏。
5. 重新评估 `refineBoxesAsync()`：框复核结果应能拒绝明显扩大、跨越相邻物体或中心漂移的框；必要时改为逐对象裁切询问，但先测请求时间和成本。
6. 把“用户反馈后重新识别这个对象”做成真实操作：同一张图中只重查当前目标，保留原词供对照，不能把错误词静默当成正确答案。
7. 只有识别质量有固定样例证据后，再继续调整手机 UI。UI 的优先级是让用户看懂“这是模型不确定”，而不是用更多标注掩盖错误。

### G. 不要重复的方向

- 不要用 DETR 降阈值来追求更多结果：历史实测只会产生更多垃圾框。
- 不要再次做 2×2 分块、浏览器内 OWL-ViT、CLIP zero-shot、torch / ultralytics / onnxruntime 重依赖，项目已经验证过收益不值得。
- 不要用纯编辑距离把用户输入硬纠正成答案；`table` 被误判成 `ladle` 的历史已经证明这会伤害学习。
- 不要把“更大的模型一定更好”当假设。对同一张书桌图，`Qwen3-VL-32B-Instruct` 约 87.8 秒并输出 60+ 个跑飞词，`Qwen3-VL-8B-Instruct` 约 7.2 秒且更遵守 10 条限制；当前默认 8B 是基于实测，不是凭参数量选择。
- 不要把方位/颜色/引线重新加回画面。
- 不要把动作档的“没有人”照片硬凑成静态物体动作；无人图可以是 0 条。

### H. 接手前快速核对命令

```powershell
Set-Location 'D:\豆包做的拍照识别单词\lens-lexicon'
git status --short
git log -8 --oneline
node -e "const fs=require('fs');const s=fs.readFileSync('index.html','utf8');const a=s.split('<script>').slice(1).map(x=>x.split('</script>')[0]);for(const x of a)new Function(x);console.log('scripts ok',a.length)"
python D:\Codex2\tools\page_check.py .\index.html --window-size 390x844 --max-text 300
node D:\Codex2\.codex\skills\impeccable\scripts\detect.mjs --json index.html
```

识别实验要在用户提供的 API key 环境下进行；不要读取、打印、提交或上传 `key.txt`。完成任何 `index.html` 修改后，把 `sw.js` 的 `VERSION` 加一，并且自己截图检查桌面和手机布局。
