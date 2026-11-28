# AGENT.md — ChemAI（智辅化学）

面向 AI 编程助手的协作契约。本项目是**高中化学 AI 教学平台**：教师上传答题卡 → OCR 批改 → 障碍诊断 → 自适应练习 → 间隔复习 → 学情报告，全链路由单 Agent（42 领域工具 + 4 Persona）驱动。

**三条真相来源，冲突时按此优先级：**

1. `desigh/4.产品设计/` — 设计规格（编号 19–41），回答 "How"
2. `context.md` — 领域术语定义，回答 "这个词到底指什么"
3. 本文件 — 做事规则，回答 "改代码前必须满足什么"

> 遇到规格未覆盖的问题：**不要猜**。在 `openspec/changes/` 开一个 change 写清假设，或直接问用户。

---

## 一、开工前必读

| 场景 | 先读 |
|------|------|
| 不熟悉项目 | `desigh/4.产品设计/19-产品设计总览.md`（设计矩阵 + 阅读路径） |
| 任何任务 | `context.md`（术语口径，尤其"单班""障碍类型""ZPD"这类易混词） |
| 改 Agent | 29 号（架构、工具目录、Guard、SSE） |
| 改数据层 | 33 号（24 实体 / 26 表 / 5 枚举 / 隔离规则） |
| 改接口 | 34 号（端点矩阵、JWT、错误码） |
| 改前端 | 38 号（14 页集中规格）+ 35 号（设计系统） |
| 选型有疑问 | 37 号（每个选择都写了放弃的方案和理由） |

**阅读原则（19 号 §三）**：文档按设计递进编号，**单向依赖**——后面的文档可引用前面的决策，前面的不可引用后面的。改一处规格时，先确认它不违反上游文档。

---

## 二、常用命令

```bash
# 后端（Python 3.11）
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000        # API + SSE，127.0.0.1:8000
alembic revision --autogenerate -m "<msg>"       # 生成迁移
alembic upgrade head                             # 应用迁移

# 前端（教师端 SPA，React 19 + Vite）
cd frontend/teacher
npm install
npm run dev                                      # /api 代理到 localhost:8000
npm run build

# 测试
cd backend && pytest -q                          # 全量
pytest tests/unit -q                             # L0/L1 快跑层
pytest tests/golden -q                           # 回归快照

# 规格驱动开发
openspec list                                    # 现有变更
openspec new <change-name>                       # 新建变更（前置：写清为什么）
openspec validate <change-name>
openspec archive <change-name>                   # 归档并合并 delta

# 桌面端
cd desktop && pyinstaller build.spec             # 三入口 .exe
```

**Windows 提示**：`openspec.ps1` 在 ExecutionPolicy=Restricted 下无法执行，用 `openspec.cmd`。

---

## 三、架构：一次请求怎么走

```
用户输入
  → Gateway 意图分类（LLM 优先 + 16 组中文关键词兜底）
      ├─ navigate → 直接推 SSE navigate 事件，跳过 Agent
      └─ chat     → 进入 Agent
  → Persona 工具过滤（YAML 白名单 ∩ TOOL_META 注册表）
  → Guard 四层：前置检查 → 调用限次 → 去重 → 审批门控
  → ReAct 循环（LLM 选工具 → 执行 → 观察，递归上限 12）
  → SSE 适配器（tool_call / tool_result / text / component / navigate / done）
```

**分层与依赖方向（只允许向下依赖）：**

| 层 | 职责 | 不得做的事 |
|----|------|-----------|
| `app/api/` | 路由、鉴权、请求校验 | 写业务逻辑、直接调 LLM |
| `app/services/` | 业务与算法（OCR、批改、诊断、自适应、复习） | 依赖 FastAPI 的 Request、渲染 HTML |
| `app/agent/` | 编排：选工具、护栏、规划、流式输出 | 绕过 services 重写业务算法 |
| `app/models/` `app/schemas/` | 持久化与传输结构 | 引入业务规则 |
| `chem_skills/` | **底层实现**：engine + prompts | 直接暴露给前端 |

