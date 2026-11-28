# 身份表持反向 account_id 外键,Account.role_id 保留

Account.role_id 是无外键的多态关联,数据库层无法防止悬空引用,反向查询(教师→账号)需绕道。决定:Teacher / Student / Parent 三表各加 account_id 外键指向 account,Account.role_id 保留用于登录解析;双向关联全部落数据库外键。选择时机:主库迁移尚未建立,此刻改动零成本。

## Considered Options

- 维持现状(应用层保证完整性)——被否:完整性靠约定不靠约束。
- 三列可空外键 + CHECK(teacher_id / student_id / parent_id 恰一非空)——被否:三列冗余,查询语义更绕。
