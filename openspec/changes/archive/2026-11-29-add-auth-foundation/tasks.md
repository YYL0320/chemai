# Tasks

## 1. 实施前置确认

- [x] 1.1 与用户逐项确认 design.md「待确认默认值」表 5 项(家长创建流程 / refresh 轮换 / 豁免匹配方式 / school_id 时机 / 登录限速),按结论修订 spec、design、tasks 并在 design.md 记录最终决定。验证:design.md 待确认节更新为最终决定,无遗留"待确认"标记 → 已确认:#1 管理员后台建(偏离推荐)、#2 无轮换、#3 精确匹配、#4 登录时写入、#5 内存限速(按推荐采纳)

## 2. 数据模型对齐与迁移

- [x] 2.1 引入 Alembic 并初始化迁移环境,生成空基线。验证:`alembic upgrade head` 在空库执行成功
- [x] 2.2 identity.py:Teacher/Student/Parent 加 `account_id` 外键列(ADR-0002,Account.role_id 保留用于登录解析),双向 relationship 可解析;身份创建统一走单一函数,事务内同步写 role_id 与 account_id 两侧。验证:`configure_mappers()` 通过,迁移文件生成,单测断言两指针互相一致
- [x] 2.3 Student 加 `status` 字段(枚举 pending/approved/rejected,默认 approved)。验证:模型单测断言默认值,迁移回填存量行为 approved
- [x] 2.4 新建 `teacher_application` 模型:申请人姓名、手机号、学校、学科、状态(pending/approved/rejected)、审批人、审批时间、创建时间。验证:模型单测 + `alembic upgrade head` 成功
- [x] 2.5 迁移回滚验证:`alembic downgrade -1` 后再次 `upgrade head`,数据完整。验证:downgrade/upgrade 双向通过
- [x] 2.6 修订 33 号文档家长/账户章节,与 ADR-0001(统一账户+独立端点)、ADR-0002(反向指针)对齐。验证:文档描述与新表结构逐条一致

## 3. JWT 工具与权限矩阵

- [x] 3.1 引入 pyjwt 依赖,实现 JWT 签发/校验(算法白名单 HS256,拒绝 alg=none 及其他算法;role 装 6 值联合;type=access/refresh;2h/7d;密钥环境变量缺失时启动失败)。验证:单测覆盖签发→校验往返、过期拒绝、签名篡改拒绝、非法算法拒绝
- [x] 3.2 新建 `permissions.py` 权限矩阵常量:22 号 §2.1 十资源 × 操作 × 岗位逐格落位,并补学生端 self_data / assignment 读取行。验证:矩阵单测按 §2.1 矩阵逐格断言
- [x] 3.3 实现 PermissionChecker 与 `require_permission` 装饰器,校验时每请求查 account_status(ADR-0004)。验证:单测——矩阵允许的操作通过、拒绝的操作 403、rejected 账号即使 token 未过期也被拒
- [x] 3.4 修订 22 号文档 §2.2 摘要,与 permissions.py 常量对齐(消灭摘要与矩阵的漂移)。验证:摘要逐条与代码常量一致

## 4. 默认全拒中间件

- [x] 4.1 重写 HTTP 中间件:除豁免清单外所有 `/api/*` 强制有效 JWT,缺失/无效返回 401;豁免清单硬编码为常量(auth/login、parent/login、teacher-applications 提交、/docs、/openapi.json、/health)。验证:集成测试——`/api/question/` 无 token 返回 401(旧前缀白名单行为废除),豁免路径无 token 可达
- [x] 4.2 豁免匹配按精确路径+HTTP 方法实现(默认值 #3 已确认)。验证:集成测试——豁免条目之外的同前缀路径(如 `/api/auth/other`)仍被 401
- [x] 4.3 修订 22 号文档 §7.1:白名单章节重写为豁免清单,与代码常量逐条一致。验证:新增豁免对齐测试(导入豁免清单常量,断言与 22 号文档 §7.1 表格逐条一致)通过

## 5. 登录、刷新与家长通道

- [x] 5.1 实现 `POST /api/auth/login`:教师/学生统一登录,组装 payload(role 6 值、user_id、school_id——学生按待确认默认值 #4 登录时三跳派生),pending/rejected 账号拒绝。验证:集成测试覆盖成功/密码错 401/状态拒绝三类场景
- [x] 5.2 实现 refresh 端点:type=refresh 换新 access(按待确认默认值 #2 决定是否轮换)。验证:集成测试——7 天内换新成功,过期 401,access 不能当 refresh 用
- [x] 5.3 实现 `POST /api/parent/login`:家长独立通道,payload 无 school_id。验证:集成测试——登录成功且解析 payload 无 school_id 字段
- [x] 5.4 教师登录/家长登录/绑定码校验端点限速(默认值 #5 已确认):IP+账号双维计数,超限锁 15 分钟,内存实现。验证:集成测试——连续失败超阈值后返回限速响应,窗口期后恢复
- [x] 5.5 家长管理端点(默认值 #1 已确认:管理员后台建):教务/admin 创建 Parent+Account(role=PARENT,初始密码手机号后 6 位),矩阵新增 parent 资源行。验证:集成测试——教务创建家长后家长可登录;普通教师创建返回 403

## 6. 审批、绑定与数据范围

- [x] 6.1 教师入驻申请提交端点(豁免路径,创建 pending 记录)。验证:集成测试——未认证可提交,记录状态 pending
- [x] 6.2 审批端点:双重权限检查(资源级 teacher:create + 内联 admin 校验),通过时事务内建 Teacher(role=teacher,approved)+Account(初始密码手机号后 6 位)。验证:集成测试——admin 审批后新教师可登录;教务管理员审批返回 403;对非 pending 状态重复审批返回 409
- [x] 6.3 家长绑定端点:绑定码校验创建 active 绑定;家长端数据查询前置验证 binding active,无绑定 403。验证:集成测试——正确码绑定成功、错误码失败、未绑定子女查询 403、解绑后查询 403
- [x] 6.4 数据范围隔离:普通教师仅任教班级(经任课关系),教务管理员/学科组长同校全部,admin 全量。验证:集成测试——教师请求非任教班级返回空/403,教务管理员返回同校数据

## 7. 集成回归

- [x] 7.1 全量回归:认证相关测试全部通过,`configure_mappers()` 通过,`alembic upgrade head` 在干净库一次成功。验证:pytest 全绿 + 迁移命令零报错

## Workflow follow-up

- 实施完成后按项目评审要求归档 change(/opsx:archive),将 delta spec 同步进 main spec。
