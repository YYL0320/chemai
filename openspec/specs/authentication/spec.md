# authentication Specification

## Purpose

统一账户认证与访问控制:定义三端(教师端/学生端/家长端)如何登录、token 如何签发与失效、请求如何被默认全拒的中间件与权限矩阵裁决,以及账号审批与家校绑定的边界。能力覆盖认证(你是谁)与授权(你能做什么)两层,数据隔离范围规则一并提供。

## Requirements

### Requirement: 教师与学生统一登录

系统 SHALL 提供 `POST /api/auth/login` 端点,以用户名与密码对教师和学生身份进行认证;认证成功 SHALL 返回 access token 与 refresh token,token payload SHALL 包含 user_id、role(6 值联合:sys_admin/academic_admin/subject_lead/teacher/student/parent)、school_id、type、iat、exp;role 为四教师值时,岗位级权限 SHALL 以 Teacher.role 为准。

#### Scenario: 凭据正确登录成功
- **WHEN** 已批准的教师以正确用户名和密码调用登录端点
- **THEN** 返回 access token 与 refresh token,payload 中 role 为该教师的岗位值,school_id 为其所属学校

#### Scenario: 密码错误
- **WHEN** 用户名存在但密码不匹配
- **THEN** 返回 HTTP 401,不签发 token

#### Scenario: 未批准账号登录被拒
- **WHEN** 账号状态为 pending 或 rejected 的教师尝试登录
- **THEN** 返回拒绝响应,不签发 token

### Requirement: 家长独立登录通道

系统 SHALL 提供 `POST /api/parent/login` 独立登录端点;家长身份 MUST 存在于统一账户(role=PARENT);家长 token MUST 不包含 school_id。

#### Scenario: 家长登录成功
- **WHEN** 家长以手机号与密码调用家长登录端点且凭据正确
- **THEN** 返回 token,payload 中 role 为 parent 且不含 school_id

#### Scenario: 家长 token 无学校上下文
- **WHEN** 解析任何家长 token
- **THEN** payload 中不存在 school_id 字段

### Requirement: Token 生命周期与审批即时生效

access token 有效期 SHALL 为 2 小时,refresh token SHALL 为 7 天且 type 字段区分两者;权限层 SHALL 在每次请求校验时检查账户当前状态;账号被置为 rejected 后,其未过期的已签发 token MUST 立即失效于后续请求。

#### Scenario: access token 过期
- **WHEN** 携带超过 2 小时的 access token 请求受保护端点
- **THEN** 返回 HTTP 401,客户端可用 refresh token 换取新 access token

#### Scenario: 被拒教师的旧 token 即时失效
- **WHEN** 教师账号被管理员改为 rejected 后,该教师持未过期 token 请求受保护端点
- **THEN** 返回 HTTP 401 或 403,请求不被处理

#### Scenario: refresh token 换新
- **WHEN** 持有效 refresh token(7 天内)调用刷新端点
- **THEN** 返回新的 access token

### Requirement: 默认全拒认证中间件

