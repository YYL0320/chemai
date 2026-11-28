# Access token 2 小时 + 每请求查账户状态

22 号文档选择无状态 JWT(access 24h、无吊销),与审批流相互作用:教师账号被改为 rejected 后,其已签发 token 仍有效最长 24 小时。决定:access 缩至 2 小时;权限层每请求校验时顺带查 account_status,使审批结果即时生效;refresh token 保留 7 天。这是对"纯无状态"的部分回退——每请求一次 DB 查询,B 端流量规模下代价可接受。
