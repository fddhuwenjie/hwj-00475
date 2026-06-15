"""模板系统 - 支持变量替换、条件判断和循环"""

import os
import re
from typing import Dict, Any, Optional, List


class TemplateEngine:
    """简单的模板引擎"""

    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = template_dir
        self.templates: Dict[str, str] = {}

    def render(self, template_name: str, context: Dict[str, Any]) -> str:
        """渲染模板"""
        template = self._get_template(template_name)
        return self._render_string(template, context)

    def render_string(self, template_str: str, context: Dict[str, Any]) -> str:
        """从字符串渲染模板"""
        return self._render_string(template_str, context)

    def _get_template(self, template_name: str) -> str:
        """获取模板内容"""
        if template_name in self.templates:
            return self.templates[template_name]

        if self.template_dir:
            template_path = os.path.join(self.template_dir, template_name)
            if os.path.exists(template_path):
                with open(template_path, 'r', encoding='utf-8') as f:
                    template = f.read()
                self.templates[template_name] = template
                return template

        template = self._get_default_template(template_name)
        self.templates[template_name] = template
        return template

    def _get_default_template(self, template_name: str) -> str:
        """获取内置默认模板"""
        templates = {
            'base.html': DEFAULT_BASE_TEMPLATE,
            'page.html': DEFAULT_PAGE_TEMPLATE,
            'tag.html': DEFAULT_TAG_TEMPLATE,
            'tags.html': DEFAULT_TAGS_TEMPLATE,
        }
        return templates.get(template_name, '')

    def _render_string(self, template: str, context: Dict[str, Any]) -> str:
        """渲染模板字符串"""
        template = self._process_includes(template, context)
        template = self._process_loops(template, context)
        template = self._process_conditionals(template, context)
        template = self._process_variables(template, context)
        return template

    def _process_includes(self, template: str, context: Dict[str, Any]) -> str:
        """处理 {% include 'filename' %} 指令"""
        pattern = r"{%\s*include\s+['\"]([^'\"]+)['\"]\s*%}"

        def replace_include(match):
            filename = match.group(1)
            included_template = self._get_template(filename)
            return self._render_string(included_template, context)

        while re.search(pattern, template):
            template = re.sub(pattern, replace_include, template)

        return template

    def _process_loops(self, template: str, context: Dict[str, Any]) -> str:
        """处理 {% for item in items %} ... {% endfor %} 循环（支持嵌套）"""
        return self._process_for_tags(template, context)

    def _process_for_tags(self, template: str, context: Dict[str, Any]) -> str:
        """处理for标签，支持嵌套"""
        result_parts = []
        i = 0
        length = len(template)

        while i < length:
            for_match = re.match(r'\{%\s*for\s+(\w+)\s+in\s+(\w+)\s*%\}', template[i:])
            if for_match:
                item_name = for_match.group(1)
                list_name = for_match.group(2)
                i += for_match.end()

                body, i = self._find_matching_endfor(template, i)

                items = self._get_nested_value(context, list_name, [])

                if not isinstance(items, list):
                    items = []

                loop_results = []
                for idx, item in enumerate(items):
                    loop_context = dict(context)
                    loop_context[item_name] = item
                    loop_context['loop'] = {
                        'index': idx + 1,
                        'index0': idx,
                        'first': idx == 0,
                        'last': idx == len(items) - 1,
                        'length': len(items)
                    }
                    rendered_body = self._render_string(body, loop_context)
                    loop_results.append(rendered_body)

                result_parts.append(''.join(loop_results))
            else:
                if_match = re.match(r'\{%\s*if\s+(.+?)\s*%\}', template[i:])
                if if_match:
                    condition = if_match.group(1).strip()
                    i += if_match.end()

                    true_body, false_body, i = self._find_matching_endif(template, i)

                    if self._evaluate_condition(condition, context):
                        rendered = self._render_string(true_body, context)
                    else:
                        rendered = self._render_string(false_body, context) if false_body else ''

                    result_parts.append(rendered)
                else:
                    result_parts.append(template[i])
                    i += 1

        return ''.join(result_parts)

    def _find_matching_endfor(self, template: str, start: int) -> Tuple[str, int]:
        """找到匹配的endfor标签，处理嵌套"""
        depth = 1
        i = start
        length = len(template)

        while i < length and depth > 0:
            for_match = re.match(r'\{%\s*for\s+\w+\s+in\s+\w+\s*%\}', template[i:])
            if for_match:
                depth += 1
                i += for_match.end()
                continue

            endfor_match = re.match(r'\{%\s*endfor\s*%\}', template[i:])
            if endfor_match:
                depth -= 1
                if depth == 0:
                    return template[start:i], i + endfor_match.end()
                i += endfor_match.end()
                continue

            i += 1

        return template[start:i], i

    def _find_matching_endif(self, template: str, start: int) -> Tuple[str, str, int]:
        """找到匹配的endif标签，处理嵌套和else"""
        depth = 1
        i = start
        length = len(template)
        else_pos = -1

        while i < length and depth > 0:
            if_match = re.match(r'\{%\s*if\s+.+?\s*%\}', template[i:])
            if if_match:
                depth += 1
                i += if_match.end()
                continue

            if depth == 1:
                else_match = re.match(r'\{%\s*else\s*%\}', template[i:])
                if else_match:
                    else_pos = i
                    i += else_match.end()
                    continue

            endif_match = re.match(r'\{%\s*endif\s*%\}', template[i:])
            if endif_match:
                depth -= 1
                if depth == 0:
                    if else_pos >= 0:
                        true_body = template[start:else_pos]
                        false_body = template[else_pos + len('{% else %}'):i]
                        return true_body, false_body, i + endif_match.end()
                    else:
                        return template[start:i], '', i + endif_match.end()
                i += endif_match.end()
                continue

            i += 1

        if else_pos >= 0:
            return template[start:else_pos], template[else_pos + len('{% else %}'):i], i
        else:
            return template[start:i], '', i

    def _process_conditionals(self, template: str, context: Dict[str, Any]) -> str:
        """处理条件判断（已在_process_for_tags中处理）"""
        return template

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """评估条件表达式"""
        condition = condition.strip()

        if condition.startswith('not '):
            return not self._evaluate_condition(condition[4:], context)

        if ' and ' in condition:
            parts = condition.split(' and ', 1)
            return self._evaluate_condition(parts[0], context) and self._evaluate_condition(parts[1], context)

        if ' or ' in condition:
            parts = condition.split(' or ', 1)
            return self._evaluate_condition(parts[0], context) or self._evaluate_condition(parts[1], context)

        if ' == ' in condition:
            var, value = condition.split(' == ', 1)
            var_value = self._get_nested_value(context, var.strip())
            value = value.strip().strip("'").strip('"')
            return str(var_value) == value

        if ' != ' in condition:
            var, value = condition.split(' != ', 1)
            var_value = self._get_nested_value(context, var.strip())
            value = value.strip().strip("'").strip('"')
            return str(var_value) != value

        value = self._get_nested_value(context, condition)
        return bool(value)

    def _process_variables(self, template: str, context: Dict[str, Any]) -> str:
        """处理 {{ variable }} 变量替换"""
        pattern = r"\{\{\s*([\w\.\-]+)\s*\}\}"

        def replace_var(match):
            var_name = match.group(1)
            value = self._get_nested_value(context, var_name, '')
            return str(value)

        return re.sub(pattern, replace_var, template)

    def _get_nested_value(self, context: Dict[str, Any], key: str, default: Any = '') -> Any:
        """获取嵌套的值，支持点语法"""
        keys = key.split('.')
        value = context

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            elif hasattr(value, k):
                value = getattr(value, k, default)
            else:
                return default

        return value if value is not None else default


