# Proposal

## Why

主库 ORM 已按 33 号文档落地(23 表),但认证体系完全未实现——无 JWT 工具、无中间件、无登录端点,只存在于 22 号权限文档。且文档与 ORM 存在三处冲突(家长登录通道、Student.status、教师申请表),原型期遗留的中间件白名单按前缀豁免了题库/班级/OCR/Agent 等八类核心业务路径,与产品安全原则"禁止什么比允许什么更重要"直接冲突。任何业务端点落地之前,认证地基必须先定型。

## What Changes

- **数据模型对齐**:Teacher/Student/Parent 三表加反向 `account_id` 外键(ADR-0002);Student 补 `status` 字段;补建 `teacher_application` 入驻申请表
- **认证栈从零实现**:JWT 签发/校验(PyJWT,HS256 白名单,role claim 装 6 值联合,ADR-0003;实现库变更见 ADR-0006)、默认全拒中间件 + 最小豁免清单(ADR-0005)、权限矩阵代码常量 + 三层权限检查
- **登录与审批通道**:教师/学生统一登录、家长独立登录(统一账户 + 独立端点,ADR-0001)、教师入驻审批状态机、家长绑定校验
- **Token 生命周期**:access 2 小时 + 每请求查账户状态 + refresh 7 天(ADR-0004),审批结果即时生效
- **文档修订**:22 号 §7.1 白名单章节重写为豁免清单、§2.2 摘要与矩阵对齐;33 号家长/账户章节与 ADR 对齐

## Capabilities

### New Capabilities

- `authentication`: 统一账户认证与访问控制——三端登录通道、token 生命周期、默认全拒豁免机制、权限矩阵与数据范围隔离、教师入驻与学生状态审批

### Modified Capabilities

(无——项目尚无既有 spec,本 change 为首个能力)

## Impact

- `backend/app/models/identity.py`:Student 加 status;三张身份表加 account_id 反向指针
- `backend/app/models/`:新增教师入驻申请表模型
- `backend/app/`:新增认证模块(JWT 工具、中间件、权限矩阵、登录/审批/绑定端点)
- 数据库迁移:3 处表结构变更 + 1 张新表
- 文档:`desigh/4.产品设计/` 22 号、33 号修订
- 决策依据:`desigh/adr/0001-0005`、`GLOSSARY.md`(端/岗位/统一账户/豁免清单等术语)
