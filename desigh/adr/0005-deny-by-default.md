# 认证豁免默认全拒,豁免清单最小化

22 号文档的 HTTP 中间件白名单按前缀豁免了 /api/agent/、/api/question/、/api/ocr/ 等八类核心业务路径(原型期遗留),与该文档自己的原则"禁止什么比允许什么更重要"冲突,也是与 §2.1"这些端点受 JWT 中间件控制"矛盾之源。决定:所有 /api/* 路径默认要求 JWT 认证,豁免仅限显式列出的最小集合——`POST /api/auth/login`、`POST /api/auth/refresh`(补充于实施:spec R3 要求 access 过期后可刷新,该端点凭证为 refresh token 本身)、`POST /api/parent/login`、教师入驻申请提交、`/docs`、`/redoc`(补充于实施,与 /docs 同为文档基础设施)、`/openapi.json`、`/health`。原型期大名单整体废弃。
