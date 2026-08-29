# iris 功能描述 + 作为 ppt-studio 渲染能力的设计与实现

> **文档定位**：本文档双向服务——
> 1. 完整描述 `iris`（`/root/work/tools/iris`，Rust CLI + stdio MCP server，"给 AI 智能体当眼睛的相机"）作为**网页渲染能力**的功能；
> 2. 论证 `iris` 作为 ppt-studio（`/root/work/office/ppt-ecosystem/ppt-studio`）的**高保真 Web 渲染引擎**的互补关系，并给出已在 ppt-studio 中落地的具体实现与真实验证（设计与实现部分）。

> **一句话**：iris 是一个驱动**真实安装的 Chrome（经 CDP）**、为单个 URL/元素产出一张**可信截图**的确定性渲染器。它不是"另一个截图脚本"，而是把"截图正确性"（字体就绪、懒加载、动画安定、视网膜输出、可解机器 JSON）变成可编程保证的引擎——这正是 ppt-studio 的自绘可编辑渲染流所缺失的那块「真实 Web 视觉」。

---

## 第一部分 · iris 功能描述

### 1. 项目是什么

**iris**（crate `iris-screenshot`，二进制 `iris`，v0.4.1）是一个 **Rust CLI + stdio MCP server**，定位"a camera for coding agents"。同一条捕获引擎服务两种入口：

- `iris <url>` —— 命令行单 URL 捕获；
- `iris mcp` —— `capture` 工具，MCP（Model Context Protocol）走 stdio JSON-RPC。

它不以 headless 模拟渲染，而是**驱动一个真实安装的 Chrome**（通过 chromiumoxide / CDP），因此产出的像素与真实浏览器所见一致——这对依赖真渲染的可视化 QA 是决定性差异。

### 2. 三种捕获模式（`CaptureMode`）

| 模式 | 触发 | 产出 |
|---|---|---|
| **Viewport（默认）** | `iris <url>` | 当前视口截图 |
| **FullPage** | `--full` | 整页滚动高度截图 |
| **Element** | `--selector '#chart'` `--padding 12` | 首次匹配元素（CSS 选择器优先，文档序第一个）|

三种模式共享同一 `pipeline`；尺寸默认 `desktop`（1440×900 **@2x**），可 `--size iphone`(390×844@3x)/`ipad`(1024×1366@2x)/`WxH`，`--scale` 覆盖 DPR。

### 3. 智能等待管线（决定"截图正确性"的关键）

iris 的内核不是"打开就啪"，而是**确定性等到页面安定**再拍，注入 JS（`SETTLE_JS`/`SCROLL_JS`）完成：

- **字体就绪**：等自定义字体加载；
- **懒加载图片**：逐个等待，每个至多 3s；
- **动画安定**：等动画结束，带 3s 上限，跳过无限循环动画（不卡死）；
- **IntersectionObserver 触发的懒加载**：full-page / element 模式下主动滚动触发懒加载块；
- `--wait-for <selector>`：额外等某个选择器出现（带预算式降级错误）。

### 4. 视网膜输出与全页降级

- `@2x`（retina）默认，`Shot.scale` 记录**实际生效**的 DPR；
- **全页**当 `doc_height × scale ≤ 16_000` 时 `@2x`，否则自动降级 `@1x`（16k 像素上限）；
- 输出 `--out` 扩展名定格式（`png/jpg/jpeg/webp`，扩展优先于 `--format`）。

### 5. 并发与容错

- 单个 Chrome 进程 + `buffer_unordered(jobs)`（默认 `min(4, urls)`）；
- 某 URL 失败只打 `✗`，**绝不让整个批次死亡**；任一失败则退出码 1；
- MCP 侧共享一个 `Arc<Session>`，`Semaphore(4)` 限流。

### 6. 机器可读输出

`--json` 把一次捕获的报告写到 **stdout**（单 URL 一个 JSON 对象）：`status/url/output/mode/css_width/css_height/scale/format/bytes`。这使 iris 的输出**可被程序信任/消费**，而非只能人眼看图。

### 7. 核心价值总结

| 属性 | iris 保证 |
|---|---|
| **真实渲染** | 真实 Chrome/CDP，非 headless 模拟 |
| **等待正确性** | 字体/图片/动画/懒加载确定安定后才拍 |
| **视网膜保真** | @2x/@3x，全页高度智能降级 |
| **机器契约** | stdout JSON，`Shot.scale` 是 DPR 的唯一权威记录 |
| **并发容错** | 单进程并发，单 URL 失败隔离 |

---

## 第二部分 · 与 ppt-studio 的互补设计与实现

### 8. 互补定位（不是竞争）

