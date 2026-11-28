# 家长认证走统一账户,登录走独立端点

33 号文档(数据模型权威)规定统一账户体系,Account 与 Parent 一对一;22 号文档又给家长一条完全独立的认证通道(phone+bind_code,不进 account 表),两者冲突。决定:家长保留 Account 记录(role=PARENT,凭据统一存放),但登录端点与 JWT 签发独立实现(`POST /api/parent/login`),token 不含 school_id,保留家长低频、无学校上下文的使用特性。

## Considered Options

- 完全独立认证(家长不进 account 表)——被否:多子女绑定、账号停用、凭据管理将失去单一挂靠点,且与数据模型权威文档冲突。
