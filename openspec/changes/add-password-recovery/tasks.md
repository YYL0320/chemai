# Tasks

## 1. 数据模型与迁移

- [ ] 1.1 `Account` 加 `password_updated_epoch` 列(BigInteger,UTC epoch 秒,nullable,comment 说明语义),Alembic 迁移加列;验证:`alembic upgrade head` 后 SQLite schema 含该列,旧库升级零回填,`python -m pytest tests/ -q` 全绿(114 项不回归)

## 2. 旧 token 即时失效(比对 iat)

- [ ] 2.1 `services/identity.py` 加密码变更入口(更新 password_hash 与 password_updated_epoch 同事务);iat 比对收拢为单一 helper,`deps.py get_current_user` 与 `auth.py refresh` 共用(claims iat < password_updated_epoch 即 401;列为 NULL 跳过);验证:pytest 新增用例——改密后旧 access/refresh 均 401、从未改密账户不受影响

## 3. 自助改密端点

- [ ] 3.1 `auth.py` 加 `POST /api/auth/password`(验旧密码 401、新密码 pydantic 校验 ≥6 字符 422、成功后旧 token 失效),三端角色各一条用例(教师/学生/家长);验证:pytest 用例覆盖 spec R「用户自助修改密码」全部 4 scenario

## 4. 管理员重置端点

- [ ] 4.1 `core/permissions.py` 矩阵加 `account` 资源(sys_admin/academic_admin 均 `{"reset_password"}`,其余角色无行);同步更新 `tests/unit/test_permissions.py` 的 22 号 §2.1 对齐面(该测试显式捕获矩阵↔文档漂移);`services/identity.py` 加随机 6 位临时密码生成与校域解析(account→role→Teacher/Student→school_id,家长直通);验证:矩阵单测(teacher/subject_lead/student/parent 对 account 任意动作均 False)+ 临时密码格式(6 位数字)单测

- [ ] 4.2 新建 `api/accounts.py`:`POST /api/accounts/{account_id}/reset-password`(矩阵 403 → 账户 404 → 校域 403 → 执行),指定新密码与生成临时密码两形态,响应一次性返回临时密码;main.py 注册 router;验证:pytest 用例覆盖 spec R「管理员重置账户密码」全部 7 scenario,含"临时密码可立即登录"与"重置后旧 token 401"联动用例

## 5. 集成验证与文档

- [ ] 5.1 全量回归:`python -m pytest tests/ -q` 全绿且新增用例计数明确;手探:uvicorn 起服后按 QA 探针样式验证 改密→旧 token 失效→重登→重置→旧 token 失效 全链路;验证:测试输出与手探记录

- [ ] 5.2 22 号 §2.1 完整矩阵与 §2.2 摘要补 `account` 资源行(R5 文档对齐义务);33 号数据模型 §2.4 账户章节补列说明;GLOSSARY 无新增术语则不动;验证:文档 diff 与 spec/design 表述一致,test_permissions.py 全绿
