---
title: "进阶教程：自定义主题和模板"
date: 2024-01-18
tags: [教程, 进阶, 主题]
---

# 进阶教程：自定义主题和模板

在本教程中，你将学习如何自定义站点的外观，包括主题切换和模板自定义。

## 主题切换

SiteGen 内置了三种主题，你可以通过 `--theme` 参数切换。

### 默认主题 (default)

```bash
python sitegen.py build --theme default
```

默认主题是一个清爽的浅色主题，适合大多数场景。

### 暗色主题 (dark)

```bash
python sitegen.py build --theme dark
```

暗色主题对眼睛更友好，适合夜间阅读。

### 极简主题 (minimal)

```bash
python sitegen.py build --theme minimal
```

极简主题专注于内容，去除了多余的装饰。

## 自定义 CSS

如果你想在现有主题的基础上做一些小调整，可以添加自定义 CSS。

### 步骤

1. 在 `static/css/` 目录下创建 `custom.css` 文件
2. 添加你的自定义样式
3. 在自定义模板中引入这个 CSS 文件

### 示例

```css
/* static/css/custom.css */

/* 修改主色调 */
:root {
    --primary-color: #ff6b6b;
}

/* 自定义标题样式 */
h1, h2, h3 {
    font-weight: 700;
    letter-spacing: -0.02em;
}

/* 添加一些装饰 */
.content blockquote {
    position: relative;
    padding-left: 1.5rem;
}

.content blockquote::before {
    content: '"';
    position: absolute;
    left: 0;
    top: -0.5rem;
    font-size: 2rem;
    color: #ddd;
}
```

## 自定义模板

如果你想要完全控制页面的 HTML 结构，可以使用自定义模板。

### 创建模板目录

在你的站点根目录下创建 `_templates/` 目录：

```bash
mkdir _templates
```

### 可用的模板

你可以自定义以下模板：

| 模板名 | 用途 |
|--------|------|
| `base.html` | 基础布局模板 |
| `page.html` | 文章页面模板 |
| `tag.html` | 标签详情页模板 |
| `tags.html` | 标签列表页模板 |

### 模板语法

SiteGen 的模板系统支持以下功能：

#### 变量输出

```html
<title>{{ title }} - {{ site_title }}</title>
```

#### 条件判断

```html
{% if has_sidebar %}
<aside class="sidebar">
    {{ sidebar }}
</aside>
{% endif %}
```

#### 循环

```html
<ul>
    {% for tag in tags %}
    <li><a href="/tags/{{ tag }}/">{{ tag }}</a></li>
    {% endfor %}
</ul>
```

#### 包含

```html
{% include 'header.html' %}
```

### 可用的模板变量

#### 通用变量

| 变量 | 描述 |
|------|------|
| `title` | 页面标题 |
| `site_title` | 站点标题 |
| `content` | 页面主要内容（HTML） |
| `nav` | 导航栏 HTML |
| `breadcrumb` | 面包屑导航 HTML |
| `toc` | 目录 HTML |
| `has_sidebar` | 是否有侧边栏 |
| `has_breadcrumb` | 是否有面包屑 |
| `year` | 当前年份 |
| `feed_url` | RSS Feed URL |

#### 文章页面变量

| 变量 | 描述 |
|------|------|
| `page` | 页面对象 |
| `date` | 发布日期 |
| `tags` | 标签列表 |

### 自定义模板示例

创建 `_templates/page.html`：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} | {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <link rel="stylesheet" href="/static/css/custom.css">
</head>
<body>
    {% include 'header.html' %}
    
    <main>
        <article>
            <header>
                <h1>{{ title }}</h1>
                {% if date %}
                <time>{{ date }}</time>
                {% endif %}
            </header>
            
            <div class="content">
                {{ content }}
            </div>
            
            <footer>
                {% if tags %}
                <div class="tags">
                    {% for tag in tags %}
                    <a href="/tags/{{ tag }}/">#{{ tag }}</a>
                    {% endfor %}
                </div>
                {% endif %}
            </footer>
        </article>
    </main>
    
    {% include 'footer.html' %}
</body>
</html>
```

## 完整示例

让我们创建一个完整的自定义模板，添加文章阅读时间估算功能。

### 1. 创建模板目录

```bash
mkdir -p _templates
```

### 2. 创建 base.html

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <link rel="stylesheet" href="/static/css/custom.css">
</head>
<body>
    <header class="site-header">
        <div class="container">
            <h1><a href="/">{{ site_title }}</a></h1>
            <nav>{{ nav }}</nav>
        </div>
    </header>
    
    <main class="site-main">
        <div class="container">
            {{ content }}
        </div>
    </main>
    
    <footer class="site-footer">
        <div class="container">
            <p>&copy; {{ year }} {{ site_title }}</p>
        </div>
    </footer>
</body>
</html>
```

## 小结

在本教程中，你学习了：

1. 如何切换内置主题
2. 如何添加自定义 CSS
3. 如何使用自定义模板
4. 模板系统的语法和可用变量

继续学习 [[高级教程：插件和扩展]]，探索更多高级功能。
