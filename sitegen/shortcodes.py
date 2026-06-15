"""自定义短代码系统"""

import os
import re
from typing import Dict, Any, Optional, List, Tuple, Callable
from dataclasses import dataclass


@dataclass
class ShortcodeMatch:
    name: str
    params: Dict[str, str]
    content: str
    start: int
    end: int


class ShortcodeProcessor:
    """短代码处理器"""

    def __init__(self, shortcodes_dir: Optional[str] = None, markdown_parser=None):
        self.shortcodes_dir = shortcodes_dir
        self.markdown_parser = markdown_parser
        self.builtin_shortcodes = {
            'alert': self._render_alert,
            'tabs': self._render_tabs,
            'collapse': self._render_collapse,
            'youtube': self._render_youtube,
            'figure': self._render_figure,
        }
        self.custom_shortcodes: Dict[str, str] = {}
        if shortcodes_dir and os.path.exists(shortcodes_dir):
            self._load_custom_shortcodes()

    def set_markdown_parser(self, parser):
        """设置Markdown解析器供嵌套内容使用"""
        self.markdown_parser = parser

    def _parse_inline_markdown(self, content: str) -> str:
        """对短代码内部内容进行Markdown解析（返回HTML）"""
        if self.markdown_parser and content and content.strip():
            try:
                html, _ = self.markdown_parser.parse(content.strip())
                return html
            except Exception:
                return content
        return content

    def _load_custom_shortcodes(self):
        """加载自定义短代码模板"""
        for filename in os.listdir(self.shortcodes_dir):
            if filename.endswith('.html'):
                name = os.path.splitext(filename)[0]
                filepath = os.path.join(self.shortcodes_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    self.custom_shortcodes[name] = f.read()

    def process(self, markdown_text: str) -> str:
        """处理Markdown文本中的短代码"""
        self_closing_pattern = r'\{\{%\s*(\w+)\s*([^%]*?)\s*/%\}\}'
        
        def replace_self_closing(match):
            name = match.group(1)
            params_str = match.group(2)
            params = self._parse_params(params_str)
            return self._render_shortcode(name, params, '')
        
        result = re.sub(self_closing_pattern, replace_self_closing, markdown_text)
        
        pattern = r'\{\{%\s*(\w+)\s*([^%]*?)%\}\}(.*?)\{\{%\s*/\1\s*%\}\}'
        
        def replace_match(match):
            name = match.group(1)
            params_str = match.group(2)
            content = match.group(3)
            params = self._parse_params(params_str)
            return self._render_shortcode(name, params, content)
        
        prev = None
        while prev != result:
            prev = result
            result = re.sub(pattern, replace_match, result, flags=re.DOTALL)
        
        return result

    def _parse_params(self, params_str: str) -> Dict[str, str]:
        """解析短代码参数"""
        params = {}
        pattern = r'(\w+)\s*=\s*["\']([^"\']+)["\']'
        for match in re.finditer(pattern, params_str):
            params[match.group(1)] = match.group(2)
        return params

    def _render_shortcode(self, name: str, params: Dict[str, str], content: str) -> str:
        """渲染单个短代码"""
        if name in self.builtin_shortcodes:
            return self.builtin_shortcodes[name](params, content)
        elif name in self.custom_shortcodes:
            return self._render_custom_template(name, params, content)
        else:
            return f'{{{{% {name} {self._format_params(params)} %}}}}{content}{{{{% /{name} %}}}}'

    def _format_params(self, params: Dict[str, str]) -> str:
        """格式化参数为字符串"""
        return ' '.join([f'{k}="{v}"' for k, v in params.items()])

    def _render_custom_template(self, name: str, params: Dict[str, str], content: str) -> str:
        """渲染自定义短代码模板"""
        template = self.custom_shortcodes[name]
        result = template
        for key, value in params.items():
            result = result.replace('{{ ' + key + ' }}', value)
            result = result.replace('{{' + key + '}}', value)
        result = result.replace('{{ content }}', content)
        result = result.replace('{{content}}', content)
        return result

    def _render_alert(self, params: Dict[str, str], content: str) -> str:
        """渲染alert提示框"""
        alert_type = params.get('type', 'info')
        title = params.get('title', '')
        type_styles = {
            'info': {
                'bg': '#e3f2fd',
                'border': '#2196f3',
                'color': '#0d47a1',
                'icon': 'ℹ️'
            },
            'warning': {
                'bg': '#fff3e0',
                'border': '#ff9800',
                'color': '#e65100',
                'icon': '⚠️'
            },
            'danger': {
                'bg': '#ffebee',
                'border': '#f44336',
                'color': '#b71c1c',
                'icon': '❌'
            },
            'success': {
                'bg': '#e8f5e9',
                'border': '#4caf50',
                'color': '#1b5e20',
                'icon': '✅'
            }
        }
        style = type_styles.get(alert_type, type_styles['info'])
        title_html = f'<strong style="display:block;margin-bottom:0.5rem;">{style["icon"]} {title}</strong>' if title else f'<span style="margin-right:0.5rem;">{style["icon"]}</span>'
        inner_html = self._parse_inline_markdown(content)
        return f'''<div style="padding:1rem;border-left:4px solid {style['border']};background:{style['bg']};color:{style['color']};border-radius:4px;margin:1rem 0;">{title_html}{inner_html}</div>'''

    def _render_tabs(self, params: Dict[str, str], content: str) -> str:
        """渲染tabs标签页"""
        tab_items = []
        pattern = r'\{\{%\s*tab\s+(?:title|name)="([^"]+)"\s*%\}\}(.*?)\{\{%\s*/tab\s*%\}\}'
        matches = list(re.finditer(pattern, content, flags=re.DOTALL))
        
        for idx, match in enumerate(matches):
            title = match.group(1)
            raw_content = match.group(2).strip()
            tab_html = self._parse_inline_markdown(raw_content)
            tab_items.append({
                'id': f'tab-{idx}',
                'title': title,
                'content': tab_html
            })
        
        if not tab_items:
            return content
        
        tabs_id = f'tabs-{abs(hash(content)) % 1000000}'
        
        tabs_html = f'''
<div class="shortcode-tabs" id="{tabs_id}">
  <div class="tabs-nav" style="display:flex;border-bottom:2px solid #e0e0e0;margin-bottom:1rem;">
'''
        for idx, tab in enumerate(tab_items):
            active_class = ' active' if idx == 0 else ''
            active_style = 'border-color:#2196f3;color:#2196f3;' if idx == 0 else 'color:#666;'
            tabs_html += f'    <button class="tab-button{active_class}" data-tab="{tab["id"]}" onclick="sitegenSwitchTab(\'{tabs_id}\', \'{tab["id"]}\')" style="padding:0.75rem 1.25rem;border:none;background:none;border-bottom:2px solid transparent;cursor:pointer;font-size:0.95rem;font-weight:500;transition:all 0.2s;{active_style}">{tab["title"]}</button>\n'
        
        tabs_html += '  </div>\n  <div class="tabs-content">\n'
        
        for idx, tab in enumerate(tab_items):
            display_style = 'display:block;' if idx == 0 else 'display:none;'
            tabs_html += f'    <div class="tab-pane" id="{tab["id"]}" style="{display_style}">{tab["content"]}</div>\n'
        
        tabs_html += '''  </div>
</div>
<script>
if (typeof sitegenSwitchTab !== 'function') {
  function sitegenSwitchTab(tabsId, tabId) {
    var tabsContainer = document.getElementById(tabsId);
    if (!tabsContainer) return;
    tabsContainer.querySelectorAll('.tab-button').forEach(function(btn) {
      btn.classList.remove('active');
      btn.style.color = '#666';
      btn.style.borderColor = 'transparent';
    });
    tabsContainer.querySelectorAll('.tab-pane').forEach(function(pane) {
      pane.style.display = 'none';
    });
    var activeBtn = tabsContainer.querySelector('[data-tab="' + tabId + '"]');
    var activePane = document.getElementById(tabId);
    if (activeBtn) {
      activeBtn.classList.add('active');
      activeBtn.style.color = '#2196f3';
      activeBtn.style.borderColor = '#2196f3';
    }
    if (activePane) {
      activePane.style.display = 'block';
    }
  }
}
</script>
'''
        return tabs_html

    def _render_collapse(self, params: Dict[str, str], content: str) -> str:
        """渲染collapse折叠内容"""
        title = params.get('title', '点击展开/收起')
        open_attr = 'open' if params.get('open', 'false').lower() == 'true' else ''
        inner_html = self._parse_inline_markdown(content)
        return f'''
<details class="shortcode-collapse" style="margin:1rem 0;border:1px solid #e0e0e0;border-radius:4px;overflow:hidden;" {open_attr}>
  <summary style="padding:0.75rem 1rem;background:#f5f5f5;cursor:pointer;font-weight:500;user-select:none;">{title}</summary>
  <div style="padding:1rem;border-top:1px solid #e0e0e0;">{inner_html}</div>
</details>
'''

    def _render_youtube(self, params: Dict[str, str], content: str) -> str:
        """渲染youtube视频嵌入"""
        video_id = params.get('id', '')
        if not video_id:
            return content
        width = params.get('width', '100%')
        height = params.get('height', '450')
        return f'''
<div class="shortcode-youtube" style="margin:1.5rem 0;">
  <div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;max-width:100%;background:#000;border-radius:8px;">
    <iframe src="https://www.youtube.com/embed/{video_id}" title="YouTube video" frameborder="0" allow="accelerometer;autoplay;clipboard-write;encrypted-media;gyroscope;picture-in-picture" allowfullscreen style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;"></iframe>
  </div>
</div>
'''

    def _render_figure(self, params: Dict[str, str], content: str) -> str:
        """渲染带标题的图片卡片"""
        src = params.get('src', '')
        alt = params.get('alt', '')
        caption = params.get('caption', content.strip())
        width = params.get('width', '100%')
        
        return f'''
<figure class="shortcode-figure" style="margin:1.5rem 0;text-align:center;">
  <img src="{src}" alt="{alt}" style="max-width:{width};height:auto;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,0.1);">
  {f'<figcaption style="margin-top:0.75rem;color:#666;font-size:0.9rem;font-style:italic;">{caption}</figcaption>' if caption else ''}
</figure>
'''
