"""站点生成器 - 负责渲染页面和生成输出文件"""

import os
import shutil
import re
from datetime import datetime
from typing import Dict, Any, List
from xml.etree import ElementTree as ET

from .site import Site, Page, NavItem
from .template import TemplateEngine


class SiteGenerator:
    """站点生成器"""

    def __init__(self, source_dir: str, output_dir: str, theme: str = 'default',
                 include_drafts: bool = False, site_title: str = 'My Site'):
        self.source_dir = os.path.abspath(source_dir)
        self.output_dir = os.path.abspath(output_dir)
        self.theme = theme
        self.include_drafts = include_drafts
        self.site_title = site_title

        self.site = Site(source_dir, output_dir, include_drafts)
        self.template_engine = self._init_template_engine()

    def _init_template_engine(self) -> TemplateEngine:
        """初始化模板引擎"""
        user_template_dir = os.path.join(self.source_dir, '_templates')
        if os.path.exists(user_template_dir):
            return TemplateEngine(user_template_dir)
        return TemplateEngine()

    def build(self):
        """构建完整站点"""
        print(f"Building site from {self.source_dir} to {self.output_dir}")

        self.site.build()

        self._prepare_output_dir()
        self._copy_static_files()
        self._copy_theme_css()
        self._render_pages()
        self._render_tags_pages()
        self._generate_sitemap()
        self._generate_rss_feed()

        print(f"Site built successfully! {len(self.site.pages)} pages generated.")

    def _prepare_output_dir(self):
        """准备输出目录"""
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

    def _copy_static_files(self):
        """复制static目录下的文件"""
        static_dir = os.path.join(self.source_dir, 'static')
        output_static_dir = os.path.join(self.output_dir, 'static')

        if os.path.exists(static_dir):
            shutil.copytree(static_dir, output_static_dir, dirs_exist_ok=True)
            print(f"Copied static files from {static_dir}")

    def _copy_theme_css(self):
        """复制主题CSS"""
        output_css_dir = os.path.join(self.output_dir, 'static', 'css')
        os.makedirs(output_css_dir, exist_ok=True)

        css_content = self._get_theme_css()
        css_path = os.path.join(output_css_dir, 'style.css')

        with open(css_path, 'w', encoding='utf-8') as f:
            f.write(css_content)

        print(f"Applied theme: {self.theme}")

    def _get_theme_css(self) -> str:
        """获取主题CSS内容"""
        themes = {
            'default': DEFAULT_THEME_CSS,
            'dark': DARK_THEME_CSS,
            'minimal': MINIMAL_THEME_CSS,
        }
        return themes.get(self.theme, DEFAULT_THEME_CSS)

    def _render_pages(self):
        """渲染所有页面"""
        nav_html = self._render_navigation()

        for page in self.site.pages:
            self._render_page(page, nav_html)

    def _render_page(self, page: Page, nav_html: str):
        """渲染单个页面"""
        page.html_content = self._process_wiki_links(page.html_content)

        breadcrumb = self.site.get_breadcrumb(page)
        breadcrumb_html = self._render_breadcrumb(breadcrumb)

        has_toc = bool(page.toc_html and len(page.headings) > 2)
        has_sidebar = has_toc

        context = {
            'title': page.title,
            'site_title': self.site_title,
            'content': page.html_content,
            'nav': nav_html,
            'breadcrumb': breadcrumb_html,
            'has_breadcrumb': True,
            'toc': page.toc_html if has_toc else '',
            'has_sidebar': has_sidebar,
            'year': datetime.now().year,
            'feed_url': '/feed.xml',
            'page': page,
            'tags': page.tags,
            'date': page.date,
        }

        template_name = 'page.html'
        user_template_dir = os.path.join(self.source_dir, '_templates')
        if os.path.exists(os.path.join(user_template_dir, template_name)):
            html = self.template_engine.render(template_name, context)
        else:
            html = self._render_default_page(context)

        output_path = os.path.join(self.output_dir, page.url.lstrip('/'))

        if page.url == '/':
            output_path = os.path.join(self.output_dir, 'index.html')
        else:
            output_path = os.path.join(output_path, 'index.html')

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

    def _render_default_page(self, context: Dict[str, Any]) -> str:
        """渲染默认页面模板"""
        template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <link rel="alternate" type="application/rss+xml" title="RSS" href="{{ feed_url }}">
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
                    <h1 class="page-title">{{ title }}</h1>
                    {% if date %}
                    <div class="page-meta">
                        <span class="date">{{ date }}</span>
                        {% if tags %}
                        <span class="tags">
                            {% for tag in tags %}
                            <a href="/tags/{{ tag }}/" class="tag">{{ tag }}</a>
                            {% endfor %}
                        </span>
                        {% endif %}
                    </div>
                    {% endif %}
                    <div class="page-content">
                        {{ content }}
                    </div>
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
</html>"""

        return self.template_engine.render_string(template, context)

    def _render_navigation(self) -> str:
        """渲染导航栏"""
        return self._render_nav_items(self.site.nav_items)

    def _render_nav_items(self, items: List[NavItem], level: int = 0) -> str:
        """递归渲染导航项"""
        if not items:
            return ''

        html_parts = []
        if level == 0:
            html_parts.append('<ul class="nav-menu">')
        else:
            html_parts.append('<ul class="submenu">')

        for item in items:
            has_children = bool(item.children)
            html_parts.append('<li class="nav-item">')
            if has_children:
                html_parts.append(f'<a href="{item.url}" class="has-submenu">{item.title}</a>')
                html_parts.append(self._render_nav_items(item.children, level + 1))
            else:
                html_parts.append(f'<a href="{item.url}">{item.title}</a>')
            html_parts.append('</li>')

        html_parts.append('</ul>')
        return '\n'.join(html_parts)

    def _render_breadcrumb(self, breadcrumb: List[Dict[str, str]]) -> str:
        """渲染面包屑"""
        parts = []
        for i, item in enumerate(breadcrumb):
            if i == len(breadcrumb) - 1:
                parts.append(f'<span class="current">{item["title"]}</span>')
            else:
                parts.append(f'<a href="{item["url"]}">{item["title"]}</a>')
        return ' / '.join(parts)

    def _process_wiki_links(self, html: str) -> str:
        """处理 [[page-name]] 格式的站内链接"""
        pattern = r'\[\[([^\]]+)\]\]'

        def replace_link(match):
            link_text = match.group(1)
            url = self.site.resolve_wiki_link(link_text)
            if url:
                return f'<a href="{url}">{link_text}</a>'
            else:
                return f'<span class="broken-link">{link_text}</span>'

        return re.sub(pattern, replace_link, html)

    def _render_tags_pages(self):
        """渲染标签页面"""
        if not self.site.tags:
            return

        tags_dir = os.path.join(self.output_dir, 'tags')
        os.makedirs(tags_dir, exist_ok=True)

        nav_html = self._render_navigation()

        tags_list = []
        for tag, pages in sorted(self.site.tags.items()):
            tags_list.append({'name': tag, 'count': len(pages)})

        tags_index_context = {
            'title': '所有标签',
            'site_title': self.site_title,
            'tags': tags_list,
            'nav': nav_html,
            'year': datetime.now().year,
        }

        tags_index_html = self.template_engine.render_string(TAGS_INDEX_TEMPLATE, tags_index_context)

        with open(os.path.join(tags_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(tags_index_html)

        for tag, pages in self.site.tags.items():
            tag_dir = os.path.join(tags_dir, tag)
            os.makedirs(tag_dir, exist_ok=True)

            pages_data = []
            for page in pages:
                pages_data.append({
                    'title': page.title,
                    'url': page.url,
                    'date': page.date or '',
                })

            tag_context = {
                'tag': tag,
                'site_title': self.site_title,
                'pages': pages_data,
                'nav': nav_html,
                'year': datetime.now().year,
            }

            tag_html = self.template_engine.render_string(TAG_PAGE_TEMPLATE, tag_context)

            with open(os.path.join(tag_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(tag_html)

        print(f"Generated {len(self.site.tags)} tag pages")

    def _generate_sitemap(self):
        """生成sitemap.xml"""
        base_url = 'https://example.com'

        urlset = ET.Element('urlset')
        urlset.set('xmlns', 'http://www.sitemaps.org/schemas/sitemap/0.9')

        for page in self.site.pages:
            url_elem = ET.SubElement(urlset, 'url')
            loc = ET.SubElement(url_elem, 'loc')
            loc.text = base_url + page.url

            lastmod = ET.SubElement(url_elem, 'lastmod')
            lastmod.text = datetime.now().strftime('%Y-%m-%d')

            changefreq = ET.SubElement(url_elem, 'changefreq')
            changefreq.text = 'weekly'

            priority = ET.SubElement(url_elem, 'priority')
            priority.text = '0.8'

        for tag in self.site.tags:
            url_elem = ET.SubElement(urlset, 'url')
            loc = ET.SubElement(url_elem, 'loc')
            loc.text = f'{base_url}/tags/{tag}/'

            lastmod = ET.SubElement(url_elem, 'lastmod')
            lastmod.text = datetime.now().strftime('%Y-%m-%d')

        tree = ET.ElementTree(urlset)
        sitemap_path = os.path.join(self.output_dir, 'sitemap.xml')

        ET.indent(tree, space='  ')
        tree.write(sitemap_path, encoding='utf-8', xml_declaration=True)

        print("Generated sitemap.xml")

    def _generate_rss_feed(self):
        """生成RSS feed"""
        rss = ET.Element('rss')
        rss.set('version', '2.0')

        channel = ET.SubElement(rss, 'channel')

        title = ET.SubElement(channel, 'title')
        title.text = self.site_title

        link = ET.SubElement(channel, 'link')
        link.text = 'https://example.com'

        description = ET.SubElement(channel, 'description')
        description.text = f'{self.site_title} - RSS Feed'

        language = ET.SubElement(channel, 'language')
        language.text = 'zh-cn'

        last_build_date = ET.SubElement(channel, 'lastBuildDate')
        last_build_date.text = datetime.now().strftime('%a, %d %b %Y %H:%M:%S +0000')

        sorted_pages = sorted(
            [p for p in self.site.pages if not p.is_draft],
            key=lambda p: p.date or '',
            reverse=True
        )[:20]

        for page in sorted_pages:
            item = ET.SubElement(channel, 'item')

            item_title = ET.SubElement(item, 'title')
            item_title.text = page.title

            item_link = ET.SubElement(item, 'link')
            item_link.text = 'https://example.com' + page.url

            item_guid = ET.SubElement(item, 'guid')
            item_guid.text = 'https://example.com' + page.url

            if page.date:
                item_pub_date = ET.SubElement(item, 'pubDate')
                try:
                    date_obj = datetime.strptime(page.date, '%Y-%m-%d')
                    item_pub_date.text = date_obj.strftime('%a, %d %b %Y 00:00:00 +0000')
                except ValueError:
                    item_pub_date.text = page.date

            for tag in page.tags:
                item_category = ET.SubElement(item, 'category')
                item_category.text = tag

            item_description = ET.SubElement(item, 'description')

            import re
            desc_text = re.sub(r'<[^>]+>', '', page.html_content)[:500]
            item_description.text = desc_text + '...' if len(desc_text) >= 500 else desc_text

        tree = ET.ElementTree(rss)
        rss_path = os.path.join(self.output_dir, 'feed.xml')

        ET.indent(tree, space='  ')
        tree.write(rss_path, encoding='utf-8', xml_declaration=True)

        print("Generated RSS feed")


DEFAULT_THEME_CSS = """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    line-height: 1.6;
    color: #333;
    background-color: #f5f5f5;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 20px;
}

