"""自动生成目录(TOC)"""

from typing import List, Dict, Any


def generate_toc(headings: List[Dict[str, Any]], max_level: int = 3) -> str:
    """根据标题列表生成目录HTML"""
    if not headings:
        return ''

    filtered_headings = [h for h in headings if h['level'] <= max_level]

    if not filtered_headings:
        return ''

    html_parts = ['<nav class="toc">', '<h3>目录</h3>']

    current_level = 1
    html_parts.append('<ul>')

    for heading in filtered_headings:
        level = heading['level']
        text = heading['text']
        heading_id = heading['id']

        if level > current_level:
            for _ in range(level - current_level):
                html_parts.append('<li><ul>')
        elif level < current_level:
            for _ in range(current_level - level):
                html_parts.append('</ul></li>')

        html_parts.append(f'<li><a href="#{heading_id}">{text}</a></li>')
        current_level = level

    while current_level > 1:
        html_parts.append('</ul></li>')
        current_level -= 1

    html_parts.append('</ul>')
    html_parts.append('</nav>')

    return '\n'.join(html_parts)
