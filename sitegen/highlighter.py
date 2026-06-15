"""代码语法高亮"""

import re
from typing import Dict, List, Tuple


class SyntaxHighlighter:
    """简单的语法高亮器"""

    def __init__(self):
        self.languages = {
            'python': self._highlight_python,
            'javascript': self._highlight_javascript,
            'js': self._highlight_javascript,
            'html': self._highlight_html,
            'css': self._highlight_css,
            'json': self._highlight_json,
            'yaml': self._highlight_yaml,
            'yml': self._highlight_yaml,
            'bash': self._highlight_bash,
            'sh': self._highlight_bash,
            'sql': self._highlight_sql,
        }

    def highlight_code_blocks(self, html: str) -> str:
        """高亮HTML中的代码块"""
        pattern = r'<pre><code class="language-(\w+)">(.*?)</code></pre>'

        def replace_match(match):
            lang = match.group(1).lower()
            code = match.group(2)
            code = self._unescape_html(code)

            if lang in self.languages:
                highlighted = self.languages[lang](code)
            else:
                highlighted = self._escape_html(code)

            return f'<pre><code class="language-{lang}">{highlighted}</code></pre>'

        return re.sub(pattern, replace_match, html, flags=re.DOTALL)

    def _unescape_html(self, text: str) -> str:
        """反转义HTML"""
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        return text

    def _escape_html(self, text: str) -> str:
        """转义HTML"""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        return text

    def _wrap_span(self, text: str, class_name: str) -> str:
        """用span包裹文本"""
        return f'<span class="{class_name}">{text}</span>'

    def _highlight_python(self, code: str) -> str:
        """高亮Python代码"""
        keywords = [
            'def', 'class', 'if', 'elif', 'else', 'for', 'while', 'break', 'continue',
            'return', 'import', 'from', 'as', 'try', 'except', 'finally', 'with',
            'pass', 'lambda', 'yield', 'raise', 'global', 'nonlocal', 'assert',
            'del', 'in', 'is', 'not', 'and', 'or', 'True', 'False', 'None',
            'async', 'await', 'self'
        ]

        tokens = self._tokenize(code)
        result = []

        for token_type, token_value in tokens:
            if token_type == 'comment':
                result.append(self._wrap_span(self._escape_html(token_value), 'comment'))
            elif token_type == 'string':
                result.append(self._wrap_span(self._escape_html(token_value), 'string'))
            elif token_type == 'identifier' and token_value in keywords:
                result.append(self._wrap_span(self._escape_html(token_value), 'keyword'))
            elif token_type == 'number':
                result.append(self._wrap_span(self._escape_html(token_value), 'number'))
            elif token_type == 'function':
                result.append(self._wrap_span(self._escape_html(token_value), 'function'))
            elif token_type == 'lparen':
                result.append(self._wrap_span(self._escape_html(token_value), 'paren'))
            else:
                result.append(self._escape_html(token_value))

        return ''.join(result)

    def _tokenize(self, code: str) -> List[Tuple[str, str]]:
        """将代码分解为token"""
        tokens = []
        i = 0
        length = len(code)

        while i < length:
            if code[i] == '#':
                start = i
                while i < length and code[i] != '\n':
                    i += 1
                tokens.append(('comment', code[start:i]))
                continue

            if i + 2 < length and code[i:i+3] in ('"""', "'''"):
                quote_type = code[i:i+3]
                start = i
                i += 3
                while i + 2 < length and code[i:i+3] != quote_type:
                    i += 1
                if i + 2 < length:
                    i += 3
                tokens.append(('string', code[start:i]))
                continue

            if code[i] in ('"', "'"):
                quote = code[i]
                start = i
                i += 1
                while i < length and code[i] != quote:
                    if code[i] == '\\' and i + 1 < length:
                        i += 2
                    else:
                        i += 1
                if i < length:
                    i += 1
                tokens.append(('string', code[start:i]))
                continue

            if code[i].isdigit():
                start = i
                while i < length and (code[i].isdigit() or code[i] == '.'):
                    i += 1
                tokens.append(('number', code[start:i]))
                continue

            if code[i].isalpha() or code[i] == '_':
                start = i
                while i < length and (code[i].isalnum() or code[i] == '_'):
                    i += 1
                word = code[start:i]
                if i < length and code[i] == '(':
                    tokens.append(('function', word))
                else:
                    tokens.append(('identifier', word))
                continue

            if code[i] == '(':
                tokens.append(('lparen', '('))
                i += 1
                continue

            if code[i] in ' \t':
                start = i
                while i < length and code[i] in ' \t':
                    i += 1
                tokens.append(('whitespace', code[start:i]))
                continue

            if code[i] == '\n':
                tokens.append(('newline', '\n'))
                i += 1
                continue

            tokens.append(('other', code[i]))
            i += 1

        return tokens

    def _highlight_javascript(self, code: str) -> str:
        """高亮JavaScript代码"""
        keywords = [
            'var', 'let', 'const', 'function', 'if', 'else', 'for', 'while', 'do',
            'switch', 'case', 'break', 'continue', 'return', 'try', 'catch', 'finally',
            'throw', 'new', 'typeof', 'instanceof', 'in', 'of', 'delete', 'void',
            'this', 'class', 'extends', 'super', 'import', 'export', 'default', 'from',
            'async', 'await', 'yield', 'true', 'false', 'null', 'undefined', 'NaN',
            'Infinity'
        ]

        tokens = self._tokenize_js(code)
        result = []

        for token_type, token_value in tokens:
            if token_type == 'comment':
                result.append(self._wrap_span(self._escape_html(token_value), 'comment'))
            elif token_type == 'string':
                result.append(self._wrap_span(self._escape_html(token_value), 'string'))
            elif token_type == 'keyword' and token_value in keywords:
                result.append(self._wrap_span(self._escape_html(token_value), 'keyword'))
            elif token_type == 'number':
                result.append(self._wrap_span(self._escape_html(token_value), 'number'))
            else:
                result.append(self._escape_html(token_value))

        return ''.join(result)

    def _tokenize_js(self, code: str) -> List[Tuple[str, str]]:
        """JavaScript词法分析"""
        tokens = []
        i = 0
        length = len(code)

        while i < length:
            if i + 1 < length and code[i:i+2] == '//':
                start = i
                while i < length and code[i] != '\n':
                    i += 1
                tokens.append(('comment', code[start:i]))
                continue

            if i + 1 < length and code[i:i+2] == '/*':
                start = i
                i += 2
                while i + 1 < length and code[i:i+2] != '*/':
                    i += 1
                if i + 1 < length:
                    i += 2
                tokens.append(('comment', code[start:i]))
                continue

            if code[i] in ('"', "'", '`'):
                quote = code[i]
                start = i
                i += 1
                while i < length and code[i] != quote:
                    if code[i] == '\\' and i + 1 < length:
                        i += 2
                    else:
                        i += 1
                if i < length:
                    i += 1
                tokens.append(('string', code[start:i]))
                continue

            if code[i].isdigit():
                start = i
                while i < length and (code[i].isdigit() or code[i] == '.'):
                    i += 1
                tokens.append(('number', code[start:i]))
                continue

            if code[i].isalpha() or code[i] == '_' or code[i] == '$':
                start = i
                while i < length and (code[i].isalnum() or code[i] == '_' or code[i] == '$'):
                    i += 1
                word = code[start:i]
                keyword_list = ['var', 'let', 'const', 'function', 'if', 'else', 'for', 'while', 'return', 'class']
                token_type = 'keyword' if word in keyword_list else 'identifier'
                tokens.append((token_type, word))
                continue

            tokens.append(('other', code[i]))
            i += 1

        return tokens

    def _highlight_html(self, code: str) -> str:
        """高亮HTML代码"""
        code = self._escape_html(code)
        code = re.sub(r'&lt;!--.*?--&gt;', r'<span class="comment">\g<0></span>', code, flags=re.DOTALL)
        code = re.sub(r'(&lt;[/?]?[a-zA-Z][a-zA-Z0-9-]*)', r'<span class="tag">\1</span>', code)
        code = re.sub(r'\b([a-zA-Z-]+)=(&quot;[^&]*?&quot;)', r'<span class="attr">\1</span>=<span class="string">\2</span>', code)
        return code

    def _highlight_css(self, code: str) -> str:
        """高亮CSS代码"""
        code = self._escape_html(code)
        code = re.sub(r'(/\*.*?\*/)', r'<span class="comment">\1</span>', code, flags=re.DOTALL)
        code = re.sub(r'([.#]?[a-zA-Z_-][\w\s,.:#\[\]\(\)=>]*?)\{', r'<span class="selector">\1</span>{', code)
        code = re.sub(r'\b([a-zA-Z-]+)\s*:', r'<span class="property">\1</span>:', code)
        code = re.sub(r':\s*(#[0-9a-fA-F]{3,8})', r': <span class="string">\1</span>', code)
        code = re.sub(r':\s*(\d+px)', r': <span class="number">\1</span>', code)
        code = re.sub(r':\s*(\d+\.?\d*%)', r': <span class="number">\1</span>', code)
        return code

    def _highlight_json(self, code: str) -> str:
        """高亮JSON代码"""
        code = self._escape_html(code)
        code = re.sub(r'(&quot;[^&]*?&quot;)\s*:', r'<span class="key">\1</span>:', code)
        code = re.sub(r':\s*(&quot;[^&]*?&quot;)', r': <span class="string">\1</span>', code)
        code = re.sub(r':\s*(\d+\.?\d*)', r': <span class="number">\1</span>', code)
        code = re.sub(r':\s*(true|false|null)', r': <span class="keyword">\1</span>', code)
        return code

    def _highlight_yaml(self, code: str) -> str:
        """高亮YAML代码"""
        lines = code.split('\n')
        result_lines = []

        for line in lines:
            original_line = line
            line = self._escape_html(line)

            if '#' in line:
                hash_pos = line.find('#')
                comment_part = line[hash_pos:]
                line = line[:hash_pos] + '<span class="comment">' + comment_part + '</span>'

            line = re.sub(r'^(\s*)([a-zA-Z_][a-zA-Z0-9_-]*)\s*:', r'\1<span class="key">\2</span>:', line)

            line = re.sub(r':\s*(&quot;[^&]*?&quot;)', r': <span class="string">\1</span>', line)
            line = re.sub(r":\s*('[^']*')", r": <span class='string'>\1</span>", line)

            line = re.sub(r':\s*(true|false|yes|no)\b', r': <span class="keyword">\1</span>', line, flags=re.IGNORECASE)

            line = re.sub(r':\s*(\d+\.?\d*)', r': <span class="number">\1</span>', line)

            result_lines.append(line)

        return '\n'.join(result_lines)

    def _highlight_bash(self, code: str) -> str:
        """高亮Bash代码"""
        keywords = [
            'if', 'then', 'else', 'elif', 'fi', 'for', 'while', 'do', 'done',
            'case', 'esac', 'function', 'return', 'exit', 'echo', 'export',
            'source'
        ]

        lines = code.split('\n')
        result_lines = []

        for line in lines:
            result_parts = []
            i = 0
            length = len(line)

            while i < length:
                if line[i] == '#':
                    comment = line[i:]
                    result_parts.append(f'<span class="comment">{self._escape_html(comment)}</span>')
                    break

                if line[i] in ('"', "'"):
                    quote = line[i]
                    start = i
                    i += 1
                    while i < length and line[i] != quote:
                        if line[i] == '\\' and i + 1 < length:
                            i += 2
                        else:
                            i += 1
                    if i < length:
                        i += 1
                    result_parts.append(f'<span class="string">{self._escape_html(line[start:i])}</span>')
                    continue

                if line[i] == '$':
                    start = i
                    i += 1
                    if i < length and line[i] == '{':
                        i += 1
                        while i < length and line[i] != '}':
                            i += 1
                        if i < length:
                            i += 1
                    else:
                        while i < length and (line[i].isalnum() or line[i] == '_'):
                            i += 1
                    result_parts.append(f'<span class="variable">{self._escape_html(line[start:i])}</span>')
                    continue

                if line[i].isalpha() or line[i] == '_':
                    start = i
                    while i < length and (line[i].isalnum() or line[i] == '_' or line[i] == '-'):
                        i += 1
                    word = line[start:i]
                    if word in keywords:
                        result_parts.append(f'<span class="keyword">{self._escape_html(word)}</span>')
                    else:
                        result_parts.append(self._escape_html(word))
                    continue

                result_parts.append(self._escape_html(line[i]))
                i += 1

            result_lines.append(''.join(result_parts))

        return '\n'.join(result_lines)

    def _highlight_sql(self, code: str) -> str:
        """高亮SQL代码"""
        keywords = [
            'SELECT', 'FROM', 'WHERE', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET',
            'DELETE', 'CREATE', 'TABLE', 'DROP', 'ALTER', 'ADD', 'PRIMARY', 'KEY',
            'FOREIGN', 'REFERENCES', 'INDEX', 'JOIN', 'LEFT', 'RIGHT', 'INNER',
            'OUTER', 'ON', 'GROUP', 'BY', 'ORDER', 'HAVING', 'LIMIT', 'OFFSET',
            'AS', 'AND', 'OR', 'NOT', 'IN', 'LIKE', 'BETWEEN', 'IS', 'NULL',
            'DISTINCT', 'UNION', 'ALL', 'EXISTS', 'CASE', 'WHEN', 'THEN', 'ELSE',
            'END', 'ASC', 'DESC', 'INT', 'VARCHAR', 'TEXT', 'DATE', 'DATETIME',
            'BOOLEAN', 'FLOAT', 'DECIMAL'
        ]

        code = self._escape_html(code)

        for kw in keywords:
            pattern = re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE)
            code = pattern.sub(f'<span class="keyword">{kw}</span>', code)

        code = re.sub(r"'[^']*'", r'<span class="string">\g<0></span>', code)
        code = re.sub(r'"[^"]*"', r'<span class="string">\g<0></span>', code)
        code = re.sub(r'\b\d+\.?\d*\b', r'<span class="number">\g<0></span>', code)
        code = re.sub(r'--.*$', r'<span class="comment">\g<0></span>', code, flags=re.MULTILINE)

        return code

    def _highlight_generic(self, code: str) -> str:
        """通用高亮"""
        return self._escape_html(code)
