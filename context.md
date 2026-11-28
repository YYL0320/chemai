# CONTEXT.md — ChemAI 领域术语表

本文件是**口径字典**。写代码、写文档、与 AI 协作时，同一个词只有一个意思。

- 每个术语给出中文名、英文名、定义、来源（`编号 §章节`，对应 `desigh/4.产品设计/`）
- 冲突时以本表为准；本表未收录的，先补进来再使用
- 标注「设计值」的是指标目标，不是现状

---

## 一、产品与角色

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 智辅化学 | ChemAI | 面向高中化学的 AI 教学平台。核心链路：OCR 批改 → 障碍诊断 → 自适应练习 → 间隔复习 → 学情报告 | 19 §一 |
| 教师端 | Teacher Client | 桌面优先的 SPA，6 个页面：Agent 主面板、考试工作台、班级学情、学生管理、障碍诊断、答题卡 OCR/批改（1 页 2 区） | 20 §二 |
| 学生端 | Student Client | 移动优先（430px 视口）静态页，6 页：AI 助教、练习、错题本、复习中心、个人报告与设置、登录 | 20 §二 |
| 家长端 | Parent Client | 移动优先静态页，2 页（登录、主面板 3 Tab），另含浮动 AI 助手 | 20 §二 |
| 教师子角色 | Teacher Sub-role | 系统管理员 / 教务管理员 / 学科组长 / 普通教师，四者菜单与数据范围不同 | 22、20 §四 |
| 六角色矩阵 | Six-role Matrix | 权限体系的六个主体：上述 4 个教师子角色 + 学生 + 家长 | 22 |
| 教师账号状态 | Account Status | 待审核 / 已通过 / 已拒绝。待审核的教师**不能登录**，控制点在账户而非密码 | 33 §2.2 |
| 角色人设 | Persona | Agent 的行为与工具边界配置（YAML）。四类：Teacher 教研助手、Student 化学助教（学生端）、Tutor 化学助教（通用，默认）、Parent 家长助手 | 29 §四 |

---

## 二、组织与身份（核心实体）

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 学校 | School | 顶层容器，存名称、地区、地址、电话、当前学期。多租户隔离的最外层 | 33 §2.1 |
| 年级 | Grade | 学校下的层级（高一/高二/高三），关联学年 | 33 §2.1 |
| 班级 | Class | **数据隔离的核心边界**。一条考试、一名学生都归属于班级，可向上回溯到年级与学校 | 33 §10 |
| 教师 | Teacher | 归属学校，含账号状态与子角色；与班级通过任课关系关联 | 33 §2.2 |
| 任课关系 | TeacherClassSubject | 教师 × 班级 × 学科的多对多关联表，标注是否班主任。教师可见范围由它决定 | 33 §2.2 |
| 学生 | Student | 核心实体。除归属外存三类数据：障碍画像、练习追踪（累计数、最近时间）、6 位家长绑定码 | 33 §2.3 |
| 家长 | Parent | 通过绑定码与子女关联，可绑定多个子女 | 33 §四 |
| 亲子绑定 | StudentParentBinding | 家长与学生的关联记录，含绑定状态与关系（父亲/母亲/其他监护人） | 33 §四 |
| 统一账户 | Account | 用户名全局唯一 + 加密密码 + 角色 + 角色 ID。登录时按角色决定进哪个端 | 33 §2.4 |
| 家长绑定码 | Binding Code | 学生记录上的 6 位码，家长在家长端输入后建立亲子关系 | 33 §2.3 |
| 通知记录 | ParentNotification | 推送给家长的消息：类型（学习报告/预警提醒/教师消息）、标题、正文、已读、发送时间 | 33 §四 |

---

