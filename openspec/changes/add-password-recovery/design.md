# Design

## Context

认证地基已闭环(authentication 主 spec R1-R9):默认全拒中间件 + 豁免清单、6 值联合 role claim、权限矩阵、每请求查账户状态(ADR-0004)。`Account` 仅四列(id/username/password_hash/role+role_id),无 email/phone;`default_password()`(手机号后 6 位)与"initial_password 仅返回一次"模式已在家长建户确立。登录已有 host+username 维度限速。JWT 无状态、无存储,现有唯一即时失效手段是账户状态检查(spec R3)。产品侧:30 号学生详情页有"重置密码"按钮、38 号个人设置有"修改密码"入口,均无后端支撑。

## Goals / Non-Goals

**Goals:**

- 补齐凭证生命周期:自助改密(验旧密码)+ 管理员重置(临时密码一次性分发)
- "旧凭据作废"语义完整:改密/重置后,该账户全部已签发 access 与 refresh token 立即失效
- 权限矩阵扩展保持单一权威:新 `account` 资源一行,默认全拒不变

**Non-Goals:**

- 自助邮件/SMS 找回——无通道、无 email 列,校内场景由管理员线下分发(见决策 1)
- 密码复杂度策略——仅长度 ≥6,与既有 6 位默认密码一致;复杂度留待有真实用户数据后再议
- 改密/重置端点限速——登录限速已覆盖最暴力通道;持有效 token 会话内的旧密码爆破为已知限制,随审计/风控 change 再看
- 操作审计表(重置动作的留痕)——独立树梢 change,本 change 不建表
- 前端接线(30 号按钮、38 号个人设置)与 token 管理改造

## Decisions

1. **管理员重置而非自助找回**(30 号 UI 先例 + 数据模型约束):重置入口是管理端点而非邮件链接。备选:自助邮件(需 Account/Teacher/Student 加 email 列 + SMTP 通道 + token 邮件,范围三倍于此 change)、自助 SMS(同理)。校内学校管理场景中管理员分发凭据是既有惯例(入驻审批初始密码即手机号后 6 位)。

2. **权限建模为独立 `account` 资源 + `reset_password` 动作**:sys_admin 行 `{"reset_password"}`,academic_admin 行同动作,其余角色无 account 行(默认全拒)。备选:在 teacher/student/parent 三资源上各自加动作——"谁能重置谁"的规则碎片化到三行;复用 `update` 动作——语义混淆(资料编辑 ≠ 凭证重置)。`account` 资源为后续账户停用/列表留扩展位。

3. **校域边界:academic_admin 同校教师/学生 + 家长无校域**:镜像 parent:create 先例(家长表无 school_id,该授权本就无校域)。重置时按 account→role→Teacher/Student→school_id 解析归属比对;家长直接放行。备选:家长重置仅 sys_admin——比 parent:create 更严,无明显安全增益(两者同权管理家长),徒增规则特例。

4. **临时密码:未指定新密码时生成随机 6 位数字,仅响应返回一次**:三角色统一规则,镜像 initial_password 模式。备选:回退手机号后 6 位——Student 无 phone 列,规则分裂;且重置回"人尽皆知的默认值"弱于随机值。指定新密码则校验长度 ≥6 后采用。

5. **旧 token 失效:Account 加 `password_updated_epoch`(BigInteger,UTC epoch 秒,nullable)列,双检查点比对 iat**(工程评审 D2 修订,取代原 DateTime 案):JWT iat 本就是 UTC epoch 整数(core/jwt.py),列存同量纲整数,int vs int 比较零时区歧义——绕开 Python naive datetime `.timestamp()` 按本地时区解释的坑(UTC+8 环境会把改密后**新签发**的 token 误拒 8 小时)。`get_current_user`(access 通道)与 refresh 端点各加一次比对——token iat 早于最近密码变更即 401;比较逻辑收拢为单一 helper,防两处分叉。列 nullable:从未变更的账户跳过比对,迁移零回填。备选:DateTime 列 + timegm 纪律(风格与 TimestampMixin 一致,但正确性押在"记得用 timegm 不用 timestamp"上,已否)、password_version 计数器(同效但多一列语义)、token 黑名单存储(引入有状态存储,违背无状态设计,ADR-0004 语境)、不做失效(重置的"作废旧凭据"语义不完整——被攻陷或被借用的会话在 token 剩余寿命内不受任何影响,重置形同虚设)。成本近零:get_current_user 本就每请求加载 account。refresh 端点同步加检查,否则被重置账户仍可用旧 refresh 续命 7 天。**改密用户本人亦不豁免**:成功后客户端重新登录,语义统一为"密码变更 = 全端注销"。

6. **自助改密端点 `POST /api/auth/password`**:与 login/refresh 同 router,自动处于默认全拒之下,豁免清单零改动。备选:`/api/me/password`(新命名空间只为一个端点)、`PATCH /api/accounts/self`(与 admin 端点混淆)。

## Risks / Trade-offs

- [iat 秒级精度,同秒边界] → "同秒内先签发后改密"的旧 token 视为有效;测试以显式构造时间差覆盖,文档记录边界语义,不做亚秒补偿
- [重置无通知通道,用户不知密码已变] → 管理员线下告知即产品预期流程;审计表 change 落地后重置动作可留痕
- [6 位数字临时密码熵有限] → 登录端点已有 host+username 限速兜底;临时密码仅作过渡凭据,改密端点就位后应引导立即更换(前端提示,后端不强制)

## Migration Plan

Alembic 迁移加 `account.password_updated_epoch`(BigInteger,nullable,零回填);应用层新端点与矩阵行为默认全拒,无数据迁移、无破坏性变更。回滚 = 删列 + 回退代码。

## Open Questions

(无——影响 spec/方案/任务拆解的问题均已在本页敲定)
