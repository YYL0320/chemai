# Proposal

## Why

密码找回流程在 add-auth-foundation 的 Non-Goals 中明确 defer,当前系统一旦忘记密码无任何恢复路径——账户实质永久锁死。产品文档已承诺两处 UI 入口:30 号学情分析的学生详情页有"重置密码"按钮,38 号前端规格 §449 个人设置可"修改密码"——后端能力缺口必须补齐。自助邮件路线不可行:`Account` 表无 email/phone 列、无邮件通道,校内场景应由管理员重置(22 号 §5.1 "初始密码=手机号后 6 位"已确立管理员分发凭据的先例)。

## What Changes

- **管理员重置密码**:新增 `POST /api/accounts/{account_id}/reset-password`;权限矩阵新增 `account` 资源与 `reset_password` 动作——sys_admin 可重置全部账户,academic_admin 可重置同校教师/学生与家长(镜像 parent:create 的无校域先例);未指定新密码时生成随机 6 位临时密码,仅在响应中返回一次(镜像家长建户 initial_password 模式)
- **用户自助改密**:新增 `POST /api/auth/password`,三端(教师/学生/家长)已登录用户验证旧密码后设置新密码;成功后客户端重新登录
- **密码变更即时失效**:Account 新增 `password_updated_epoch` 列(BigInteger UTC epoch 秒,工程评审后定为整数列以规避时区歧义);access 检查(get_current_user)与 refresh 通道均比对 token iat,早于最近密码变更的已签发 token 立即失效——重置与改密的"旧凭据作废"语义才完整
- **文档修订**:22 号 §2.1 完整矩阵与 §2.2 摘要补 `account` 资源行(主 spec R5"文档摘要 MUST 与矩阵保持一致";test_permissions.py 对齐测试拦截漂移);33 号数据模型 §2.4 账户章节补列说明

## Capabilities

### New Capabilities

(无——密码管理是 authentication 能力内凭证生命周期的自然延伸,不另立能力)

### Modified Capabilities

- `authentication`: 新增密码管理两组 requirement(自助修改密码、管理员重置密码),并把"密码变更后旧 token 即时失效"纳入既有"Token 生命周期与审批即时生效"的失效语义族

## Impact

- `backend/app/api/accounts.py`(新):管理员重置端点
- `backend/app/api/auth.py`:自助改密端点;refresh 通道加 iat 检查
- `backend/app/api/deps.py`:get_current_user 加 iat 检查
- `backend/app/core/permissions.py`:矩阵加 `account` 资源行
- `backend/app/models/identity.py` + `alembic/`:Account 加 `password_updated_at` 列及迁移
- `backend/app/services/identity.py`:临时密码生成工具
- `desigh/4.产品设计/33-数据模型设计.md`:账户章节补列
- `desigh/4.产品设计/22-权限分级与访问控制系统设计.md`:§2.1/§2.2 矩阵摘要补 account 行(R5 对齐义务)
- 前端改造(30 号按钮接线、38 号个人设置)不在本 change 范围