## 三、教学与出题

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 出题工作台 | Exam Workbench | 教师端四 Tab 单页：出题工作台 / 题库管理 / 历史真题库 / 考试列表。可被 Agent 以 `exam-workbench` 内联拉起 | 24 §2.2 |
| AI 生成 | AI Generate | 出题模式一。按知识点 + 难度 + 题型 + 数量生成，可选"基于真题变体" | 24 §3.1 |
| 手动录入 | Manual Entry | 出题模式二。表单填写正文、选项（最多 6 个）、答案、知识点、难度、解析 | 24 §3 |
| OCR 扫描导入 | OCR Import | 出题模式三。拖入 JPG/PNG/PDF → `paper_cut_edu_vlm` 切题 → 人工确认 → 批量入库 | 24 §3 |
| 题型 | Question Type | 五种：`choice` 选择 / `fill` 填空 / `calc` 计算 / `experiment` 实验 / `inference` 推断 | 24 §3.1.1 |
| 难度 | Difficulty | 四级：`easy` / `medium` / `hard` / `competition`。**竞赛级不自动生成**，只支持手动录入 | 33 §8、24 §1 |
| 知识点 | Knowledge Point | 化学知识图谱节点，含名称、分类、PubChem 编号、关联题数、**动态错误率**（随每次提交实时更新） | 33 §3.2 |
| 蓝本题 | Blueprint Question | 变体生成的源题。指定 `variant_qid` 后，其知识点/难度/正文被注入 prompt | 24 §4.2 |
| 变体题 | Variant Question | 保持考点与难度、改变表层特征的衍生题。`variant_source="historical"` 表示源自真题 | 24 §4.2 |
| 变体策略 | Variant Strategy | 五种维度：数值变体、物质替换、选项重组、题干重写、难度调整 | 24 §4.3 |
| 检索增强生成 | RAG | 从历年真题库检索相似题作为生成参考。≥3 道走"基于真题生成变种"，不足则纯生成 | 24 §3.1.2 |
| 变体溯源标识 | RAG Trace | 审核报告内的 `is_from_rag` / `source_question_id` / `similarity`(0–1) / `match_method`（vector / simple / blueprint） | 24 §4.4 |
| 题库文件夹 | QuestionSet | 题库两级结构的顶层，按文件夹组织题目；系统预设文件夹**不可删除** | 24 §5.2 |
| 文件夹题目关联 | QuestionSetItem | 文件夹与题目的中间实体，含排序与加入时间。删除文件夹只删关联，题目实体保留 | 24 §5.1、29 §3.2 |
| 历年真题 | HistoricalExam | 预置的高考/模拟真题，是 RAG 知识底座。含来源、年份、题号、知识点、难度、**区分度** | 33 §6.3 |
| 区分度 | Discrimination | 统计指标，衡量题目区分优生与差生的能力 | 33 §6.3 |
| 三层搜索 | Three-tier Search | 检索真题的降级顺序：本地关键词精确匹配 → 向量召回补充 → 联网补齐（不足 3 条且有 keyword 时） | 29 §3.2 |
| 两层检索 | Two-tier Retrieval | 真题库关键词检索为第一层，ChromaDB 向量召回为第二层，仅在第一层结果不足时启用 | 24 §8.3、§15 |
| 考试生命周期 | Exam Lifecycle | `Draft`（草稿）→ `AddingQuestions`（加题）→ `Published`（发布）→ `InProgress`（作答中）→ `Completed`（完成）。发布需至少 1 题 | 24 §6.1 |
| 考试类型 | Exam Type | 月考 / 练习 / 作业。**统计口径不同**：月考进学情报告，练习进 ZPD 计算 | 33 §8 |
| 题目来源 | Question Source | AI 生成 / 手动录入 / 日常练习 / OCR 导入，用于溯源与审核策略差异化 | 33 §8 |
| 题目审核状态 | Audit Status | `passed` 通过 / `warning` 警告可用 / `blocked` 阻断不可用。阻断题**不可下发**给学生 | 33 §8 |

---

