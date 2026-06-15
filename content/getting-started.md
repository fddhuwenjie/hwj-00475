---
title: "入门指南"
date: 2024-01-05
tags: [教程, 入门]
---

# 入门指南

欢迎使用 **SiteGen** 静态站点生成器！本指南将帮助你快速上手。

## 安装

SiteGen 使用纯 Python 编写，无需安装额外依赖。只需下载 `sitegen.py` 和 `sitegen/` 目录即可使用。

```bash
# 克隆或下载项目
# 确保你的 Python 版本 >= 3.7
python --version
```

## 目录结构

一个典型的 SiteGen 站点目录结构如下：

```
my-site/
├── index.md              # 首页
├── about.md              # 关于页面
├── posts/                # 文章目录
│   ├── post-1.md
│   └── post-2.md
├── static/               # 静态资源
│   └── css/
│       └── custom.css
└── _templates/           # 自定义模板（可选）
    └── base.html
```

## 基本命令

### 构建站点

```bash
python sitegen.py build
```

这会将当前目录下的所有 `.md` 文件编译为 HTML，输出到 `_site/` 目录。

### 预览站点

```bash
python sitegen.py serve
```

启动本地 HTTP 服务器，默认在 `http://localhost:8000` 预览站点，并自动监控文件变化。

### 清理输出

```bash
python sitegen.py clean
```

删除 `_site/` 目录。

### 创建新文章

```bash
python sitegen.py new "我的第一篇文章"
```

创建一个带有 front-matter 的新 Markdown 文件。

## Front-Matter

每篇文章可以在开头添加 YAML front-matter 来设置元数据：

```yaml
---
title: "文章标题"
date: 2024-01-01
tags: [标签1, 标签2]
draft: false
---
```

### 支持的字段

- **title**: 文章标题
- **date**: 发布日期
- **tags**: 标签列表
- **draft**: 是否为草稿（草稿默认不发布）

## 下一步

- 阅读 [[Markdown语法示例]] 了解支持的 Markdown 语法
- 查看 [[代码高亮演示]] 了解代码高亮效果
- 探索 教程/ 目录下的更多文章
