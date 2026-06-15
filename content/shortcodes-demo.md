---
title: "短代码演示"
date: 2024-06-15
tags: [演示, 短代码, 教程]
lang: zh
---

# 短代码系统演示

本页面展示 SiteGen 内置短代码的使用方法。

## Alert 提示框

{{% alert type="info" %}}
这是一条 **信息提示**，用于展示一般性的信息内容。
{{% /alert %}}

{{% alert type="warning" %}}
这是一条 **警告提示**，用于提醒用户需要注意的事项。
{{% /alert %}}

{{% alert type="danger" %}}
这是一条 **危险提示**，用于警示重要的错误或风险内容。
{{% /alert %}}

## Collapse 折叠内容

{{% collapse title="点击展开查看更多内容" %}}
这里是被折叠起来的内容，可以放置详细说明、代码示例、FAQ 等。

- 支持嵌套列表
- 支持 **Markdown** 语法
- 支持 `行内代码`
{{% /collapse %}}

## Tabs 标签页

{{% tabs %}}
{{% tab name="Python" %}}
```python
def hello():
    print("Hello, World!")
```
{{% /tab %}}
{{% tab name="JavaScript" %}}
```javascript
function hello() {
    console.log("Hello, World!");
}
```
{{% /tab %}}
{{% tab name="Go" %}}
```go
package main

import "fmt"

func main() {
    fmt.Println("Hello, World!")
}
```
{{% /tab %}}
{{% /tabs %}}

## YouTube 视频嵌入

{{% youtube id="dQw4w9WgXcQ" /%}}

## Figure 带标题图片

{{% figure src="https://picsum.photos/800/400" caption="示例图片：随机风景照片" alt="风景示例" /%}}