## 四、OCR 与批改

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 答题卡 OCR 批改 | Answer Sheet OCR Grading | 教学价值链**最上游入口**。上传 → 识别 → 批改 → 入库 → 触发诊断与统计 | 23 §1.1 |
| 批改管线 | 10-Step Pipeline | 批量上传 → OCR → 学生信息提取 → 答案来源选择 → LLM 批改 → 教师确认 → 保存 → 触发诊断 → 班级统计 → 报告生成 | 23 §二 |
| 上传会话 | UploadSession | 一次文件上传的完整生命周期记录，含乐观锁版本号防多端并发 | 23 §3.3 |
| 上传会话状态 | Upload Session State | `UPLOADED` → `PREVIEWING` → `READY` →（`IMPORTING` → `IMPORTED` 或 `GRADING`），另有 `DISCARDED` / `ERROR` | 23 §3.1 |
| 三引擎策略 | Three-engine Strategy | PDF 走 MinerU；图片走百度教育 OCR；两者失败降级 VLM。**MVP 只走 MinerU + 百度** | 23 §四 |
| 降级链 | Degradation Chain | 引擎失败后的有序退避：PP-OCRv6 → 百度 OCR → VLM（GLM-4V / MiMo）。降级中的会话标记"降级处理中" | 37 §六、23 §4.3 |
| 本地 OCR 引擎 | PP-OCRv6 | 答题卡默认引擎，paddle + onnxruntime 推理，无网络依赖，针对手写优化 | 37 §六 |
| 文档解析引擎 | MinerU | 独立管线，试卷 PDF → MD/JSON，做公式标准化 | 37 §六 |
| 百度教育 OCR | Baidu Edu OCR | 在线高精度降级。三接口分工：`doc_analysis`（预览+公式）、`paper_cut_edu_vlm`（切题，异步批量）、`correct_edu`（批改识别，3s 轮询/120s 超时） | 37 §六 |
| 视觉模型兜底 | VLM Fallback | 最后一层降级，用多模态模型直接读图。GLM-4V / MiMo / qwen-vl-ocr 中选可用者 | 23 §4.3 |
| 答案来源 | Answer Source | 批改用的标准答案从哪来，三模式：题库匹配 / 教师录入 / LLM 自判 | 23 §7.3 |
| OCR 任务 | OCRTask | 批量识别的调度单元，由 APScheduler **每 5 秒轮询**推进，而非 WebSocket 推送 | 23 §6 |
| 批改任务 | GradingTask | 教师视角的操作单元，一张答题卡一个任务：待处理 → 处理中 → 完成/失败 | 33 §5.3 |
| 学生提交 | StudentSubmission | 一次考试中单个学生的答卷：原图、批改图、答案列表、总分、提交时间、`graded_at` | 33 §5.2 |
| 低置信度标记率 | Low-confidence Rate | 被标为"建议人工复核"的答题卡占比，设计目标 < 10% | 23 §1.3 |
| 时间压缩比 | Time Compression | 单班批改 6 小时（手动）→ 45 分钟（半自动），设计值 87.5% | 23 §1.2 |

---

## 五、诊断（核心差异化）

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 错题诊断 | Barrier Diagnosis | 从"知道谁错了"进到"知道为什么错"。本产品的核心差异化，不是统计而是根因归因 | 26 §1.1 |
| 三维障碍模型 | Three-dimension Barrier Model | 把错误归因为三类互斥主因。每次错误只归一类，但一个学生可同时具备多类（用占比表达） | 26 §2.1 |
| 概念理解型 | Concept Barrier (`concept`) | 不理解底层概念与原理：选错基本原理、混淆相似概念、无法解释推理过程 | 26 §2.1 |
| 审题障碍型 | Reading Barrier (`reading`) | 读题不完整或落陷阱：概念掌握但应用错、漏关键词、答非所问 | 26 §2.1 |
| 表述障碍型 | Expression Barrier (`expression`) | 理解正确但表达不规范：方程式写错但推理对、算对但结果错、漏单位/有效数字 | 26 §2.1 |
| 障碍画像 | Barrier Profile | `students.barrier_type` 的 JSON，三值占比且和为 1.0，如 `{concept:0.3, reading:0.5, expression:0.2}`；由诊断引擎异步更新 | 26 §2.3、33 §9.1 |
| 三段式诊断 | Three-stage Diagnosis | 规则引擎初筛（置信度 0.5–0.7）→ LLM 深度分析 → 综合判定。兼顾速度与准确度 | 26 §3.1 |
| 诊断置信度 | Diagnosis Confidence | 三级处理：≥0.8 自动采纳；0.7–0.8 采纳但标记；<0.7 建议人工复核 | 26 §6.1 |
| 障碍配置 | BarrierConfig | 教师按班自定义阈值：概念型（默认 3）、审题型（默认 2）、表述型（默认 3）连续答错触发；掌握标准（默认连续答对 3 次）；自动同步默认**关闭** | 33 §3.1 |
| 连续计数 | Consecutive Counter | 每条作答记录上的 `consecutive_errors` / `consecutive_correct`，是阈值判定的输入 | 33 §2.5 |
| 教师覆盖 | Teacher Override | 教师可推翻 AI 判定并整体改写学生画像，覆盖操作记入日志。复核通过率目标 > 85% | 26 §八 |
| 诊断覆盖率 | Diagnosis Coverage | 答错题目中被诊断覆盖的比例，目标 > 90% | 26 §1.3 |
| 高置信度占比 | High-confidence Share | LLM 诊断中置信度 ≥ 0.8 的比例，目标 > 60% | 26 §1.3 |
| 班级障碍分布 | Class Barrier Distribution | 单次考试后按班级聚合的三类占比，是学情面板与家长报告的数据源 | 26 §十 |
| 干预建议字典 | Intervention Dictionary | 按障碍类型映射到建议动作的字典，供学习计划与报告复用 | 26 §10.5 |