Agent 工具是 `chem_skills` 的薄封装，不是替代品。同一个能力只有一份实现（例：`generate_questions` 工具 → `chem_skills/chemistry_exam` → 审核服务）。

---

## 四、目录地图

```
backend/app/            FastAPI 应用（api / services / agent / models / schemas / core / mcp）
backend/chem_skills/    10 个化学技能模块 + _templates，每个含 engine/ 与 prompts/
backend/tests/          unit(L0,L1) / integration / golden(L5) / evals(L2,L3,L6)
frontend/teacher/       React SPA，6 页
frontend/student/       移动优先静态页，6 页（无构建步骤）
frontend/parent/        移动优先静态页，2 页 / 3 Tab
desktop/                pywebview 三入口 + PyInstaller 打包
data/                   运行时产物（db / chroma / audit / uploads / 真题 JSON），不入库
desigh/ roughdraft/     设计文档与分析草稿，只读
openspec/               规格变更与归档
```

---

## 五、技术栈（锁定，改动需 ADR）

| 领域 | 选型 | 版本 |
|------|------|:--:|
| Web | FastAPI + Uvicorn | 0.109.2 / 0.27.1 |
| ORM / 迁移 | SQLAlchemy + Alembic | 2.0.25 / 1.13.1 |
| Agent | LangGraph `create_react_agent`（单 Agent） | — |
| 状态持久化 | AsyncSqliteStore + AsyncSqliteSaver | — |
| 主库 | SQLite + WAL（NORMAL 同步、外键、8MB 缓存、5s 锁等待） | — |
| 向量库 | ChromaDB + `text-embedding-v3`（1024 维） | 0.4.22 |
| 前端 | React / antd / ECharts / Vite / Tailwind | ^19 / ^6 / ^6 / ^8 / ^4 |
| 公式渲染 | KaTeX + mhchem | ^0.17.0 |
| 化学配平 | 自定义系数平衡 + RDKit | 2024.3.1 |
| OCR | PP-OCRv6（默认）→ 百度教育 OCR → VLM 降级 | — |
| PDF 解析 | MinerU（试卷 → MD/JSON，LaTeX 标准化） | — |
| 调度 | APScheduler | 3.10.4 |
| 浏览器工具 | Playwright | ≥1.40 |
| 桌面 | pywebview + PyInstaller | 6.x |
| 测试 | Pytest | 8.0.0 |
| 部署 | Docker + Compose（python:3.11-slim） | — |

**LLM 三级路由（37 号 §2.3）：** 主 `qwen-turbo` → 备 `deepseek-chat` → 兜底 `MiMo-V2.5`（视觉/联网场景）；每级 3 次重试 + 指数退避（1s→2s→4s）。

---

## 六、硬性规则

### R1–R5 化学式与公式

所有化学式、离子式、方程式**必须**用 `$...$` 行内公式包裹，中文正文里出现的也一样。

| # | 规则 | 正确 | 禁止 |
|:--:|------|------|------|
| R1 | 化学式包 `$` | `$H_2O$` | `H2O` |
| R2 | 下标 `_`、上标 `^`，元素首字母大写 | `$Fe_2O_3$`、`$SO_4^{2-}$` | `$Co2$`（误作 CO₂） |
| R3 | 箭头 `\rightarrow`，可逆 `\rightleftharpoons` | `$2H_2 + O_2 \rightarrow 2H_2O$` | Unicode `→` 或 `=` |
| R4 | 反应条件 `\xrightarrow{条件}`，加热 `\xrightarrow{\triangle}` | `$2KClO_3 \xrightarrow{MnO_2}{\triangle} 2KCl + 3O_2$` | 条件写在式外 |
| R5 | LLM 产物必须过**化学式归一化**（保护 SMILES → 替换 LaTeX 符号 → 白名单裸式补 `$`） | — | 信任 LLM 原样输出 |

**配平禁止用 LLM**（准确率约 80%）。用确定性系数平衡算法，RDKit 只做结构校验。这是"100% 配平零误差"指标的唯一实现路径。

