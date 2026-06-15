---
title: "代码高亮演示"
date: 2024-01-15
tags: [教程, 代码, 高亮]
---

# 代码语法高亮演示

SiteGen 内置了代码语法高亮功能，支持多种编程语言。

## Python

```python
from typing import List, Dict, Optional
import os
import re

class DataProcessor:
    """数据处理类"""
    
    def __init__(self, config: Dict[str, str]):
        self.config = config
        self._cache: Dict[str, List] = {}
    
    def process(self, data: List[str]) -> List[Dict]:
        """处理数据"""
        result = []
        for item in data:
            processed = self._transform(item)
            if processed:
                result.append(processed)
        return result
    
    def _transform(self, text: str) -> Optional[Dict]:
        """转换单个条目"""
        if not text or not text.strip():
            return None
        
        # 正则表达式处理
        pattern = r'(\w+)\s*=\s*(\d+)'
        match = re.search(pattern, text)
        
        if match:
            return {
                'key': match.group(1),
                'value': int(match.group(2))
            }
        return None

# 使用示例
config = {'mode': 'strict', 'limit': '100'}
processor = DataProcessor(config)

data = ['count = 42', 'total = 100', 'invalid line']
results = processor.process(data)

for r in results:
    print(f"{r['key']}: {r['value']}")
```

## JavaScript

```javascript
// 一个简单的待办事项应用
class TodoApp {
    constructor() {
        this.todos = JSON.parse(localStorage.getItem('todos') || '[]');
        this.filter = 'all';
    }

    addTodo(text) {
        const todo = {
            id: Date.now(),
            text: text.trim(),
            completed: false,
            createdAt: new Date().toISOString()
        };

        if (todo.text) {
            this.todos.push(todo);
            this.save();
            return todo;
        }
        return null;
    }

    toggleTodo(id) {
        const todo = this.todos.find(t => t.id === id);
        if (todo) {
            todo.completed = !todo.completed;
            this.save();
        }
    }

    deleteTodo(id) {
        this.todos = this.todos.filter(t => t.id !== id);
        this.save();
    }

    getFilteredTodos() {
        switch (this.filter) {
            case 'active':
                return this.todos.filter(t => !t.completed);
            case 'completed':
                return this.todos.filter(t => t.completed);
            default:
                return this.todos;
        }
    }

    save() {
        localStorage.setItem('todos', JSON.stringify(this.todos));
    }
}

// 使用示例
const app = new TodoApp();
app.addTodo('学习 JavaScript');
app.addTodo('完成项目');
console.log(`共 ${app.todos.length} 个待办事项`);
```

## CSS

```css
/* 卡片组件样式 */
.card {
    background-color: #ffffff;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    padding: 24px;
    margin-bottom: 16px;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

.card-title {
    font-size: 1.5rem;
    font-weight: 600;
    color: #333;
    margin-bottom: 12px;
}

.card-content {
    font-size: 1rem;
    line-height: 1.6;
    color: #666;
}

/* 响应式设计 */
@media (max-width: 768px) {
    .card {
        padding: 16px;
    }
    
    .card-title {
        font-size: 1.25rem;
    }
}
```

## JSON

```json
{
    "name": "SiteGen",
    "version": "1.0.0",
    "description": "Markdown静态站点生成器",
    "features": [
        "Markdown解析",
        "语法高亮",
        "主题切换",
        "RSS订阅"
    ],
    "config": {
        "theme": "default",
        "port": 8000,
        "output": "_site"
    },
    "active": true,
    "count": 42
}
```

## YAML

```yaml
# 站点配置
site:
  title: "我的博客"
  description: "一个使用SiteGen生成的博客"
  author: "张三"
  
theme:
  name: "default"
  primary_color: "#007bff"
  
features:
  - markdown: true
  - highlight: true
  - rss: true
  - sitemap: true

posts:
  - title: "第一篇文章"
    date: 2024-01-01
    tags: [欢迎, 公告]
    draft: false
    
  - title: "草稿文章"
    date: 2024-01-15
    tags: [草稿]
    draft: true
```

## Bash

```bash
#!/bin/bash

# 脚本功能：自动部署站点

set -e

SITE_DIR="/var/www/my-site"
SOURCE_DIR="./content"
GIT_BRANCH="main"

echo "开始部署站点..."

# 拉取最新代码
echo "正在拉取最新代码..."
git pull origin $GIT_BRANCH

# 构建站点
echo "正在构建站点..."
python sitegen.py build --theme default

# 复制到服务器目录
echo "正在部署到服务器..."
if [ -d "$SITE_DIR" ]; then
    rm -rf "${SITE_DIR:?}"/*
fi
cp -r _site/* "$SITE_DIR/"

# 设置权限
chmod -R 755 "$SITE_DIR"
chown -R www-data:www-data "$SITE_DIR"

echo "部署完成！"
echo "站点已部署到 $SITE_DIR"
```

## SQL

```sql
-- 查询用户订单统计
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    COUNT(o.id) AS order_count,
    SUM(o.total_amount) AS total_spent,
    MAX(o.created_at) AS last_order_date
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
WHERE u.status = 'active'
    AND o.created_at >= '2024-01-01'
GROUP BY u.id, u.username, u.email
HAVING COUNT(o.id) > 0
ORDER BY total_spent DESC
LIMIT 10;

-- 创建索引
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_created_at ON orders(created_at);
```

## 支持的语言

SiteGen 目前支持以下语言的语法高亮：

| 语言 | 别名 |
|------|------|
| Python | python |
| JavaScript | javascript, js |
| HTML | html |
| CSS | css |
| JSON | json |
| YAML | yaml, yml |
| Bash | bash, sh |
| SQL | sql |

更多语言支持即将推出！你也可以通过自定义模板来扩展高亮功能。

参考 [[Markdown语法示例]] 了解更多语法。