---

## 六、学习干预（自适应与复习）

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 最近发展区 | ZPD (Zone of Proximal Development) | 练习难度取"略高于当前水平"的区间。判据用正确率：>90% 太简单、<30% 太难、**40%–70% 为最佳区间** | 27 §1 |
| 自适应练习 | Adaptive Practice | 消费诊断结果（障碍分布、薄弱知识点、历史正确率），为每生生成 ZPD 区间内的题目 | 27 §1 |
| 障碍-题目策略矩阵 | Barrier→Question Matrix | 按障碍类型决定给什么题（审题型给信息提取训练、表述型给规范书写训练）。**布置属破坏性操作，需审批** | 27、29 §3.3 |
| 间隔复习 | Spaced Repetition | 每道错题自动生成复习任务，按艾宾浩斯节奏推进 | 28、33 §3.3 |
| 复习级别 | Review Level | 六级：L1 隔 1 天 / L2 隔 3 天 / L3 隔 7 天 / L4 隔 14 天 / L5 隔 30 天 / L6 不再安排（已掌握）。答对升级、答错降级 | 33 §3.3 |
| 复习任务 | ReviewTask | 错题的复习单元，状态三种：待复习 / 已过期 / 已完成 | 33 §3.3 |
| 复习历史 | Review History | 每次复习的级别、日期、结果，用于追踪遗忘曲线，也是升降级算法的输入 | 33 §9.3 |
| 错题强化训练 | Mistake Training | 针对错题的变式训练子系统，MCP 侧暴露 `create_training` / `submit_training` | 28、29 §12.2 |
| 学习计划 | LearningPlan | 教师为学生制定的计划：标题、创建日期、每日任务（天数序号 + 主题 + 题量） | 33 §9.5 |
| 学情预警 | Learning Warning | 四类：连续未登录（警告）、成绩下滑（**严重**）、高错误率（警告）、新障碍出现（提示） | 33 §3.4 |
| 预警通知状态 | Warning Notification State | 每条预警分别记录是否已通知教师/家长/学生，防止同一预警重复打扰 | 33 §3.4 |
| 三维分析面板 | Three-view Analytics | 教师学情面板的三类视图：知识点错误率、障碍分布、成绩趋势 | 30 |

---

## 七、安全与审核

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 四维安全审核 | Four-dimension Audit | AI 生成题目的强制审核：系数配平、反应条件、产物稳定性、分子结构 | 25、19 §二 |
| 系数配平审核 | Coefficient Balance | 用确定性算法校验方程式配平，**不用 LLM**（LLM 约 80% 准确率，不达 100% 指标） | 37 §七 |
| 反应条件审核 | Condition Audit | 依据条件关键词规则库校验温度/催化剂/加热等标注是否缺失或错误 | 25 |
| 产物稳定性审核 | Product Stability | 判断生成产物在给定条件下是否稳定存在（如是否应写气体/沉淀符号） | 25 |
| 分子结构审核 | Structure Audit | 校验有机物结构式/官能团表述，RDKit 参与结构校验 | 25、37 §七 |
| 审核报告 | AuditReport | 四维各自结果 + 综合判定（`overall_status`）+ 耗时；变体题另带 RAG 溯源字段 | 33 §9.4、24 §4.4 |
| 化学式归一化 | Formula Normalization | 三步：保护 SMILES → 替换 LaTeX 符号（→ ⇌ ↑ ↓）→ 白名单裸式补 `$`（50+ 常见式） | 29 §3.2 |

---