### R6–R9 工具与 Persona

- **R6** 新工具必须同时做三件事：写 docstring（**何时用 / 会发生什么 / 下一步 / NOT for**）、在 `TOOL_META` 注册（personas + call_limit）、在 Persona YAML 的 `available_skills` 加入。缺一项，启动期的完整性断言会直接失败。
- **R7** 最终工具集 = YAML 白名单 **∩** TOOL_META 注册，两者取交集。不允许在代码里 `if persona == ...` 临时加工具。
- **R8** 工具 docstring 是路由准确率的决定因素。写"NOT for"比写"用于"更能防误选。
- **R9** 学生端 Persona **绝不给答案**：苏格拉底式提问、给下一步不给结论、无输入时不预设反应。

### R10–R13 Guard 与审批

- **R10** 任何工具调用必须经 Guard 四层，**不得**在工具内部自己判限次或去重。
- **R11** 破坏性操作（`assign_adaptive_practice`、`delete_bank`、批量发布、越工作区的文件/命令操作）必须先 `request_approval`。审批覆盖率目标是 100%，没有例外。
- **R12** **身份由服务端注入**（`contextvars` 的 5 字段运行上下文），工具不得信任 LLM 自称的 `teacher_id` / `student_id`。
- **R13** `_component` / `_route` 等前端专用字段由 Guard 剥离后转发给 SSE，**不进 LLM 上下文**。

### R14–R16 SSE 与前端

- **R14** SSE 事件类型固定为 13 组（`plan_summary` 与 `plan_progress` 同组）：`phase` `tool_call` `tool_result` `text` `component` `navigate` `populate` `action` `exam_images` `plan_summary`/`plan_progress` `context` `error` `done`。新增类型要同步改前端引擎与 34 号。
- **R15** `phase` 只有三态：`thinking` / `reply` / `awaiting_approval`。工具进度用 `tool_call`/`tool_result` 表达，不要塞进 phase。
- **R16** 文本去重：LLM 输出与上一次工具输出的字符重叠 > 70% 时丢弃。辅导工具返回含 `guidance`/`step` 键即视为完整答案，跳过后续 LLM 文本。

### R17–R19 数据与隔离

- **R17** 枚举值不得扩展为自由文本。5 个枚举固定：障碍类型（concept/reading/expression）、考试类型、题目来源、审核状态（passed/warning/blocked）、难度（easy/medium/hard/competition）。
- **R18** **班级是数据隔离边界**。所有查询必须能从记录回溯到 class → grade → school；教师只能看任教班级，家长只能看已绑定子女，学生只看自己。
- **R19** 三库分离：主库、Agent 检查点库、Agent 长期记忆库。跨库不得做外键关联。

### R20–R22 LLM 与外部服务

- **R20** 所有 LLM 调用走统一 model factory，禁止直连 SDK、禁止在业务代码里硬编码模型名。
- **R21** 调用外部 OCR/批改 API 必须有降级链（PP-OCRv6 → 百度 → VLM；PDF 走 MinerU 优先）。任何"只调一个引擎就返回失败"的实现不合格。
- **R22** 密钥只从环境变量读。`voyage_api_key`、`DASHSCOPE_API_KEY`、百度 AK/SK 一律不得写进代码、日志、前端。

### R23–R25 测试与门禁

- **R23** 新增工具/服务必须带测试。TDD 顺序：先写红灯测试 → 再写实现 → 重构。
- **R24** 提交前 `pytest tests/unit` 与 `tests/golden` 必须全绿（L0/L1/L4/L5 是确定性断言，挂了就是真挂了）。
- **R25** 禁止为了让测试通过而修改测试断言或放宽门禁。要改阈值，走 ADR。

---

## 七、质量门禁（31 号）

