---
title: "Markdown语法示例"
date: 2024-01-10
tags: [教程, Markdown, 语法]
---

# Markdown 语法示例

本文档展示 SiteGen 支持的所有 Markdown 语法。

## 标题

# 一级标题
## 二级标题
### 三级标题
#### 四级标题
##### 五级标题
###### 六级标题

## 文本格式

这是**粗体文本**，这是*斜体文本*，这是`行内代码`。

也可以使用 __粗体__ 和 _斜体_。

## 段落

这是第一个段落。它包含
多行文本，但会被合并成
一个段落。

这是第二个段落。段落之间用空行分隔。

## 列表

### 无序列表

- 项目一
- 项目二
  - 子项目 A
  - 子项目 B
- 项目三

### 有序列表

1. 第一步
2. 第二步
   1. 子步骤 2.1
   2. 子步骤 2.2
3. 第三步

## 引用块

> 这是一个引用块。
> 它可以包含多行文本。
>
> > 也可以嵌套引用。

## 代码块

### 普通代码块

```
这是一段普通代码
没有语法高亮
```

### Python 代码

```python
def hello_world(name: str) -> str:
    """问候函数"""
    message = f"Hello, {name}!"
    print(message)
    return message

# 调用函数
result = hello_world("World")
print(result)
```

### JavaScript 代码

```javascript
function fibonacci(n) {
    if (n <= 1) return n;
    return fibonacci(n - 1) + fibonacci(n - 2);
}

// 计算前10个斐波那契数
for (let i = 0; i < 10; i++) {
    console.log(`F(${i}) = ${fibonacci(i)}`);
}
```

### HTML 代码

```html
<!DOCTYPE html>
<html>
<head>
    <title>示例页面</title>
</head>
<body>
    <h1>Hello World</h1>
    <p>这是一个示例页面。</p>
</body>
</html>
```

## 链接和图片

### 链接

这是一个 [普通链接](https://example.com)。

这是一个 [[入门指南]] 站内链接。

### 图片

![示例图片](https://via.placeholder.com/400x200)

## 表格

| 功能 | 描述 | 状态 |
|------|------|------|
| Markdown解析 | 手工实现的解析器 | ✅ 完成 |
| 语法高亮 | 支持多种语言 | ✅ 完成 |
| 主题切换 | 三种内置主题 | ✅ 完成 |
| RSS订阅 | 自动生成feed | ✅ 完成 |
| 评论系统 | 第三方集成 | 🚧 开发中 |

### 对齐方式

| 左对齐 | 居中 | 右对齐 |
|:-------|:----:|-------:|
| 内容1 | 内容2 | 内容3 |
| 较长的内容 | 中等 | 短 |

## 水平线

---

上面是一条水平线。

---

## 更多功能

SiteGen 还支持以下增强功能：

1. **Front-matter**: YAML 头部元数据
2. **自动目录**: 根据标题层级生成 TOC
3. **站内链接**: `[[页面名称]]` 格式
4. **标签系统**: 按 tag 分类文章
5. **代码高亮**: 为代码块添加语法高亮

更多信息请参考 [[入门指南]] 和 [[代码高亮演示]]。