## 八、Agent 概念

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 推理-行动循环 | ReAct | LLM 反复"思考 → 选工具 → 执行 → 观察"，直到生成回复。v2 递归上限 12 | 29 §2.2 |
| 单 Agent 架构 | Single-Agent (v2) | 42 个领域工具全量注入一个 Agent，由 LLM 按 docstring 自选。路由准确率 87%，比多 Agent 高 12 个百分点、延迟低 40% | 29 §2.2、37 §3 |
| 多 Agent 架构 | Multi-Agent (v1) | Coordinator + Router + 6 Sub-Agent，路由准确率仅 70–75%，**保留为回退**，通过 `version` 参数切换 | 29 §2.1 |
| 工具元数据注册表 | TOOL_META | 以工具函数为键，登记可用 Persona 与每轮 `call_limit`。启动时做**双向完整性断言**，缺一项即启动失败 | 29 §3.1 |
| 调用限次 | call_limit | 四级：严格 1 次 / 中等 2 次 / 宽松 3 次 / 开放 5 次。按破坏性与重要性分配 | 29 §5.2 |
| 意图分类器 | Gateway | 请求进入 Agent 前的预分类。LLM 语义分类为主、约 16 组中文关键词兜底，输出 `type`（chat/navigate）+ 最多 3 个建议工具 + 可选 `page`/`provider` | 29 §六 |
| 快捷路径 | navigate Shortcut | 分类为 navigate 时跳过 ReAct，直接推 `navigate` + `done` 帧。纯页面跳转不消耗 Agent 循环 | 29 §6.4 |
| 护栏层 | Guard | 请求级安全设施，每次调用新建实例。四层顺序：前置检查 → 调用限次 → 去重 → 审批门控。拦截返回结构化错误，由 LLM 决定补救 | 29 §五 |
| 去重 | Dedup | 以"工具名 + 排序后的参数串"为键，重复调用直接跳过，防 LLM 陷入调用循环 | 29 §5.2 |
| 审批门控 | Approval Gate | 破坏性操作先 `request_approval`：Agent 暂停 → 前端出确认卡片 → 确认后从检查点恢复。支持"确认/同意/可以"自然语言确认 | 29 §5.2、§5.4 |
| 确定性重放 | Deterministic Replay | 审批中断点被持久化，恢复时按记录重放，**不让 LLM 在审批点重新决策** | 29 §5.4 |
| 运行上下文 | Run Context | 每请求通过 `contextvars` 注入的 5 字段：`student_id`、`student_profile`、`persona`、`episodic`、`provider_name`。身份由服务端注入 | 29 §十五 |
| 规划器 | Planner | 把复杂目标拆成最多 6 步的结构化计划 | 29 §七 |
| 计划步骤 | PlanStep | 字段：`step`、`skill`、`args`、`depends_on`、`description`、`status`（pending/running/completed/failed/skipped） | 29 §7.1 |
| 依赖注入 | Dependency Injection | 用 `${step_N.field}` 引用前序步骤输出并替换为实际值，禁止循环依赖 | 29 §7.2、§7.3 |
| 工作记忆 | Working Memory | 内存滑动窗口，最近 20 条消息（约 10 轮），满则丢最旧。仅本次请求 | 29 §9.1 |
| 情景记忆 | Episodic Memory | 本次对话内产生的关键事件（诊断结果、考试记录），供后续轮次直接引用，随请求销毁 | 29 §9.1 |
| 学生档案 | Student Profile | 跨请求持久的学生画像（姓名、障碍分布、练习数），每次请求从库查、以 System Message 注入消息列表首位 | 29 §9.1、§9.2 |
| 上下文裁剪 | Context Trimming | 超 30 条触发三层：保留最近 6 条 → 关键词命中额外保留（上限 10 条）→ 丢弃 ≥10 条时 LLM 压缩为 ≤200 字摘要 | 29 §八 |
| 对话检查点 | Checkpoint | LangGraph 持久化的对话状态快照，进程级单例。支撑多轮引用、审批中断恢复、异常回退 | 29 §9.4、33 §7.1 |
| 对话线程 | Thread ID | 每个会话一个 ID，前缀区分端：`t-` 教师 / `s-` 学生 / `p-` 家长 / `m-` 新建。**不同线程检查点互不干扰** | 29 §19.2 |
| 长期记忆 | Long-term Memory | AsyncSqliteStore 跨会话键值：学生诊断历史（最近 5 条）、教师偏好。写入 best-effort，失败不阻塞 | 29 §9.5 |
| 服务端事件流 | SSE | 单向流式推送。事件类型见 `agent.md` R14。首 Token P95 < 3s | 29 §十三 |
| 阶段事件 | phase | 只有三态：`thinking` / `reply` / `awaiting_approval`。工具进度不塞进 phase | 29 §13.1 |
| 内联面板 | `_component` | 工具返回值中的前端专用字段，如 `exam-workbench`、`diagnosis`、`student-list`。由 Guard 剥离后转 SSE | 29 §5.3 |
| 页面跳转指令 | `_route` | 工具返回值中的跳转字段（navigate/page/populate/actions），同样被 Guard 剥离 | 29 §5.3、24 §5.4 |
| 页面桥接 | Page Bridge | Agent 与前端页面的通信协议：`navigate`（目标页+参数）、`populate`（组件+数据）、`actions`（动作列表） | 29 §21.4 |
| 文本去重 | Text Dedup | LLM 输出与上次工具输出字符重叠 > 70% 时丢弃；含 `guidance`/`step` 键视为完整答案，跳过后续文本 | 29 §13.2 |
| 技能模块 | chem_skills | 10 个化学技能子目录 + `_templates`，每个含 `engine/`（业务逻辑）与 `prompts/`（LLM 模板）。是 Agent 工具的**底层实现** | 29 §二十 |
| 模型上下文协议 | MCP | 面向外部系统的工具服务器，16 个工具，前缀 `/api/mcp`。与 Agent 工具的分工：MCP 供系统集成/定时任务，Agent 供对话 | 29 §十二 |
| 模型工厂 | Model Factory | 统一获取 LLM 实例的入口，屏蔽 Provider 差异。业务代码不得直连 SDK | 29 §十六、37 |
| 三级回退 | Tri-level Fallback | qwen-turbo 主 → deepseek-chat 备 → MiMo-V2.5 兜底（视觉/联网）；每级 3 次重试 + 指数退避 | 37 §2.3 |
| 审计日志 | Audit Log | JSONL 逐条记录技能执行：时间、persona、skill、脱敏参数、结果摘要（截断 200 字）、耗时、错误。环形缓冲保留最近 100 条 | 29 §十 |
| 脱敏字段 | Redacted Fields | 六个固定键名：`password`、`phone`、`parent_phone`、`token`、`api_key`、`secret`，值替换为 `***` | 29 §10.1 |
| 错误族 | Error Family | 六类自定义异常，均带 `code` 与 `recoverable`：SkillExecution / SkillNotFound / SkillPermission / Provider / Plan / Tool | 29 §11.1 |

