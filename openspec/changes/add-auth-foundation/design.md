# Design

## Context

主库 ORM 已落地(backend/app/models/ 九文件,SQLAlchemy 2.0,23 表),认证体系从零开始。五项架构决策已在 grill 会话中敲定并记录为 ADR(desigh/adr/0001–0005),术语表见仓库根 GLOSSARY.md("端"与"岗位"已分名)。本设计不再复述 ADR 内容,只给出实现取向。

## Goals / Non-Goals

**Goals:**

- 认证栈完整落地:JWT 签发/校验、默认全拒中间件、权限矩阵、三端登录、审批流、绑定校验
- 数据模型与已敲定决策对齐:反向指针、Student.status、teacher_application 表
- 审批结果对已签发 token 即时生效

**Non-Goals:**

- 业务端点本体(exam/question/ocr/agent 等)——本 change 只交付它们脚下的认证地基
- 操作审计表(菜单有"操作日志"页,数据模型无表)——留待后续 change
- Redis 限速、绑定码生命周期细则、密码找回流程——见 Open Questions
- 前端 token 管理改造

## Decisions

已敲定决策(详见对应 ADR,此处只列实现含义):

1. **家长统一账户 + 独立端点**(ADR-0001):Parent 建档时同步创建 Account(role=PARENT);登录端点独立实现,签发路径与教师/学生共用 JWT 工具但组装不同 payload(无 school_id)
2. **反向指针**(ADR-0002):Teacher/Student/Parent 三表各加 `account_id` 外键;登录解析仍走 `Account.role_id`,双向关联均落外键约束
3. **JWT role claim 6 值联合**(ADR-0003):单一 role claim;权限中间件据此判断端,矩阵检查器对教师值再查岗位
4. **Token 生命周期**(ADR-0004):access 2h、refresh 7d;权限层每请求查 account_status(顺带完成反向指针的"教师→账号"查询);refresh type="refresh"
5. **默认全拒**(ADR-0005):中间件先匹配豁免清单(精确条目),未命中一律要求 JWT;豁免清单硬编码于中间件模块并以常量暴露,与文档 §7.1 修订同步

新实现取向:

- **JWT 用 PyJWT 实现**(评审 D5 决策,替代 22 号 §8.1 的纯 Python 约束,见 ADR-0006):算法白名单 HS256;密钥读环境变量,缺失时启动即失败
- **三层检查架构**(22 号 §7 既定):L1 中间件管认证、L2 PermissionChecker 管授权、L3 `require_permission` 装饰器管声明;矩阵常量独立成 `permissions.py`,学生端资源行(self_data/assignment)随本次补入
- **数据库迁移**:项目尚未引入迁移工具,本 change 一次性引入 Alembic 并生成首个迁移(反向指针三列 + status 列 + 申请表),不为省事用 create_all——后续所有模型变更都需要可回放的历史

## 待确认默认值(已于 2026-11-28 实施前逐项确认)

以下 5 项来自 grill 第 2 轮,已按任务 1.1 与用户逐项确认,最终决定如下:

| # | 问题 | 最终决定 | 备注 |
|---|------|---------|------|
| 1 | 家长记录由谁创建 | **管理员后台建**(教务/admin 经家长管理端点创建 Parent+Account,role=PARENT) | 偏离推荐(自助注册),无自助注册端点;任务 5.5 相应改写 |
| 2 | refresh 轮换语义 | **无轮换**:type="refresh" 7 天内可重复换新 access;泄露靠更换 JWT 密钥兜底 | 与 ADR-0004 一致 |
| 3 | 豁免清单匹配方式 | **精确路径+HTTP 方法**逐条匹配 | ADR-0005 实现前提 |
| 4 | 学生 token 的 school_id | **登录时**经 class→grade→school 三跳派生写入 claim | 与 ADR-0004 每请求成本约定一致 |
| 5 | 登录端点限速 | **内存限速**:教师登录/家长登录/绑定码校验,IP+账号双维计数,超限锁 15 分钟 | 用户未及答复,按推荐采纳,可随时推翻 |

## Risks / Trade-offs

- [refresh 无轮换:泄露后 7 天窗口内可被持续利用] → 接受(ADR-0004/待确认#2 一致);密钥更换可整体吊销;出现真实泄露事件后再升级轮换方案
- [每请求查 account_status:每请求一次 DB 查询] → B 端流量规模可接受;查询走主键,开销恒定
- [内存限速在多进程/重启下失效] → 单进程部署阶段够用;上多 worker 或多实例时切换集中式存储
- [初始密码=手机号后 6 位,弱口令] → 首登强制改密的策略列入待确认默认值的关联项;若不强制,至少登录端点限速兜底
- [默认全拒可能误伤尚在开发中的端点] → 豁免清单改动走代码评审;新增端点默认受保护,豁免需显式添加

## Migration Plan

1. 引入 Alembic,生成首个迁移:三列反向指针(回填存量数据)+ student.status(默认 approved)+ teacher_application 表
2. ORM 模型同步修改,`configure_mappers()` 通过
3. 认证模块逐端点落地,每端点附矩阵声明
4. 22/33 号文档修订与代码同 PR 提交
5. 回滚:迁移提供 downgrade;中间件豁免清单回退即恢复旧行为(不推荐,仅应急)

## Open Questions

- 迁移工具若团队拒绝 Alembic,退路是 create_all + 手工 DDL 脚本——影响 tasks 的迁移条目,不影响 spec
- 绑定码生命周期(有效期、轮换周期、一码多用)——树梢问题,留待家长端 change
- 操作审计表设计——留待后续 change
- 密码找回流程——留待后续 change