对所有 `/api/*` 路径,系统 SHALL 默认要求有效 JWT 认证;豁免 MUST 仅限显式维护的最小集合(登录端点、refresh 换新端点、家长登录、教师入驻申请提交、文档与健康检查路径——含 /docs 与 /redoc),豁免清单 MUST 与 22 号文档原型期的大面积前缀豁免彻底切割;缺失或无效 token 请求非豁免路径 SHALL 返回 HTTP 401。实现将默认全拒覆盖到全部路径(而非仅 /api/*),严于本条下限;文档路径经豁免清单放行。

#### Scenario: 核心业务路径无 token 被拒
- **WHEN** 不携带 token 请求 `/api/question/` 或 `/api/agent/` 下的端点
- **THEN** 返回 HTTP 401,请求不进入业务处理

#### Scenario: 豁免路径可达
- **WHEN** 不携带 token 请求豁免清单内的路径(如登录端点、健康检查)
- **THEN** 请求正常进入该端点处理

### Requirement: 权限矩阵为授权唯一权威

系统 SHALL 以代码中的权限矩阵常量作为资源级授权的唯一权威数据源;每个受保护端点 SHALL 依据矩阵对(角色, 资源, 操作)三元组裁决;矩阵拒绝的操作 SHALL 返回 HTTP 403;权限矩阵 SHALL 覆盖学生端自身数据与作业的读取权限,文档摘要 MUST 与矩阵保持一致。

#### Scenario: 岗位有权限的操作通过
- **WHEN** 普通教师调用其矩阵允许的考试创建操作
- **THEN** 请求通过资源级授权进入业务处理

#### Scenario: 岗位无权限的操作被拒
- **WHEN** 教务管理员尝试创建考试(矩阵中 exam create 为否)
- **THEN** 返回 HTTP 403

#### Scenario: 学科组长只读
- **WHEN** 学科组长对任意资源执行写操作
- **THEN** 返回 HTTP 403

### Requirement: 教师数据范围隔离

同一端点按角色返回不同数据范围:普通教师 SHALL 仅见其任课关系覆盖的班级;教务管理员与学科组长 SHALL 见同校全部班级;admin SHALL 见全部学校;越界访问 SHALL 返回空结果或 403。

#### Scenario: 教师访问非任教班级
- **WHEN** 普通教师请求其未任教班级的学生列表
- **THEN** 返回空结果或 403,不泄露该班级数据

#### Scenario: 教务管理员访问同校班级
- **WHEN** 教务管理员请求其所在学校的任意班级学生列表
- **THEN** 返回该班级学生数据

### Requirement: 教师入驻审批状态机

系统 SHALL 提供教师入驻申请与审批流程:申请创建后状态为 pending;审批操作 MUST 通过双重权限检查(资源级 teacher:create + 内联 admin 岗位校验);审批通过时系统 SHALL 在同一事务内创建 Teacher 记录(role=teacher,状态 approved)与对应统一账户(初始密码为手机号后 6 位);审批拒绝 SHALL 记录审批人与原因。

#### Scenario: 提交入驻申请
- **WHEN** 未注册教师提交入驻申请
- **THEN** 创建状态为 pending 的申请记录,等待审批

#### Scenario: 审批通过自动开户
- **WHEN** admin 审批通过一条 pending 申请
- **THEN** 同一事务内创建 Teacher 记录与统一账户,教师可立即登录

#### Scenario: 非 admin 无法审批
- **WHEN** 教务管理员或其他岗位调用审批端点
- **THEN** 返回 HTTP 403

#### Scenario: 重复审批同一申请
- **WHEN** 对已离开 pending 状态(已 approved 或已 rejected)的申请再次调用审批端点
- **THEN** 返回 HTTP 409,申请状态不变,不产生新的审批记录

### Requirement: 学生账户状态

学生记录 SHALL 携带 status 字段,创建时默认 approved;status 为 pending 或 rejected 的学生 MUST 被登录拒绝。

#### Scenario: 被拒学生登录被拒
- **WHEN** status 为 rejected 的学生尝试统一登录
- **THEN** 返回拒绝响应,不签发 token

### Requirement: 家长绑定边界校验

系统 SHALL 以 6 位绑定码建立亲子绑定:学生在学生端生成绑定码,绑定端点验证学生标识与绑定码匹配后创建绑定记录;家长端的每个子女数据查询端点 MUST 前置验证绑定关系为 active,无有效绑定 SHALL 返回 HTTP 403。

#### Scenario: 绑定码正确建立绑定
- **WHEN** 家长提交与学生绑定码匹配的绑定请求
- **THEN** 创建状态为 active 的绑定记录

#### Scenario: 家长访问未绑定子女被拒
- **WHEN** 家长请求其未绑定(或已解绑)学生的数据
- **THEN** 返回 HTTP 403,不返回该学生任何数据