.site-header {
    background: #fff;
    border-bottom: 1px solid #e0e0e0;
    padding: 1rem 0;
    position: sticky;
    top: 0;
    z-index: 100;
}

.site-title {
    font-size: 1.5rem;
    font-weight: 600;
}

.site-title a {
    color: #333;
    text-decoration: none;
}

.site-nav {
    margin-top: 0.5rem;
}

.nav-menu {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
}

.nav-item > a {
    color: #666;
    text-decoration: none;
    padding: 0.5rem 0;
    display: inline-block;
}

.nav-item > a:hover {
    color: #007bff;
}

.submenu {
    list-style: none;
    display: none;
    position: absolute;
    background: #fff;
    border: 1px solid #e0e0e0;
    padding: 0.5rem 0;
    min-width: 150px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.nav-item:hover .submenu {
    display: block;
}

.submenu li a {
    display: block;
    padding: 0.5rem 1rem;
    color: #666;
    text-decoration: none;
}

.submenu li a:hover {
    background: #f5f5f5;
    color: #007bff;
}

.site-main {
    padding: 2rem 0;
    min-height: calc(100vh - 200px);
}

.breadcrumb {
    margin-bottom: 1.5rem;
    font-size: 0.9rem;
    color: #999;
}

.breadcrumb a {
    color: #007bff;
    text-decoration: none;
}

.breadcrumb .current {
    color: #666;
}

.content-wrapper {
    display: flex;
    gap: 2rem;
}

.content {
    flex: 1;
    background: #fff;
    padding: 2rem;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.page-title {
    font-size: 2rem;
    margin-bottom: 0.5rem;
    color: #222;
}

.page-meta {
    margin-bottom: 1.5rem;
    color: #999;
    font-size: 0.9rem;
}

.page-meta .tags {
    margin-left: 1rem;
}

.tag {
    display: inline-block;
    background: #e9ecef;
    color: #495057;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-size: 0.8rem;
    text-decoration: none;
    margin-right: 0.3rem;
}

.tag:hover {
    background: #007bff;
    color: #fff;
}

.sidebar {
    width: 250px;
    flex-shrink: 0;
}

.sidebar-widget {
    background: #fff;
    padding: 1rem;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    position: sticky;
    top: 100px;
}

.toc {
    font-size: 0.9rem;
}

.toc h3 {
    margin-bottom: 0.5rem;
    font-size: 1rem;
}

.toc ul {
    list-style: none;
    padding-left: 0;
}

.toc ul ul {
    padding-left: 1rem;
    margin-top: 0.3rem;
}

.toc li {
    margin-bottom: 0.3rem;
}

.toc a {
    color: #666;
    text-decoration: none;
}

.toc a:hover {
    color: #007bff;
}

.content h1, .content h2, .content h3, .content h4, .content h5, .content h6 {
    margin: 1.5rem 0 1rem;
    color: #222;
}

.content h1 { font-size: 1.8rem; }
.content h2 { font-size: 1.5rem; border-bottom: 1px solid #e0e0e0; padding-bottom: 0.3rem; }
.content h3 { font-size: 1.25rem; }
.content h4 { font-size: 1.1rem; }

.content p {
    margin-bottom: 1rem;
}

.content a {
    color: #007bff;
    text-decoration: none;
}

.content a:hover {
    text-decoration: underline;
}

.content strong {
    font-weight: 600;
}

.content em {
    font-style: italic;
}

.content code {
    background: #f8f9fa;
    padding: 0.2rem 0.4rem;
    border-radius: 4px;
    font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    font-size: 0.9em;
}

.content pre {
    background: #f8f9fa;
    padding: 1rem;
    border-radius: 8px;
    overflow-x: auto;
    margin: 1rem 0;
}

.content pre code {
    background: none;
    padding: 0;
    font-size: 0.9rem;
    line-height: 1.5;
}

.content ul, .content ol {
    margin: 1rem 0;
    padding-left: 2rem;
}

.content li {
    margin-bottom: 0.3rem;
}

.content blockquote {
    border-left: 4px solid #007bff;
    padding: 0.5rem 1rem;
    margin: 1rem 0;
    background: #f8f9fa;
    color: #666;
}

.content hr {
    border: none;
    border-top: 1px solid #e0e0e0;
    margin: 2rem 0;
}

.content table {
    width: 100%;
    border-collapse: collapse;
    margin: 1rem 0;
}

.content th, .content td {
    border: 1px solid #e0e0e0;
    padding: 0.5rem 1rem;
    text-align: left;
}

.content th {
    background: #f8f9fa;
    font-weight: 600;
}

.content tr:nth-child(even) {
    background: #fafafa;
}

.content img {
    max-width: 100%;
    height: auto;
    border-radius: 4px;
}

.post-list {
    list-style: none;
    padding: 0;
}

.post-list li {
    padding: 1rem 0;
    border-bottom: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.post-list a {
    font-size: 1.1rem;
    font-weight: 500;
}

.post-list .date {
    color: #999;
    font-size: 0.9rem;
}

.tag-cloud {
    margin-top: 1.5rem;
}

.tag-cloud .tag {
    margin: 0.3rem;
    font-size: 0.9rem;
}

.keyword { color: #0033b3; font-weight: 600; }
.string { color: #067d17; }
.number { color: #1750eb; }
.comment { color: #8c8c8c; font-style: italic; }
.function { color: #795da3; }
.tag { color: #63a35c; }
.attr { color: #6f42c1; }
.variable { color: #005cc5; }
.property { color: #6f42c1; }
.selector { color: #22863a; }
.key { color: #005cc5; }

.site-footer {
    background: #fff;
    border-top: 1px solid #e0e0e0;
    padding: 1.5rem 0;
    text-align: center;
    color: #999;
    font-size: 0.9rem;
}

@media (max-width: 768px) {
    .content-wrapper {
        flex-direction: column;
    }

    .sidebar {
        width: 100%;
        order: 2;
    }

    .sidebar-widget {
        position: static;
    }

    .nav-menu {
        gap: 0.5rem;
    }

    .content {
        padding: 1.5rem;
    }

    .page-title {
        font-size: 1.5rem;
    }
}
"""

DARK_THEME_CSS = """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    line-height: 1.6;
    color: #e0e0e0;
    background-color: #1a1a2e;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 20px;
}

.site-header {
    background: #16213e;
    border-bottom: 1px solid #0f3460;
    padding: 1rem 0;
    position: sticky;
    top: 0;
    z-index: 100;
}

.site-title {
    font-size: 1.5rem;
    font-weight: 600;
}

.site-title a {
    color: #e0e0e0;
    text-decoration: none;
}

.site-nav {
    margin-top: 0.5rem;
}

.nav-menu {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
}

.nav-item > a {
    color: #a0a0a0;
    text-decoration: none;
    padding: 0.5rem 0;
    display: inline-block;
}

.nav-item > a:hover {
    color: #e94560;
}

.submenu {
    list-style: none;
    display: none;
    position: absolute;
    background: #16213e;
    border: 1px solid #0f3460;
    padding: 0.5rem 0;
    min-width: 150px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.3);
}

.nav-item:hover .submenu {
    display: block;
}

.submenu li a {
    display: block;
    padding: 0.5rem 1rem;
    color: #a0a0a0;
    text-decoration: none;
}

.submenu li a:hover {
    background: #0f3460;
    color: #e94560;
}

.site-main {
    padding: 2rem 0;
    min-height: calc(100vh - 200px);
}

.breadcrumb {
    margin-bottom: 1.5rem;
    font-size: 0.9rem;
    color: #888;
}

.breadcrumb a {
    color: #e94560;
    text-decoration: none;
}

.breadcrumb .current {
    color: #a0a0a0;
}

.content-wrapper {
    display: flex;
    gap: 2rem;
}

.content {
    flex: 1;
    background: #16213e;
    padding: 2rem;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.3);
}

.page-title {
    font-size: 2rem;
    margin-bottom: 0.5rem;
    color: #f0f0f0;
}

.page-meta {
    margin-bottom: 1.5rem;
    color: #888;
    font-size: 0.9rem;
}

.page-meta .tags {
    margin-left: 1rem;
}

.tag {
    display: inline-block;
    background: #0f3460;
    color: #a0a0a0;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-size: 0.8rem;
    text-decoration: none;
    margin-right: 0.3rem;
}

.tag:hover {
    background: #e94560;
    color: #fff;
}

.sidebar {
    width: 250px;
    flex-shrink: 0;
}

.sidebar-widget {
    background: #16213e;
    padding: 1rem;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.3);
    position: sticky;
    top: 100px;
}

.toc {
    font-size: 0.9rem;
}

.toc h3 {
    margin-bottom: 0.5rem;
    font-size: 1rem;
    color: #f0f0f0;
}

.toc ul {
    list-style: none;
    padding-left: 0;
}

.toc ul ul {
    padding-left: 1rem;
    margin-top: 0.3rem;
}

.toc li {
    margin-bottom: 0.3rem;
}

.toc a {
    color: #a0a0a0;
    text-decoration: none;
}

.toc a:hover {
    color: #e94560;
}

.content h1, .content h2, .content h3, .content h4, .content h5, .content h6 {
    margin: 1.5rem 0 1rem;
    color: #f0f0f0;
}

.content h1 { font-size: 1.8rem; }
.content h2 { font-size: 1.5rem; border-bottom: 1px solid #0f3460; padding-bottom: 0.3rem; }
.content h3 { font-size: 1.25rem; }
.content h4 { font-size: 1.1rem; }

.content p {
    margin-bottom: 1rem;
}

.content a {
    color: #e94560;
    text-decoration: none;
}

.content a:hover {
    text-decoration: underline;
}

.content strong {
    font-weight: 600;
    color: #f0f0f0;
}

.content em {
    font-style: italic;
}

.content code {
    background: #0f3460;
    padding: 0.2rem 0.4rem;
    border-radius: 4px;
    font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    font-size: 0.9em;
    color: #f8c555;
}

.content pre {
    background: #0f3460;
    padding: 1rem;
    border-radius: 8px;
    overflow-x: auto;
    margin: 1rem 0;
}

.content pre code {
    background: none;
    padding: 0;
    font-size: 0.9rem;
    line-height: 1.5;
    color: #e0e0e0;
}

.content ul, .content ol {
    margin: 1rem 0;
    padding-left: 2rem;
}

.content li {
    margin-bottom: 0.3rem;
}

.content blockquote {
    border-left: 4px solid #e94560;
    padding: 0.5rem 1rem;
    margin: 1rem 0;
    background: #0f3460;
    color: #a0a0a0;
}

.content hr {
    border: none;
    border-top: 1px solid #0f3460;
    margin: 2rem 0;
}

.content table {
    width: 100%;
    border-collapse: collapse;
    margin: 1rem 0;
}

.content th, .content td {
    border: 1px solid #0f3460;
    padding: 0.5rem 1rem;
    text-align: left;
}

.content th {
    background: #0f3460;
    font-weight: 600;
    color: #f0f0f0;
}

.content tr:nth-child(even) {
    background: #1a1a2e;
}

.content img {
    max-width: 100%;
    height: auto;
    border-radius: 4px;
}

.post-list {
    list-style: none;
    padding: 0;
}

.post-list li {
    padding: 1rem 0;
    border-bottom: 1px solid #0f3460;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.post-list a {
    font-size: 1.1rem;
    font-weight: 500;
}

.post-list .date {
    color: #888;
    font-size: 0.9rem;
}

.tag-cloud {
    margin-top: 1.5rem;
}

.tag-cloud .tag {
    margin: 0.3rem;
    font-size: 0.9rem;
}

.keyword { color: #ff79c6; font-weight: 600; }
.string { color: #f1fa8c; }
.number { color: #bd93f9; }
.comment { color: #6272a4; font-style: italic; }
.function { color: #50fa7b; }
.tag { color: #ff79c6; }
.attr { color: #8be9fd; }
.variable { color: #ffb86c; }
.property { color: #ff79c6; }
.selector { color: #50fa7b; }
.key { color: #8be9fd; }

.site-footer {
    background: #16213e;
    border-top: 1px solid #0f3460;
    padding: 1.5rem 0;
    text-align: center;
    color: #888;
    font-size: 0.9rem;
}

@media (max-width: 768px) {
    .content-wrapper {
        flex-direction: column;
    }

    .sidebar {
        width: 100%;
        order: 2;
    }

    .sidebar-widget {
        position: static;
    }

    .nav-menu {
        gap: 0.5rem;
    }

    .content {
        padding: 1.5rem;
    }

    .page-title {
        font-size: 1.5rem;
    }
}
"""

MINIMAL_THEME_CSS = """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: Georgia, "Times New Roman", serif;
    line-height: 1.7;
    color: #222;
    background-color: #fff;
    font-size: 17px;
}

.container {
    max-width: 700px;
    margin: 0 auto;
    padding: 0 20px;
}

.site-header {
    padding: 3rem 0 1.5rem;
    border-bottom: 1px solid #eee;
}

.site-title {
    font-size: 1.8rem;
    font-weight: normal;
    text-align: center;
}

.site-title a {
    color: #222;
    text-decoration: none;
}

.site-nav {
    margin-top: 1rem;
    text-align: center;
}

.nav-menu {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 1.5rem;
    justify-content: center;
}

.nav-item > a {
    color: #666;
    text-decoration: none;
    font-size: 0.95rem;
}

.nav-item > a:hover {
    color: #222;
}

.submenu {
    display: none;
}

.site-main {
    padding: 2rem 0 3rem;
    min-height: calc(100vh - 200px);
}

.breadcrumb {
    margin-bottom: 2rem;
    font-size: 0.85rem;
    color: #999;
}

.breadcrumb a {
    color: #666;
    text-decoration: none;
}

.breadcrumb .current {
    color: #222;
}

.content-wrapper {
    display: block;
}

.content {
    background: #fff;
}

.page-title {
    font-size: 2.2rem;
    margin-bottom: 1rem;
    font-weight: normal;
    text-align: left;
    line-height: 1.3;
}

.page-meta {
    margin-bottom: 2rem;
    color: #999;
    font-size: 0.9rem;
    font-style: italic;
}

.page-meta .tags {
    margin-left: 1rem;
}

.tag {
    display: inline-block;
    color: #666;
    text-decoration: none;
    margin-right: 0.5rem;
    font-style: normal;
}

.tag:hover {
    color: #222;
    text-decoration: underline;
}

.sidebar {
    display: none;
}

.content h1, .content h2, .content h3, .content h4, .content h5, .content h6 {
    margin: 2rem 0 1rem;
    font-weight: normal;
    color: #222;
}

.content h1 { font-size: 1.8rem; }
.content h2 { font-size: 1.5rem; }
.content h3 { font-size: 1.25rem; }
.content h4 { font-size: 1.1rem; }

.content p {
    margin-bottom: 1.2rem;
}

.content a {
    color: #222;
    text-decoration: underline;
}

.content a:hover {
    color: #000;
}

.content strong {
    font-weight: bold;
}

.content em {
    font-style: italic;
}

.content code {
    background: #f7f7f7;
    padding: 0.2rem 0.4rem;
    border-radius: 3px;
    font-family: "SFMono-Regular", Consolas, Menlo, monospace;
    font-size: 0.85em;
}

.content pre {
    background: #f7f7f7;
    padding: 1rem 1.2rem;
    border-radius: 5px;
    overflow-x: auto;
    margin: 1.5rem 0;
    font-size: 0.9rem;
}

.content pre code {
    background: none;
    padding: 0;
}

.content ul, .content ol {
    margin: 1.2rem 0;
    padding-left: 1.8rem;
}

.content li {
    margin-bottom: 0.4rem;
}

.content blockquote {
    border-left: 3px solid #ddd;
    padding: 0.5rem 1rem 0.5rem 1.5rem;
    margin: 1.5rem 0;
    color: #666;
    font-style: italic;
}

.content hr {
    border: none;
    border-top: 1px solid #eee;
    margin: 2.5rem 0;
}

.content table {
    width: 100%;
    border-collapse: collapse;
    margin: 1.5rem 0;
    font-size: 0.95rem;
}

.content th, .content td {
    border-bottom: 1px solid #eee;
    padding: 0.7rem 0.5rem;
    text-align: left;
}

.content th {
    font-weight: 600;
    border-bottom: 2px solid #ddd;
}

.content img {
    max-width: 100%;
    height: auto;
    border-radius: 3px;
}

.post-list {
    list-style: none;
    padding: 0;
}

.post-list li {
    padding: 1.2rem 0;
    border-bottom: 1px solid #eee;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
}

.post-list a {
    font-size: 1.1rem;
    text-decoration: none;
}

.post-list a:hover {
    text-decoration: underline;
}

.post-list .date {
    color: #999;
    font-size: 0.85rem;
    font-style: italic;
}

.tag-cloud {
    margin-top: 1.5rem;
}

.tag-cloud .tag {
    margin: 0.3rem;
    font-size: 0.95rem;
}

.keyword { color: #a71d5d; font-weight: 600; }
.string { color: #183691; }
.number { color: #0086b3; }
.comment { color: #969896; font-style: italic; }
.function { color: #795da3; }
.tag { color: #63a35c; }
.attr { color: #0086b3; }

.site-footer {
    border-top: 1px solid #eee;
    padding: 2rem 0;
    text-align: center;
    color: #999;
    font-size: 0.85rem;
}

@media (max-width: 600px) {
    body {
        font-size: 16px;
    }

    .page-title {
        font-size: 1.8rem;
    }

    .post-list li {
        flex-direction: column;
        gap: 0.3rem;
    }
}
"""

TAGS_INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>所有标签 - {{ site_title }}</title>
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
                <a href="/">首页</a> / 所有标签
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

TAG_PAGE_TEMPLATE = """<!DOCTYPE html>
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
