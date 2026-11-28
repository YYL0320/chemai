# AGENT.md — ChemAI（智辅化学）

面向 AI 编程助手的协作契约。**高中化学 AI 教学平台**：教师上传答题卡 → OCR 批改 → 障碍诊断 → 自适应练习 → 间隔复习 → 学情报告，由单 Agent（42 工具 + 4 Persona）驱动。

**真相优先级**：`desigh/4.产品设计/`（规格，答 How）> `context.md`（术语，答"指什么"）> 本文件（规则，答"改代码前必须满足什么"）。规格未覆盖处**不要猜**——在 `openspec/changes/` 记下假设，或问用户。

## 一、开工前读什么

| 任务 | 先读 |
|---|---|
| 不熟悉项目 | 19 号（设计矩阵 + 阅读路径） |
| 任何任务 | `context.md`（"单班""障碍类型""ZPD"等易混词） |
| Agent | 29 号（架构 / 工具目录 / Guard / SSE） |
| 数据层 | 33 号（24 实体 / 26 表 / 5 枚举 / 隔离） |
| 接口 | 34 号（端点矩阵 / JWT / 错误码） |
| 前端 | 38 号（14 页）+ 35 号（设计系统） |
| 选型 | 37 号（含放弃方案与理由） |

文档按设计递进编号、**单向依赖**：后文可引前文，前文不可引后文（19 号 §三）。

## 二、常用命令

```bash
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000          # API + SSE
alembic revision --autogenerate -m "<msg>" && alembic upgrade head
cd ../frontend/teacher && npm install && npm run dev   # /api → :8000
pytest -q                                          # 全量；tests/unit 为快跑层
pytest tests/golden -q                             # 回归快照
openspec list | new <name> | validate | archive <name>
cd desktop && pyinstaller build.spec
```

Windows：`openspec.ps1` 在 ExecutionPolicy=Restricted 下不可执行，用 `openspec.cmd`。

## 三、一次请求怎么走

```
用户输入 → Gateway 意图分类（LLM 优先 + 16 组中文关键词兜底）
   ├ navigate → 直接推 SSE navigate，跳过 Agent
   └ chat → Persona 工具过滤（YAML 白名单 ∩ TOOL_META）
          → Guard 四层（前置检查 → 限次 → 去重 → 审批门控）
          → ReAct 循环（选工具 → 执行 → 观察，上限 12 轮）
          → SSE 适配器
```

**依赖只向下：**

| 层 | 职责 | 禁止 |
|---|---|---|
| `api/` | 路由、鉴权、校验 | 写业务、直调 LLM |
| `services/` | OCR、批改、诊断、自适应、复习 | 依赖 Request、渲染 HTML |
| `agent/` | 选工具、护栏、规划、流式 | 绕过 services 重写业务 |
| `models/` `schemas/` | 持久化与传输 | 引入业务规则 |
| `chem_skills/` | 底层实现（engine + prompts） | 直接暴露前端 |

工具是 `chem_skills` 的薄封装：一个能力只有一份实现（`generate_questions` → `chem_skills/chemistry_exam` → 审核服务）。

## 四、目录

完整目录树与逐条文档依据见 `STRUCTURE.md`。要点：`backend/app/`（api / services / agent / models / schemas / core / mcp）、`backend/chem_skills/`（10 技能 × engine+prompts）、`backend/tests/`（unit / integration / golden / evals）、`frontend/teacher`（React SPA 6 页）、`frontend/student|parent`（静态页，无构建）、`desktop/`、`data/`（运行时产物，不入库）、`desigh/ roughdraft/`（只读）。

## 五、技术栈（锁定，改动需 ADR）

FastAPI 0.109.2 + Uvicorn 0.27.1 · SQLAlchemy 2.0.25 + Alembic 1.13.1 · LangGraph `create_react_agent`（单 Agent）+ AsyncSqliteStore/Saver · SQLite + WAL（NORMAL 同步、外键、8MB 缓存、5s 锁等待）· ChromaDB 0.4.22 + `text-embedding-v3`（1024 维）· React 19 + antd 6 + ECharts 6 + Vite 8 + Tailwind 4 · KaTeX 0.17 + mhchem · 配平：自定义系数平衡 + RDKit 2024.3.1 · OCR：PP-OCRv6 → 百度教育 OCR → VLM · PDF：MinerU · APScheduler 3.10.4 · Playwright ≥1.40 · pywebview 6 + PyInstaller · Pytest 8.0 · Docker（python:3.11-slim）

**LLM 三级路由**：`qwen-turbo` → `deepseek-chat` → `MiMo-V2.5`（视觉/联网），每级 3 次重试 + 指数退避 1s→2s→4s（37 号 §2.3）。

## 六、硬性规则

**化学式 R1–R5**：一律 `$...$` 包裹，中文正文里的也一样。R1 化学式包 `$`（`$H_2O$`，禁裸 `H2O`）· R2 下标 `_` 上标 `^`、元素首字母大写（`$Fe_2O_3$`、`$SO_4^{2-}$`；写成 `$Co2$` 会被读成 CO₂）· R3 箭头 `\rightarrow`、可逆 `\rightleftharpoons`，禁 Unicode `→` 与 `=` · R4 条件 `\xrightarrow{条件}`、加热 `\xrightarrow{\triangle}`，条件不写在式外 · R5 LLM 产物必过归一化（护 SMILES → 换 LaTeX → 白名单裸式补 `$`）。**配平禁用 LLM**（准确率约 80%）：用确定性系数平衡，RDKit 只做结构校验——这是"100% 配平零误差"的唯一路径。

