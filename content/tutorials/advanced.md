---
title: "高级教程：插件和扩展"
date: 2024-01-20
tags: [教程, 高级, 插件]
draft: true
---

# 高级教程：插件和扩展

> 注意：本文是草稿，尚未发布。

在本高级教程中，我们将探索 SiteGen 的扩展能力，学习如何通过插件来增强功能。

## 目录

1. [插件系统概述](#插件系统概述)
2. [创建你的第一个插件](#创建你的第一个插件)
3. [常用插件开发](#常用插件开发)
4. [发布和分享插件](#发布和分享插件)

## 插件系统概述

SiteGen 的插件系统基于 Python 的模块机制，允许你在构建过程的各个阶段插入自定义逻辑。

### 插件类型

| 类型 | 描述 | 触发时机 |
|------|------|----------|
| 前置插件 | 在构建开始前执行 | 读取文件前 |
| 解析插件 | 在 Markdown 解析时执行 | 解析过程中 |
| 后置插件 | 在页面渲染后执行 | 生成 HTML 后 |
| 构建插件 | 在整个构建完成后执行 | 所有页面生成后 |

### 插件接口

每个插件需要实现以下接口：

```python
class MyPlugin:
    name = "my-plugin"
    version = "1.0.0"
    
    def before_build(self, site):
        """构建前执行"""
        pass
    
    def after_parse(self, page, content):
        """解析后执行"""
        return content
    
    def after_render(self, page, html):
        """渲染后执行"""
        return html
    
    def after_build(self, site):
        """构建后执行"""
        pass
```

## 创建你的第一个插件

让我们创建一个简单的插件，在每篇文章末尾添加版权声明。

### 步骤 1：创建插件目录

```bash
mkdir -p _plugins
```

### 步骤 2：编写插件

创建 `_plugins/copyright.py`：

```python
class CopyrightPlugin:
    name = "copyright"
    version = "1.0.0"
    
    def __init__(self, author="Anonymous"):
        self.author = author
    
    def after_render(self, page, html):
        """在页面内容末尾添加版权声明"""
        copyright_html = f"""
        <div class="copyright-notice">
            <p>本文作者：{self.author}</p>
            <p>未经许可，禁止转载</p>
        </div>
        """
        
        # 在 </article> 前插入版权声明
        html = html.replace('</article>', copyright_html + '</article>')
        return html
    
    def after_build(self, site):
        """构建完成后输出统计"""
        print(f"[Copyright Plugin] 已为 {len(site.pages)} 篇文章添加版权声明")

# 导出插件
def setup():
    return CopyrightPlugin(author="你的名字")
```

### 步骤 3：启用插件

在 `sitegen.config` 中添加：

```
plugins=copyright,another-plugin
```

## 常用插件开发

### 1. 阅读时间估算插件

```python
import re

class ReadingTimePlugin:
    name = "reading-time"
    version = "1.0.0"
    words_per_minute = 200
    
    def after_parse(self, page, content):
        # 计算中文字数
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
        
        # 计算英文单词数
        english_words = len(re.findall(r'[a-zA-Z]+', content))
        
        # 估算阅读时间
        total_words = chinese_chars + english_words
        minutes = max(1, round(total_words / self.words_per_minute))
        
        # 添加到页面元数据
        page.metadata['reading_time'] = minutes
        page.metadata['word_count'] = total_words
        
        return content
```

### 2. 图片懒加载插件

```python
import re

class LazyImagePlugin:
    name = "lazy-images"
    version = "1.0.0"
    
    def after_render(self, page, html):
        """为图片添加懒加载属性"""
        # 给 img 标签添加 loading="lazy"
        html = re.sub(
            r'<img ',
            '<img loading="lazy" ',
            html
        )
        return html
```

### 3. 相关文章推荐插件

```python
import random
from collections import Counter

class RelatedPostsPlugin:
    name = "related-posts"
    version = "1.0.0"
    max_related = 3
    
    def after_build(self, site):
        """为每篇文章生成相关文章列表"""
        for page in site.pages:
            if not page.tags:
                continue
            
            related = []
            for other in site.pages:
                if other.url == page.url:
                    continue
                
                # 计算标签重叠数
                common_tags = set(page.tags) & set(other.tags)
                if common_tags:
                    related.append((len(common_tags), other))
            
            # 按相关度排序
            related.sort(key=lambda x: x[0], reverse=True)
            
            # 取前 N 篇
            page.related_posts = [p for _, p in related[:self.max_related]]
```

## 发布和分享插件

### 插件最佳实践

1. **命名规范**: 使用小写字母和连字符
2. **版本管理**: 遵循语义化版本
3. **文档完善**: 提供 README 和使用示例
4. **配置灵活**: 支持通过 config 配置参数

### 插件清单文件

在插件目录中添加 `plugin.json`：

```json
{
    "name": "my-plugin",
    "version": "1.0.0",
    "description": "一个示例插件",
    "author": "Your Name",
    "requires": ["sitegen>=1.0.0"],
    "entry": "main.py:setup"
}
```

## 性能优化技巧

开发插件时请注意性能：

1. **避免重复计算**: 缓存计算结果
2. **懒加载**: 需要时才加载资源
3. **批量处理**: 尽量批量处理数据
4. **异步操作**: 耗时操作考虑异步

## 小结

在本教程中，你学习了：

1. SiteGen 的插件系统架构
2. 如何创建和启用插件
3. 几种常用插件的实现方法
4. 插件发布和优化建议

现在，你可以开始创建自己的插件了！

---

**上一篇**: [[进阶教程：自定义主题和模板]]
**返回**: [[教程]]