| 维度 | iris（渲染侧） | ppt-studio（生成/校验侧） |
|---|---|---|
| 本质 | Rust，真实 Chrome，确定性截图 | Python MCP，PPT 全覆盖工具层 |
| 输入 | URL / HTML / 元素 | spec.json / 模板 / 技能 |
| 输出 | 像素 PNG/JPEG/WebP + JSON report | 可编辑 OOXML / spec / 门控报告 |
| 验证 | 无业务断言（它负责"拍得对"） | 确定性断言（它负责"判得对"） |

互补关系：ppt-studio 一直**没有真正的浏览器渲染**——`mcp_mapping.py` 的 `html_screenshot` 只是 advisory 元数据（`EMBED = {mode, engine}` 描述性字段），唯一真实 headless-Chrome 路径是 vendored `third_party/html-ppt/scripts/render.sh`（脆弱的 Chrome CLI `--screenshot`，且在 Python 生成路径之外）。**iris 正是这个"声明了但没实现"的 Web 幻视空穴的补齐。**

### 9. 硬契约约束（先讲不能做什么）

ppt-studio 有一条铁律：**"0 原生光栅图片，仅可编辑原生形状"**（final deck 里不允许 `<p:pic>` 位图）。因此：

- ❌ **禁止**把 iris 的 PNG 直接作为 `<p:pic>` 塞进 slide；
- ✅ iris 输出必须喂给**已存在的、与格式无关的消费方**：
  - `image_decompose.decompose(png_path)` → CAP-CG-012 可编辑 deck（像素着色块 + OCR 文本 → 原生 `shapes[]`/`texts[]`）；
  - `render_geometry_gate` 的断言（真实 Chrome 几何 QA，替代或并行于 soffice+pdftoppm 的 ±px 噪声渲染）；
  - `visual_qa` 的 HTML 渲染预览。

### 10. 落地实现 A —— 新 MCP server `scripts/mcp_capture.py`

新增 `cyberppt_capture_page` 工具（能力 `CAP-VC-001`，schema `cyberppt.capture.v1`），**外壳到 iris**：

```python
cmd = [iris, url, "--out", output]
# 可选转发：--chrome / --selector[+--padding] / --full / --size / --scale
#            / --dark / --wait-for / --wait / --timeout(秒) / --json
```

关键设计（逐条对照 iris 真实 CLI，修正过虚构理解）：

- `IRIS_BIN` env 优先级高于 PATH（并行于 `GATE_RENDER_PYTHON`/`IMAGE_DECOMPOSE_PYTHON` 约定）；
- `IRIS_CHROME` env 默认指向的 Chrome 二进制或 wrapper，透传为 `--chrome`——**root 容器必须指向 `--no-sandbox` wrapper**（Chromium 拒绝 root 启动，iris 不暴露该 arg，故用 wrapper 注入）；
- `--timeout` 是**秒**（`Duration::from_secs`），同时复用为 subprocess 墙钟看门狗（同预算双闸）；
- `--json` 报告在 **stdout**（单 URL 一个 JSON 对象），从 stdout 取第一行解析，非 sidecar；
- 保留 `--selector`/`--padding`/`--full`/`--dark`/`--wait-for`/`--wait` 逐字透传，保证工具面与 CLI 特性一致（项目反模式：CLI 与 MCP 必须同步）。

**引擎缺失优雅降级**：缺少 iris 二进制 → `passed=false` + `needs_engine=true` + 安装提示（`scripts/AGENTS.md` 反模式 #3），绝不伪装成功。

### 11. 落地实现 B —— `render_geometry_gate.py` 新增 `renderer="iris"`

在既有 CAP-QG-017 门内做**渲染器抽象**，而非另起一个并行门（同一个门、同一个 SCHEMA、同一套断言函数，只换像素来源）：

```
run_gate(..., renderer="soffice"|"iris", chrome=...)
  └─ _render(slides, src, ...)          # 分发
       ├─ renderer=iris  → render_html(html_or_url)   # 真 Chrome
       └─ 默认 soffice   → render_pptx(pptx)          # 历史路径
```

`render_html` 在 13.333×7.5 in、`ppi` 的网格里渲染整 HTML/URL 为单张 PNG（`--size {round(13.333*ppi)}x{round(7.5*ppi)} --scale 1`），**与既断言函数所见像素几何逐像素对齐**。CLI 增 `--renderer`（`soffice`/`iris`）与 `--chrome` 参数。

**真实验证**（本机 root 容器，`IRIS_CHROME=/usr/local/bin/chrome-no-sandbox`）：
- `TestIrisRenderer.test_iris_renderer_measures_real_bars`：真 Chrome 渲染 3 根暗条 HTML → `extract_bar_extents` 实测宽度（A 384px→4in、B 171px→1.781in、C 299px→3.115in，误差 <0.05in）；
- `TestIrisRenderer.test_iris_renderer_full_gate_strict_passes`：完整门 `--strict` 0 失败。

