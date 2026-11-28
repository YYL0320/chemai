# STRUCTURE.md — 项目结构与依据

本文件记录目录骨架**为什么这样分**。每个关键目录都标注了设计文档出处，凡无出处的一律不建。

现状说明：`backend/` `frontend/` `desktop/` 只有目录与 `.gitkeep`，**尚无任何可运行代码**。本文件描述的是"按设计规格应当长成的形状"。

---

## 一、完整目录树

```
chemai/
├── agent.md                    AI 协作契约（R1–R25 硬性规则）
├── context.md                  领域术语表（9 类，带出处）
├── STRUCTURE.md                本文件
├── README.md                   项目简介（待补）
├── .gitignore                  运行时产物 / 依赖 / 密钥
│
├── desigh/                     设计文档（42 篇，只读）
│   ├── 4.产品设计/             19–41 号：产品设计规格
│   └── bussiness/              商业分析
├── roughdraft/                 分析草稿：02-SWOT / 06-用户画像 / 07-价值主张
├── openspec/                   规格驱动开发（changes / specs / config.yaml）
│
├── backend/                    Python 3.11 + FastAPI
│   ├── app/
│   │   ├── main.py             应用入口（待建）
│   │   ├── api/                路由层：11 组端点，与 34 号 §二 一一对应
│   │   ├── services/           业务层，9 个域
│   │   │   ├── ocr/            OCR 三引擎与降级链（23、37）
│   │   │   ├── grading/        LLM 批改、答案来源选择（23）
│   │   │   ├── question/       AI 出题、变体、RAG、两层检索（24）
│   │   │   ├── audit/          四维安全审核（25）
│   │   │   ├── diagnosis/      三维障碍诊断、聚合、教师覆盖（26）
│   │   │   ├── adaptive/       ZPD 自适应练习（27）
│   │   │   ├── review/         艾宾浩斯间隔复习（28）
│   │   │   ├── analytics/      学情分析与预警（30）
│   │   │   └── report/         周报 / 家长报告（30、32）
│   │   ├── agent/              Agent 系统（29）
│   │   │   ├── v2/             单 Agent ReAct（主版本）
│   │   │   ├── v1/             Coordinator+Router，回退用
│   │   │   ├── tools/          42 个领域工具，按 9 领域分文件
│   │   │   ├── personas/       4 个 Persona YAML
│   │   │   ├── sse/            事件适配器 + 文本去重
│   │   │   └── providers/      模型工厂 + 三级回退
│   │   ├── models/             SQLAlchemy 2.0：24 实体 / 26 表（33）
│   │   ├── schemas/            Pydantic 请求响应（34）
│   │   ├── core/               配置 / 安全 / 错误族 / 审计日志
│   │   └── mcp/                MCP 工具服务器，16 工具（29 §十二）
│   ├── chem_skills/            10 个化学技能 + 共享模板（29 §20）
│   │   ├── chemistry_exam/     engine/ + prompts/
│   │   ├── chemistry_diagnosis/
│   │   ├── chemistry_equilibrium/
│   │   ├── chemistry_ionic/
│   │   ├── chemistry_redox/
│   │   ├── chemistry_stoichiometry/
│   │   ├── chemistry_improvement/
│   │   ├── chemistry_memory/
│   │   ├── chemistry_notification/
│   │   ├── chemistry_parser/   化学式解析与 LaTeX 标准化
│   │   └── _templates/
│   ├── alembic/versions/       迁移脚本
│   ├── tests/
│   │   ├── unit/               L0 工具正确性 + L1 行为轨迹
│   │   ├── integration/        跨服务链路
│   │   ├── golden/             L5 回归快照
│   │   └── evals/              L2 判官 / L3 对抗 / L6 端到端
│   └── requirements.txt
│
├── frontend/
│   ├── teacher/                教师端 SPA（React 19 + Vite 8 + antd 6）
│   │   └── src/
│   │       ├── pages/          6 页：主面板/登录/OCR批改/考试工作台/学情/学生管理/障碍诊断
│   │       ├── components/
│   │       │   ├── agent/      对话引擎、渲染器、审批卡片
│   │       │   ├── exam-workbench/  四 Tab
│   │       │   ├── diagnosis/  障碍图表、学生分组
│   │       │   ├── charts/     ECharts 封装
│   │       │   └── layout/     侧边栏、上下文栏
│   │       ├── api/            HTTP + SSE 客户端
│   │       ├── hooks/
│   │       ├── stores/         对话、上下文、桥接存储
│   │       └── styles/         Academic Catalyst 主题
│   ├── student/                移动优先静态页：pages/ assets/ js/（6 页）
│   └── parent/                 移动优先静态页：pages/ assets/ js/（2 页 3 Tab）
│
├── desktop/                    pywebview 三入口 + PyInstaller（36）
├── data/                       运行时产物，整体 gitignore
│   ├── chemai.db               主库
│   ├── agent_checkpoints.db    对话检查点
│   ├── agent_memory.db         长期记忆
│   ├── chroma/                 向量索引
│   ├── audit/                  审计 JSONL
│   ├── uploads/                答题卡原图与批改图
│   └── historical_exams/       历年真题 JSON（RAG 底座）
│
├── scripts/                    初始化 / 建索引 / 导出
└── .github/workflows/          CI：快跑层必绿 + Docker 构建
```

