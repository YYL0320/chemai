"""收集期环境:JWT_SECRET 先于任何 app.main 导入就位。

app/main.py 在模块级执行 create_app()(uvicorn 目标),其启动检查要求
JWT_SECRET 已设置(22 号 §8.1);pytest 收集阶段导入测试模块时即触发,
故在此 setdefault。生产环境必须显式提供真实密钥,不受此默认值影响。
"""

from __future__ import annotations

import os

os.environ.setdefault("JWT_SECRET", "test-secret")