---

## 九、工程质量

| 中文 | English | 定义 | 出处 |
|------|---------|------|------|
| 架构决策记录 | ADR | 只记四件事：背景、选项、决定、**放弃了什么及理由**。37 号的每个选型都是范例 | 37 §一 |
| 七层评测 | L0–L6 | L0 工具正确性 / L1 行为轨迹 / L2 输出质量（判官）/ L3 安全护栏 / L4 性能预算 / L5 稳定性回归 / L6 端到端任务 | 31 §二 |
| 快跑层 | Fast Lane | L0+L1+L4+L5，确定性、零 LLM 成本、秒级，每次提交必跑且必须 100% 绿 | 31 §二 |
| 慢跑层 | Slow Lane | L2+L3+L6，分钟级、花 token，夜间或发布前跑；**severe 一票否决**，分数只做趋势 | 31 §二 |
| 黄金数据集 | Golden Dataset | L1/L5 的固定场景与期望轨迹，用于行为断言与回归快照 | 31 |
| 测试先行 | TDD (RED→GREEN) | 先写失败测试并确认它真的红，再写最小实现让它变绿，最后重构 | 37 §八 |
| 规格驱动变更 | OpenSpec Change | 一次改动的可追踪单元：提案 → 实现 → 校验 → 归档。目录 `openspec/changes/` | 项目约定 |
| 单向依赖 | One-way Dependency | 设计文档按 19→41 递进，后者可引用前者、前者不可引用后者。代码分层同理，只允许向下依赖 | 19 §三 |
