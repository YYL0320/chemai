# Spec Delta

## Purpose

统一账户认证与访问控制:定义三端(教师端/学生端/家长端)如何登录、token 如何签发与失效、请求如何被默认全拒的中间件与权限矩阵裁决,以及账号审批与家校绑定的边界。能力覆盖认证(你是谁)与授权(你能做什么)两层,数据隔离范围规则一并提供;凭证生命周期(自助改密与管理员重置)一并覆盖。

## ADDED Requirements

### Requirement: 用户自助修改密码

系统 SHALL 提供 `POST /api/auth/password` 端点,允许已认证的三端用户(教师/学生/家长)验证旧密码后设置新密码;新密码 MUST 至少 6 个字符;旧密码验证失败 SHALL 返回 HTTP 401;修改成功后,该账户此前签发的所有 access token 与 refresh token MUST 立即失效,客户端须重新登录。

#### Scenario: 改密成功
- **WHEN** 已登录用户以正确旧密码与不少于 6 个字符的新密码调用改密端点
- **THEN** 返回成功响应,密码更新;该用户旧 access token 与旧 refresh token 在后续请求中返回 HTTP 401

#### Scenario: 旧密码错误
- **WHEN** 已登录用户提交错误的旧密码
- **THEN** 返回 HTTP 401,密码不变

#### Scenario: 新密码过短
- **WHEN** 已登录用户提交少于 6 个字符的新密码
- **THEN** 返回校验失败响应,密码不变

#### Scenario: 家长通道改密
- **WHEN** 持家长 token 的用户调用改密端点
- **THEN** 行为与教师/学生一致:验证旧密码、更新密码、旧 token 失效

### Requirement: 管理员重置账户密码

系统 SHALL 提供 `POST /api/accounts/{account_id}/reset-password` 端点,按权限矩阵 `account:reset_password` 裁决:sys_admin SHALL 可重置全部账户;academic_admin SHALL 仅可重置同校教师与学生账户及家长账户(家长无校域,镜像 parent:create 先例);矩阵无此授权的岗位 SHALL 返回 HTTP 403。请求未携带新密码时,系统 SHALL 生成随机 6 位临时密码并仅在本次响应中返回;请求携带新密码时 MUST 校验至少 6 个字符。目标账户不存在 SHALL 返回 HTTP 404;academic_admin 重置异校教师或学生账户 SHALL 返回 HTTP 403。重置成功后,目标账户此前签发的所有 token MUST 立即失效。

#### Scenario: 指定新密码重置
- **WHEN** sys_admin 对某账户提交明确的新密码
- **THEN** 密码更新为指定值;该账户旧 token 在后续请求中返回 HTTP 401

#### Scenario: 未指定新密码生成临时密码
- **WHEN** 调用重置端点且请求不携带新密码
- **THEN** 系统生成随机 6 位临时密码,仅在本次响应中返回;该临时密码可立即用于登录

#### Scenario: academic_admin 重置同校学生
- **WHEN** academic_admin 重置其所在学校的学生账户
- **THEN** 重置成功

#### Scenario: academic_admin 重置异校账户被拒
- **WHEN** academic_admin 重置非其所在学校的教师或学生账户
- **THEN** 返回 HTTP 403,密码不变

#### Scenario: academic_admin 重置家长
- **WHEN** academic_admin 重置家长账户
- **THEN** 重置成功(家长无校域,与 parent:create 先例一致)

#### Scenario: 无授权岗位被拒
- **WHEN** 持 teacher、subject_lead、student 或 parent 角色调用重置端点
- **THEN** 返回 HTTP 403

#### Scenario: 目标账户不存在
- **WHEN** 对不存在的账户标识调用重置端点
- **THEN** 返回 HTTP 404