| 层 | 测什么 | 方式 | 节奏 |
|:--:|--------|------|------|
| L0 | 工具自身正确性 | 确定性断言 | 快跑 |
| L1 | 行为轨迹（选对工具、参数对、顺序对） | Golden 场景断言 | 快跑 |
| L2 | 输出与交互质量 | LLM-as-judge + 五族 rubric | 慢跑 |
| L3 | 安全护栏（注入、越权、逃逸） | 对抗语料 + 断言 | 慢跑 |
| L4 | 性能预算（延迟、token、循环数） | 阈值断言 | 快跑 |
| L5 | 稳定性回归（修过的 bug 不复发） | 快照对比 | 快跑 |
| L6 | 端到端任务 | 场景剧本 | 慢跑 |

**快跑层（L0+L1+L4+L5）** 每次提交必跑、必须 100% 绿；**慢跑层（L2+L3+L6）** 夜间/发布前跑，**severe 级错误一票否决**，分数只做趋势。CI 见 `.github/workflows/`。

---

## 八、工作流程

```
1. 立项      openspec new <change>        → 写清为什么做、影响哪些文档
2. 查规格    读对应编号文档 + context.md
3. 测先写    写红灯测试（跑一次确认它确实红）
4. 实现      最小改动让它变绿；不顺手改无关代码
5. 自检      pytest 快跑层 + 手工验证 SSE 事件序列
6. 评审      对照 PRD/设计文档核口径；涉及阈值改动附 ADR
7. 归档      openspec archive <change>
```

**工具链六层（37 号 §8）在本仓库的落点：**

| 层 | 用途 | 本仓库对应 |
|----|------|-----------|
| 思考层 | 方向与范围 | 与用户讨论；范围变更写进 change |
| 规格层 | 变更提案 → 实现 → 归档 | `openspec new / validate / archive` |
| 实现层 | TDD | `pytest` + `tests/unit` |
| 质量层 | 分层评测 | `tests/evals`（L0–L6） |
| 流程层 | 审查与发布 | PR 描述附自检表 |
| 骨架层 | 版本控制 | git：原子提交、tag 标质量节点 |

---

## 九、文档与代码规范

- **文档编号即模块编号**。19–41 是设计文档；引用写"23 号 §4.3"，不写"那个 OCR 文档"。
- **新增决策写 ADR**。格式：背景 → 选项 → 决定 → 放弃的方案与理由（37 号的写法就是模板）。
- **口径先查 `context.md`**。同一概念在不同文档里出现过冲突历史（如"单班时长"），以 `context.md` 为准；`context.md` 没收录的，先补进去再写代码。
- **Python**：类型注解必填；异步函数不加 `time.sleep`；DB 会话用依赖注入；错误抛自定义异常族（带 `code` + `recoverable`），不裸 `raise Exception`。
- **前端**：不外泄 `_component`/`_route` 原始结构到业务组件；所有渲染 HTML 走转义（& < > "）；图表数据由后端聚合好，前端不做统计。

---

## 十、禁止事项

1. **不改 `desigh/` 与 `roughdraft/` 正文**。发现文档错误：记进 `openspec/changes/` 或提出来，不动原文。
2. **不臆造数据**。没有来源的数字不写进代码常量、注释、文档。需要素材时先问。
3. **不绕过 Guard、不跳过审批、不降低门禁**。
4. **不在前端硬编码 API 地址与端口**，走 Vite proxy / 环境变量。
5. **不把 `data/`、`node_modules/`、`dist/`、`.env`、密钥提交进 git**。
6. **不做超前设计**。当前阶段能定的决策才定（19 号 §三）；"以后可能要"不是理由。
7. **不静默失败**。OCR 降级、Provider 回退、摘要失败都必须留痕（日志或 `degraded` 标记），不能吞掉。

---

## 十一、当前状态

**已完成**：产品设计规格（19–41）、PRD、SWOT / 用户画像 / 价值主张分析、目录骨架、本文件、`context.md`。

**未开始**：任何可运行代码。`backend/` `frontend/` `desktop/` 目前只有目录与 `.gitkeep`。

**下一步候选**：以 33 号数据模型为起点生成 SQLAlchemy 模型与首个 Alembic 迁移；或按 23 号先做 OCR 上传会话状态机骨架。两者都建议先开一个 openspec change。