---

## 二、关键目录的依据

| 目录 | 为什么这样分 | 出处 |
|------|-------------|------|
| `app/api/` 11 组 | 34 号端点矩阵本身就是 11 组：认证、组织、OCR、考试批改、题目题库、诊断学习、报告面板、家长通知、预警日志、AI Agent、集成 MCP | 34 §二 |
| `app/services/` 9 域 | 对应 23–28（6 个业务系统）+ 30（学情）+ 32（家长报告）+ 25（审核）。一个域一个包，避免按技术分层导致业务割裂 | 19 §一 设计矩阵 |
| `app/agent/v1` 与 `v2` 并存 | v1 多智能体保留为回退，通过 `version` 参数切换，两版共享 GuardState / checkpointer / TOOL_META | 29 §2.3 |
| `agent/tools/` 按 9 领域分文件 | 42 个工具的组织方式：出题题库(9)、诊断教学(10)、辅导(6)、实验配平(2)、OCR考试(4)、记忆(2)、文档解析(2)、开发文件(6)、规划(1) | 29 §三 |
| `agent/personas/` 用 YAML | Persona 由 YAML 定义，含 `system_prompt` / `available_skills` / `data_access` | 29 §4.1 |
| `chem_skills/` 10+1 | 文档直接给出了 10 个技能子目录名与 `_templates`；每个统一含 `engine/`、`prompts/`、`requirements.txt` | 29 §20.1、§20.2 |
| `tests/` 四层 | unit→L0/L1、integration→跨服务、golden→L5、evals→L2/L3/L6，对应七层评测与快慢双轨 | 31 §二 |
| `frontend/teacher` 用构建 | 教师端是组件化 SPA：SSE 流式渲染、多 Tab 工作台、图表，交互复杂度需要框架 | 37 §4.1 |
| `frontend/student` 与 `frontend/parent` 不用构建 | 移动优先轻量页，不引入框架构建步骤，直接静态文件服务 | 37 §4.1、20 §3.1 |
| `data/` 三库分离 | 主库、Agent 检查点库、Agent 长期记忆库是三个独立文件 | 37 §5.1 |
| `data/historical_exams/` | 历年真题以 JSON 文件形式作为 RAG 知识底座与知识图谱来源 | 24 §七、§十三 |
| `desktop/` 三入口 | 教师/学生/家长各一个 .exe，pywebview + 内嵌 Uvicorn + PyInstaller | 36、37 §4.1 |
| `openspec/` | 规格驱动开发：提案 → 实现 → 归档，决策留痕 | 37 §八 |

---

## 三、约定

**命名**：Python 包用 `snake_case`；前端组件目录用 `kebab-case`（`exam-workbench`），与 SSE `_component` 值保持一致——这样 `_component: "exam-workbench"` 能直接映射到目录，不需要维护映射表。

**分层方向**：`api → services → models/schemas`，`agent → services`。**不允许反向**：services 不得 import api，models 不得 import services。

**一能力一实现**：Agent 工具是 `chem_skills` 的薄封装，不是平行实现。`generate_questions` 工具的 RAG、审核、归一化逻辑在 `services/question` 与 `chem_skills/chemistry_exam` 里，工具层只做参数解析与结果包装。

**空目录用 `.gitkeep` 占位**：共 65 个，删除骨架时一并清理。

---

## 四、刻意没建的东西

| 没建 | 原因 |
|------|------|
| `docs/` | 与 `desigh/` 重复。设计文档已是唯一真相来源，再立一个目录会产生两份口径 |
| 页面级文件（`*.tsx` 等） | 页面的具体文件划分属于 38 号前端规格的实施细节，现在建会变成猜测 |
| `data/*.db` 实体文件 | 由 Alembic 迁移生成，不手工创建 |
| 独立的 `tests/e2e/` | 端到端在 `tests/evals` 的 L6 层，不另立目录 |
| 第二个 brain / 向量库实例 | 本项目用 ChromaDB（嵌入式），不需要外部服务 |

---

## 五、下一步（建议按此顺序）

1. **数据层先行**：以 33 号 24 实体建 SQLAlchemy 模型 → 首个 Alembic 迁移 → `pytest tests/unit` 验证建表
2. **契约先行**：按 34 号生成 Pydantic schemas 与 OpenAPI，前端据此并行开发
3. **一条竖切**：OCR 上传（23 号 UploadSession 状态机）跑通"上传 → 预览 → 批改 → 入库"，验证分层是否站得住
4. **再接 Agent**：工具注册表 + Persona + Guard 四层 + SSE，先接 3 个工具验证链路

每一步都建议先开一个 openspec change。