DEFAULT_BASE_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    {% if feed_url %}
    <link rel="alternate" type="application/rss+xml" title="RSS" href="{{ feed_url }}">
    {% endif %}
</head>
<body>
    <header class="site-header">
        <div class="container">
            <h1 class="site-title"><a href="/">{{ site_title }}</a></h1>
            <nav class="site-nav">
                {{ nav }}
            </nav>
        </div>
    </header>

    <main class="site-main">
        <div class="container">
            {% if has_breadcrumb %}
            <nav class="breadcrumb">
                {{ breadcrumb }}
            </nav>
            {% endif %}

            <div class="content-wrapper">
                {% if has_sidebar %}
                <aside class="sidebar">
                    {% if toc %}
                    <div class="sidebar-widget">
                        {{ toc }}
                    </div>
                    {% endif %}
                </aside>
                {% endif %}

                <article class="content">
                    {{ content }}
                </article>
            </div>
        </div>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>&copy; {{ year }} {{ site_title }}. Powered by SiteGen.</p>
        </div>
    </footer>
</body>
</html>
"""

DEFAULT_PAGE_TEMPLATE = """{% extends 'base.html' %}
"""

DEFAULT_TAG_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>标签: {{ tag }} - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <header class="site-header">
        <div class="container">
            <h1 class="site-title"><a href="/">{{ site_title }}</a></h1>
            <nav class="site-nav">
                {{ nav }}
            </nav>
        </div>
    </header>

    <main class="site-main">
        <div class="container">
            <nav class="breadcrumb">
                <a href="/">首页</a> / <a href="/tags/">标签</a> / {{ tag }}
            </nav>

            <article class="content">
                <h1>标签: {{ tag }}</h1>
                <ul class="post-list">
                    {% for page in pages %}
                    <li>
                        <a href="{{ page.url }}">{{ page.title }}</a>
                        {% if page.date %}
                        <span class="date">{{ page.date }}</span>
                        {% endif %}
                    </li>
                    {% endfor %}
                </ul>
            </article>
        </div>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>&copy; {{ year }} {{ site_title }}. Powered by SiteGen.</p>
        </div>
    </footer>
</body>
</html>
"""

DEFAULT_TAGS_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>标签 - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <header class="site-header">
        <div class="container">
            <h1 class="site-title"><a href="/">{{ site_title }}</a></h1>
            <nav class="site-nav">
                {{ nav }}
            </nav>
        </div>
    </header>

    <main class="site-main">
        <div class="container">
            <nav class="breadcrumb">
                <a href="/">首页</a> / 标签
            </nav>

            <article class="content">
                <h1>所有标签</h1>
                <div class="tag-cloud">
                    {% for tag in tags %}
                    <a href="/tags/{{ tag.name }}/" class="tag">{{ tag.name }} ({{ tag.count }})</a>
                    {% endfor %}
                </div>
            </article>
        </div>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>&copy; {{ year }} {{ site_title }}. Powered by SiteGen.</p>
        </div>
    </footer>
</body>
</html>
"""
