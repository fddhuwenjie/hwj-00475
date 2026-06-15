"""手工实现的Markdown解析器"""

import re
from typing import List, Tuple, Dict, Any


class MarkdownParser:
    """Markdown到HTML的转换器"""

    def __init__(self):
        self.headings = []

    def parse(self, markdown_text: str) -> Tuple[str, List[Dict[str, Any]]]:
        """解析Markdown文本，返回HTML和标题列表"""
        self.headings = []
        lines = markdown_text.split('\n')
        html_parts = []
        i = 0
        in_code_block = False
        code_lang = ''
        code_lines = []
        in_table = False
        table_lines = []

        while i < len(lines):
            line = lines[i]

            if line.strip().startswith('```'):
                if not in_code_block:
                    in_code_block = True
                    code_lang = line.strip()[3:].strip()
                    code_lines = []
                    i += 1
                    continue
                else:
                    code_html = self._render_code_block(code_lang, code_lines)
                    html_parts.append(code_html)
                    in_code_block = False
                    code_lang = ''
                    code_lines = []
                    i += 1
                    continue

            if in_code_block:
                code_lines.append(line)
                i += 1
                continue

            if re.match(r'^\|.*\|$', line) and not in_table:
                in_table = True
                table_lines = [line]
                i += 1
                continue
            elif in_table and re.match(r'^\|.*\|$', line):
                table_lines.append(line)
                i += 1
                continue
            elif in_table:
                table_html = self._render_table(table_lines)
                html_parts.append(table_html)
                in_table = False
                table_lines = []

            if re.match(r'^#{1,6}\s+', line):
                level = len(line) - len(line.lstrip('#'))
                text = line.lstrip('#').strip()
                heading_id = self._slugify(text)
                self.headings.append({'level': level, 'text': text, 'id': heading_id})
                html_parts.append(f'<h{level} id="{heading_id}">{self._parse_inline(text)}</h{level}>')
                i += 1
                continue

            if re.match(r'^---+$', line.strip()):
                html_parts.append('<hr>')
                i += 1
                continue

            if line.strip().startswith('> '):
                quote_lines = []
                while i < len(lines) and lines[i].strip().startswith('> '):
                    quote_lines.append(lines[i].strip()[2:])
                    i += 1
                quote_text = '\n'.join(quote_lines)
                quote_html = self.parse(quote_text)[0]
                html_parts.append(f'<blockquote>{quote_html}</blockquote>')
                continue

            if re.match(r'^[\s]*[-*+]\s+', line) or re.match(r'^[\s]*\d+\.\s+', line):
                list_html, i = self._parse_list(lines, i)
                html_parts.append(list_html)
                continue

            if line.strip() == '':
                if html_parts and not html_parts[-1].endswith('</p>'):
                    pass
                i += 1
                continue

            para_lines = []
            while i < len(lines) and lines[i].strip() != '' and not self._is_block_start(lines[i]):
                para_lines.append(lines[i])
                i += 1
            if para_lines:
                para_text = ' '.join(para_lines)
                html_parts.append(f'<p>{self._parse_inline(para_text)}</p>')

        if in_table and table_lines:
            table_html = self._render_table(table_lines)
            html_parts.append(table_html)

        return '\n'.join(html_parts), self.headings

    def _is_block_start(self, line: str) -> bool:
        """检查是否是块级元素的开始"""
        if re.match(r'^#{1,6}\s+', line):
            return True
        if line.strip().startswith('```'):
            return True
        if re.match(r'^---+$', line.strip()):
            return True
        if line.strip().startswith('> '):
            return True
        if re.match(r'^[\s]*[-*+]\s+', line):
            return True
        if re.match(r'^[\s]*\d+\.\s+', line):
            return True
        if re.match(r'^\|.*\|$', line):
            return True
        return False

    def _parse_inline(self, text: str) -> str:
        """解析行内元素"""
        text = self._parse_images(text)
        text = self._parse_links(text)
        text = self._parse_inline_code(text)
        text = self._parse_bold(text)
        text = self._parse_italic(text)
        return text

    def _parse_bold(self, text: str) -> str:
        """解析粗体 **text** 或 __text__"""
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'__(.+?)__', r'<strong>\1</strong>', text)
        return text

    def _parse_italic(self, text: str) -> str:
        """解析斜体 *text* 或 _text_"""
        text = re.sub(r'(?<!\*)\*([^\*]+?)\*(?!\*)', r'<em>\1</em>', text)
        text = re.sub(r'(?<!_)_([^_]+?)_(?!_)', r'<em>\1</em>', text)
        return text

    def _parse_inline_code(self, text: str) -> str:
        """解析行内代码 `code`"""
        return re.sub(r'`([^`]+?)`', r'<code>\1</code>', text)

    def _parse_links(self, text: str) -> str:
        """解析链接 [text](url)"""
        return re.sub(r'\[([^\]]+?)\]\(([^)]+?)\)', r'<a href="\2">\1</a>', text)

    def _parse_images(self, text: str) -> str:
        """解析图片 ![alt](src)"""
        return re.sub(r'!\[([^\]]*?)\]\(([^)]+?)\)', r'<img src="\2" alt="\1">', text)

    def _parse_list(self, lines: List[str], start: int) -> Tuple[str, int]:
        """解析列表"""
        is_ordered = bool(re.match(r'^[\s]*\d+\.\s+', lines[start]))
        list_tag = 'ol' if is_ordered else 'ul'
        items = []
        i = start
        base_indent = len(lines[i]) - len(lines[i].lstrip())

        while i < len(lines):
            line = lines[i]
            if line.strip() == '':
                i += 1
                continue

            current_indent = len(line) - len(line.lstrip())

            if is_ordered:
                match = re.match(r'^(\s*)(\d+)\.\s+(.+)$', line)
            else:
                match = re.match(r'^(\s*)[-*+]\s+(.+)$', line)

            if not match:
                break

            if current_indent < base_indent:
                break

            if current_indent > base_indent:
                sub_html, i = self._parse_list(lines, i)
                items[-1] = items[-1].rstrip('</li>') + sub_html + '</li>'
                continue

            item_text = match.group(2) if not is_ordered else match.group(3)
            items.append(f'<li>{self._parse_inline(item_text)}')

            i += 1

            while i < len(lines):
                next_line = lines[i]
                if next_line.strip() == '':
                    break
                next_indent = len(next_line) - len(next_line.lstrip())
                if next_indent > base_indent:
                    if is_ordered and re.match(r'^\s*\d+\.\s+', next_line):
                        break
                    if not is_ordered and re.match(r'^\s*[-*+]\s+', next_line):
                        break
                    items[-1] += ' ' + self._parse_inline(next_line.strip())
                    i += 1
                else:
                    break

            items[-1] += '</li>'

        return f'<{list_tag}>\n' + '\n'.join(items) + f'\n</{list_tag}>', i

    def _render_code_block(self, lang: str, lines: List[str]) -> str:
        """渲染代码块"""
        code = '\n'.join(lines)
        lang_class = f' class="language-{lang}"' if lang else ''
        return f'<pre><code{lang_class}>{self._escape_html(code)}</code></pre>'

    def _render_table(self, lines: List[str]) -> str:
        """渲染表格"""
        if len(lines) < 2:
            return ''

        header_cells = self._split_table_row(lines[0])
        separator = lines[1]

        if not re.match(r'^[\|:\-\s]+$', separator):
            return ''

        alignments = self._parse_table_alignment(separator)

        header_html = '<thead><tr>'
        for idx, cell in enumerate(header_cells):
            align = alignments[idx] if idx < len(alignments) else ''
            align_attr = f' style="text-align:{align}"' if align else ''
            header_html += f'<th{align_attr}>{self._parse_inline(cell.strip())}</th>'
        header_html += '</tr></thead>'

        body_html = '<tbody>'
        for line in lines[2:]:
            if line.strip() == '':
                continue
            cells = self._split_table_row(line)
            body_html += '<tr>'
            for idx, cell in enumerate(cells):
                align = alignments[idx] if idx < len(alignments) else ''
                align_attr = f' style="text-align:{align}"' if align else ''
                body_html += f'<td{align_attr}>{self._parse_inline(cell.strip())}</td>'
            body_html += '</tr>'
        body_html += '</tbody>'

        return f'<table>{header_html}{body_html}</table>'

    def _split_table_row(self, line: str) -> List[str]:
        """分割表格行"""
        line = line.strip()
        if line.startswith('|'):
            line = line[1:]
        if line.endswith('|'):
            line = line[:-1]
        return line.split('|')

    def _parse_table_alignment(self, separator: str) -> List[str]:
        """解析表格对齐方式"""
        cells = self._split_table_row(separator)
        alignments = []
        for cell in cells:
            cell = cell.strip()
            if cell.startswith(':') and cell.endswith(':'):
                alignments.append('center')
            elif cell.endswith(':'):
                alignments.append('right')
            elif cell.startswith(':'):
                alignments.append('left')
            else:
                alignments.append('')
        return alignments

    def _escape_html(self, text: str) -> str:
        """转义HTML特殊字符"""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        return text

    def _slugify(self, text: str) -> str:
        """生成URL友好的slug"""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[\s_-]+', '-', text)
        return text.strip('-')