**工具与 Persona R6–R9**：R6 新工具三件事齐全——docstring（何时用 / 会发生什么 / 下一步 / NOT for）、`TOOL_META` 注册（personas + call_limit）、Persona YAML 的 `available_skills`；缺一项启动期断言直接失败 · R7 最终工具集 = YAML 白名单 ∩ TOOL_META，禁 `if persona == ...` 临时加 · R8 docstring 决定路由准确率，写 "NOT for" 比写"用于"更有效 · R9 学生端绝不给答案：苏格拉底式提问，给下一步不给结论，无输入不预设反应。

**Guard 与审批 R10–R13**：R10 工具调用必经四层 Guard，禁在工具内自判限次或去重 · R11 破坏性操作（`assign_adaptive_practice`、`delete_bank`、批量发布、越工作区的文件/命令）先 `request_approval`，覆盖率 100% 无例外 · R12 身份由服务端 `contextvars` 五字段注入，不信任 LLM 自称的 `teacher_id` / `student_id` · R13 `_component` / `_route` 由 Guard 剥离后再转发 SSE，不进 LLM 上下文。

**SSE R14–R16**：R14 固定 13 组事件——`phase` `tool_call` `tool_result` `text` `component` `navigate` `populate` `action` `exam_images` `plan_summary`/`plan_progress` `context` `error` `done`；新增要同步前端引擎与 34 号 · R15 `phase` 仅 `thinking` / `reply` / `awaiting_approval` 三态，工具进度走 `tool_call`/`tool_result` · R16 与上次工具输出字符重叠 >70% 的文本丢弃；工具返回含 `guidance` / `step` 即视为完整答案，跳过后续 LLM 文本。

**数据 R17–R19**：R17 枚举不得扩为自由文本——障碍类型（concept/reading/expression）、考试类型、题目来源、审核状态（passed/warning/blocked）、难度（easy/medium/hard/competition）· R18 班级是隔离边界，查询须能从记录回溯 class→grade→school；教师只看任教班级，家长只看绑定子女，学生只看自己 · R19 三库分离（主库 / 检查点库 / 长期记忆库），跨库不做外键。

**LLM 与外部服务 R20–R22**：R20 一律走 model factory，禁直连 SDK、禁硬编码模型名 · R21 外部 OCR/批改必有降级链（PP-OCRv6→百度→VLM；PDF 优先 MinerU），"只调一个引擎就返回失败"不合格 · R22 密钥只读环境变量，`DASHSCOPE_API_KEY`、百度 AK/SK 等不得进代码、日志、前端。

**测试 R23–R25**：R23 新工具与服务必带测试，TDD 顺序为红灯 → 实现 → 重构 · R24 提交前 `tests/unit` 与 `tests/golden` 全绿（L0/L1/L4/L5 是确定性断言，挂了就是真挂）· R25 禁止改断言或放宽门禁让测试通过，改阈值走 ADR。

## 七、质量门禁（31 号）

**快跑层**：L0 工具正确性、L1 行为轨迹（选对工具 / 参数 / 顺序）、L4 性能预算 —— 每次提交必跑、必须 100% 绿。
**慢跑层**：L2 输出质量（LLM-as-judge + 五族 rubric）、L3 安全护栏（注入 / 越权 / 逃逸）、L5 稳定性快照、L6 端到端剧本 —— 夜间或发布前跑，severe 一票否决，分数只看趋势。CI 见 `.github/workflows/`。

## 八、工作流程

`openspec new`（写清为什么做、影响哪些文档）→ 读对应编号文档 + `context.md` → 写红灯测试并确认它真红 → 最小改动转绿，不顺手改无关代码 → `pytest` 快跑层 + 手验 SSE 事件序列 → 对照设计核口径（改阈值附 ADR）→ `openspec archive`。

**工具链六层（37 号 §8）在本仓库的落点**：思考层 = 讨论 + change；规格层 = `openspec new/validate/archive`；实现层 = TDD + `pytest`；质量层 = `tests/evals`；流程层 = PR 附自检表；骨架层 = git 原子提交 + tag 标质量节点。

## 九、规范

- 文档编号即模块编号，引用写"23 号 §4.3"，不写"那份 OCR 文档"。
- 新决策写 ADR：背景 → 选项 → 决定 → 放弃的方案与理由（37 号即模板）。
- 口径先查 `context.md`（"单班时长"曾冲突过）；未收录的先补进去再写代码。
- Python：类型注解必填；异步函数里不用 `time.sleep`；DB 会话走依赖注入；抛自定义异常族（带 `code` + `recoverable`），不裸 `raise Exception`。
- 前端：`_component` / `_route` 不外泄到业务组件；渲染 HTML 全转义（& < > "）；图表数据后端聚合，前端不做统计。

## 十、禁止

1. 不改 `desigh/` 与 `roughdraft/` 正文；发现错误记进 change 或提出来，不动原文。
2. 不臆造数据；无来源的数字不进代码常量、注释、文档。
3. 不绕 Guard、不跳审批、不降门禁。
4. 前端不硬编码 API 地址与端口，走 Vite proxy / 环境变量。
5. 不提交 `data/`、`node_modules/`、`dist/`、`.env`、密钥。
6. 不做超前设计（19 号 §三）；"以后可能要"不是理由。
7. 不静默失败：OCR 降级、Provider 回退、摘要失败都要留痕（日志或 `degraded` 标记）。

## 十一、当前状态

**已完成**：设计规格 19–41、PRD、SWOT / 画像 / 价值主张、目录骨架、本文件、`context.md`。
**未开始**：任何可运行代码，`backend/` `frontend/` `desktop/` 只有 `.gitkeep`。
**下一步候选**：按 33 号生成 SQLAlchemy 模型与首个 Alembic 迁移；或按 23 号做 OCR 上传会话状态机。两者都先开 openspec change。
