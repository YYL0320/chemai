# JWT role claim 装 6 值联合

"role"一词在系统里三处过载:Account.role(端,3 值)、Teacher.role(岗位,4 值)、JWT payload。决定:JWT 只带一个 role claim,装 6 值联合(sys_admin / academic_admin / subject_lead / teacher / student / parent)——六个取值在两套枚举间无字符串冲突,claim 本身无歧义;端由 6 值直接判定,role 为四教师值时岗位级权限再查 Teacher.role。术语上"端"与"岗位"已分名,见 GLOSSARY.md。