> soffice 渲染有 ±a few px 噪声；iris/真 Chrome 像素精确——同一断言在 iris 下**更可信**。

### 12. 皇冠效果：网页现状 → 可编辑原生数据页

真实端到端（本机 Chrome 捕获 → 分解 → 原生形状）已验证：

```
iris 捕获干净网页 slide(PNG)
  → image_decompose.decompose()    # 色彩块(坐标+真实色值 #2563EB 等) + OCR 文本(含字体/字号)
  → ir_to_spec()
  → spec["slides"][0]: shapes[]  3 个原生 rect（零 <p:pic>）
                     + texts[]  4 个原生 textbox
```

满足"0 原生光栅图片"护城河：网页真实视觉 → 一键分解为**可编辑、可被风格门控/antislop 规则校验**的原生形状。

### 13. 测试覆盖与隔离

- `scripts/test_mcp_capture.py`（9 测试：8 过 + 1 环境门控 skip——dual-form CLI 需要 iris stub）：
  - happy-path（stub `iris` 记录 argv，断言全部 flag 与单位正确透传）、
  - 缺引擎降级、缺参校验、`--chrome` 透传、`IRIS_CHROME` env 默认；
- `scripts/test_render_geometry_gate.py` 增 `TestIrisRenderer`（2 个真引擎测试，缺 iris 时 skip）。
- **跨套件 env-bleed 防护**：mcp_capture 的引擎测试必须 `try/finally` save-restore 所有 `os.environ`（`IRIS_BIN`/`IRIS_CHROME`/`ARGV_LOG`），否则会破坏依赖 shell 导出 `IRIS_CHROME` 的 render_geometry_gate iris 测试。合并跑 18 个全过。

### 14. 注册与矩阵同步

- `scripts/extract_capability_status.py`：`mcp_capture` 加入 `SERVERS` 列表、`REAL_SERVERS` 字典（真外壳到 iris+Chrome）、`REAL_TOOLS` 块（`cyberppt_capture_page` = 真 Chrome 捕获）。
- 重跑生成 `docs/实现状态矩阵.md`：**14 servers / 151 工具**（原 13/149），`mcp_capture.py` 标 `✅REAL`。
- `CAP-VC-001` 因外部 `能力全集.md`（经 `CYBERPPT_ROOT` 解析，本 checkout 未设）缺失而列于表 C"越界工具"——这是**诚实行为**（该能力确实未在外部生态注册表登记），非 bug。

### 15. 部署约束（root 容器）

```bash
# 1) 装 Chrome + iris
# 2) 建 --no-sandbox wrapper（iris 不暴露该 arg，Chromium 拒绝 root 启动）
cat > /usr/local/bin/chrome-no-sandbox <<'EOF'
#!/bin/sh
exec /usr/bin/google-chrome "$@" --no-sandbox
EOF
chmod +x /usr/local/bin/chrome-no-sandbox
# 3) MCP 调用方导出：
export IRIS_BIN=/usr/local/bin/iris        # iris 二进制
export IRIS_CHROME=/usr/local/bin/chrome-no-sandbox  # Chrome wrapper
```

### 16. 后续演进（未做，明确列出不糊弄）

- **能力注册表**：把 `CAP-VC-001` 注册进生态根 `docs/能力全集.md`（需设 `CYBERPPT_ROOT`），从表 C"越界"变正式注册；
- **`mcp_orchestrate` 路由表**：把 `cyberppt_capture_page` 接进技能/引擎路由，使编排层可按意图调度捕获；
- **多页 HTML deck**：`render_html` 现支持单 HTML/URL → 单 PNG；`render_geometry_gate` 的 iris 路径对多 `<section>` deck 目前按单张处理，可扩展为 `--selector .slide:nth(N)` 逐页元素捕获；
- **html-ppt 上游**：可进一步以 iris 替换 vendored `third_party/html-ppt/scripts/render.sh` 的脆弱 Chrome CLI `--screenshot`，纳入 Python 生成路径。

---

## 结语

iris 的价值不在"截图这个动作"，而在它**保证截图正确**（真实 Chrome、安定等待、视网膜保真、机器可解 JSON）。把它装入 ppt-studio 后，ppt-studio 第一次拥有确定性、可被风格门控消费的**真实 Web 视觉输入**：网页现状 → 一键变成可编辑、可校验的原生数据页，同时几何 QA 从 soffice 的 ±px 噪声升级为逐像素可信。