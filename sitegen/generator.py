"""站点生成器 - 负责渲染页面和生成输出文件"""

import os
import shutil
import re
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from xml.etree import ElementTree as ET

from .site import Site, Page, NavItem, SiteConfig
from .template import TemplateEngine
from .search import SearchIndexBuilder
from .cache import CacheManager
from .plugins import PluginManager
from .shortcodes import ShortcodeProcessor


class SiteGenerator:
    """站点生成器"""

    def __init__(self, source_dir: str, output_dir: str, theme: str = 'default',
                 include_drafts: bool = False, site_title: str = 'My Site',
                 target_lang: Optional[str] = None, force_rebuild: bool = False,
                 config: Optional[SiteConfig] = None):
        self.source_dir = os.path.abspath(source_dir)
        self.output_dir = os.path.abspath(output_dir)
        self.theme = theme
        self.include_drafts = include_drafts
        self.site_title = site_title
        self.target_lang = target_lang
        self.force_rebuild = force_rebuild
        self.config = config or SiteConfig(title=site_title)

        self.root_dir = self._find_root_dir(self.source_dir)

        self.cache_manager = CacheManager(self.root_dir)
        self.plugin_manager = PluginManager(os.path.join(self.root_dir, '_plugins'))
        self.shortcode_processor = ShortcodeProcessor(os.path.join(self.root_dir, '_shortcodes'))

        self._prepare_dirs()

    def _find_root_dir(self, source_dir: str) -> str:
        """查找项目根目录（优先查找含_plugins/_templates/.sitegen_cache等标记目录）"""
        current = source_dir
        while True:
            has_markers = any([
                os.path.exists(os.path.join(current, '_plugins')),
                os.path.exists(os.path.join(current, '_templates')),
                os.path.exists(os.path.join(current, '_shortcodes')),
                os.path.exists(os.path.join(current, '.git')),
            ])
            if has_markers or os.path.dirname(current) == current:
                return current
            current = os.path.dirname(current)
        return source_dir

    def _prepare_dirs(self):
        """准备必要的目录"""
        self.plugin_manager.load_plugins()

    def build(self):
        """构建完整站点"""
        print(f"Building site from {self.source_dir} to {self.output_dir}")
        print(f"Theme: {self.theme}, Target language: {self.target_lang or 'all'}")

        start_time = time.time()
        self.cache_manager.load_cache(force=self.force_rebuild)
        self.cache_manager.start_build()

        template_dir = os.path.join(self.root_dir, '_templates')
        templates_changed = self.cache_manager.check_templates_changed(
            template_dir if os.path.exists(template_dir) else None
        )

        self.site = Site(
            source_dir=self.source_dir,
            output_dir=self.output_dir,
            include_drafts=self.include_drafts,
            target_lang=self.target_lang,
            config=self.config,
            plugin_manager=self.plugin_manager,
            shortcode_processor=self.shortcode_processor
        )
        self.site.build(cache_manager=self.cache_manager)

        self.template_engine = self._init_template_engine()

        full_rebuild_needed = self.force_rebuild or templates_changed
        if full_rebuild_needed:
            print("Full rebuild required")

        self._prepare_output_dir(clean=full_rebuild_needed)
        self._copy_static_files()
        self._copy_theme_css()
        self._render_pages(full_rebuild=full_rebuild_needed)
        self._render_tags_pages()
        self._generate_search_index_and_page()
        self._generate_sitemap()
        self._generate_rss_feed()
        self._generate_language_redirect_index()

        self.plugin_manager.trigger_hook('on_build_complete', {
            'site': self.site,
            'pages': self.site.pages,
            'output_dir': self.output_dir,
            'source_dir': self.source_dir
        })

        self.cache_manager.end_build()
        self.cache_manager.cleanup_removed_files(self.site._current_file_hashes)
        self.cache_manager.save_cache()

        total_time = time.time() - start_time
        print(f"\nSite built successfully!")
        self.cache_manager.stats.print_summary()

    def _init_template_engine(self) -> TemplateEngine:
        """初始化模板引擎"""
        user_template_dir = os.path.join(self.root_dir, '_templates')
        if os.path.exists(user_template_dir):
            return TemplateEngine(user_template_dir)
        return TemplateEngine()

    def _prepare_output_dir(self, clean: bool = False):
        """准备输出目录"""
        if clean and os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
            print(f"Cleaned output directory: {self.output_dir}")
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
        from .generator_css import get_theme_css
        return get_theme_css(self.theme)

    def _render_pages(self, full_rebuild: bool = False):
        """渲染所有页面"""
        nav_html_cache = {}

        for page in self.site.pages:
            abs_path = os.path.join(self.source_dir, page.path)
            abs_path = os.path.abspath(abs_path)
            status = self.site._page_changed_status.get(abs_path, (True, "", True))
            changed, content_hash, is_new = status

            if not full_rebuild and not changed:
                self.cache_manager.mark_page(page.path, changed=False, is_new=False)
                continue

            self._ensure_page_rendered(page, content_hash)

            if page.lang not in nav_html_cache:
                lang_nav_items = self._get_lang_specific_nav(page.lang)
                nav_html_cache[page.lang] = self._render_nav_items(lang_nav_items)

            self._render_page(page, nav_html_cache.get(page.lang, ''))

            self.cache_manager.mark_page(page.path, changed=changed, is_new=is_new)
            self.cache_manager.update_file_cache(abs_path, content_hash)

    def _ensure_page_rendered(self, page: Page, content_hash: str):
        """确保页面内容被渲染（用于缓存命中时重新渲染）"""
        if page.html_content:
            return

        try:
            filepath = os.path.join(self.source_dir, page.path)
            with open(filepath, 'r', encoding='utf-8') as f:
                raw_content = f.read()

            from .frontmatter import parse_front_matter
            metadata, md_content = parse_front_matter(raw_content)

            if self.shortcode_processor:
                md_content = self.shortcode_processor.process(md_content)

            html_content, headings = self.site.parser.parse(md_content)
            html_content = self.site.highlighter.highlight_code_blocks(html_content)
            toc_html = ''
            try:
                from .toc import generate_toc
                toc_html = generate_toc(headings)
            except Exception:
                pass

            page.html_content = html_content
            page.headings = headings
            page.toc_html = toc_html
            page.content = md_content
        except Exception as e:
            print(f"Warning: Failed to re-render cached page {page.path}: {e}")

    def _get_lang_specific_nav(self, lang: str) -> List[NavItem]:
        """获取指定语言的导航项"""
        lang_pages = [p for p in self.site.pages if p.lang == lang]

        nav_tree: Dict[str, Any] = {'_children': {}}
        for page in lang_pages:
            if page.is_draft and not self.include_drafts:
                continue
            if page.url == f"/{lang}/":
                continue

            url_for_nav = page.url
            prefix = f"/{lang}/"
            if url_for_nav.startswith(prefix):
                rest = url_for_nav[len(prefix):]
            else:
                rest = url_for_nav.lstrip('/')

            parts = rest.rstrip('/').split('/') if rest else []
            if not parts:
                continue

            current = nav_tree
            for i, part in enumerate(parts):
                if part not in current['_children']:
                    current['_children'][part] = {
                        '_page': None,
                        '_children': {}
                    }
                if i == len(parts) - 1:
                    if current['_children'][part]['_page'] is None:
                        current['_children'][part]['_page'] = page
                current = current['_children'][part]

        return self._build_nav_items_from_tree(nav_tree['_children'], f"/{lang}/")

    def _build_nav_items_from_tree(self, nav_tree: Dict, parent_url: str) -> List[NavItem]:
        """从导航树构建NavItem列表"""
        items = []
        for key, value in sorted(nav_tree.items()):
            if key == '_page' or key == '_children':
                continue
            page = value.get('_page')
            children = value.get('_children', {})
            if page:
                title = page.title
                url = page.url
            else:
                title = key.replace('-', ' ').replace('_', ' ').title()
                url = parent_url.rstrip('/') + '/' + key + '/'
            child_items = self._build_nav_items_from_tree(children, url)
            items.append(NavItem(title=title, url=url, children=child_items))
        return items

    def _render_page(self, page: Page, nav_html: str):
        """渲染单个页面"""
        page.html_content = self._process_wiki_links(page.html_content, page.lang)

        if self.plugin_manager:
            result = self.plugin_manager.trigger_hook('on_before_render', page.html_content, page)
            if result is not None:
                page.html_content = result

        breadcrumb = self.site.get_breadcrumb(page)
        breadcrumb_html = self._render_breadcrumb(breadcrumb)

        has_toc = bool(page.toc_html and len(page.headings) > 2)
        has_sidebar = has_toc

        lang_switch_html = self._render_language_switch(page)

        reading_time = getattr(page, 'reading_time', '')
        reading_minutes = getattr(page, 'reading_minutes', 0)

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
            'lang': page.lang,
            'lang_switch': lang_switch_html,
            'has_lang_switch': len(self.site.all_langs) > 1,
            'reading_time': reading_time,
            'reading_minutes': reading_minutes,
            'metadata': page.metadata,
        }

        template_name = 'page.html'
        user_template_dir = os.path.join(self.root_dir, '_templates')
        if os.path.exists(os.path.join(user_template_dir, template_name)):
            html = self.template_engine.render(template_name, context)
        else:
            html = self._render_default_page(context)

        if self.plugin_manager:
            result = self.plugin_manager.trigger_hook('on_after_render', html, page)
            if result is not None:
                html = result

        output_path = self._get_output_path(page.url)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

    def _get_output_path(self, url: str) -> str:
        """根据URL获取输出文件路径"""
        clean_url = url.rstrip('/')
        if clean_url == '' or clean_url == '/':
            return os.path.join(self.output_dir, 'index.html')
        rel_path = clean_url.lstrip('/')
        return os.path.join(self.output_dir, rel_path, 'index.html')

    def _render_language_switch(self, page: Page) -> str:
        """渲染语言切换导航"""
        translations = self.site.get_page_translations(page)
        if len(translations) <= 1:
            return ''

        lang_names = {
            'zh': '中文', 'en': 'English', 'ja': '日本語',
            'fr': 'Français', 'de': 'Deutsch', 'es': 'Español', 'ko': '한국어',
        }

        parts = []
        for t in translations:
            lang_code = t['lang']
            display_name = lang_names.get(lang_code, lang_code)
            if t['is_current']:
                parts.append(
                    f'<span class="lang-current" style="font-weight:600;color:#1976d2;">{display_name}</span>'
                )
            else:
                parts.append(
                    f'<a href="{t["url"]}" class="lang-link" style="color:#666;text-decoration:none;" '
                    f'onmouseover="this.style.color=\'#1976d2\'" '
                    f'onmouseout="this.style.color=\'#666\'">{display_name}</a>'
                )

        return (
            '<div class="language-switch" style="display:inline-flex;gap:0.75rem;'
            'padding:0.35rem 0.75rem;background:#f5f5f5;border-radius:6px;'
            'font-size:0.85rem;margin-left:1rem;">' +
            ' <span style="color:#999;">|</span> '.join(parts) +
            '</div>'
        )

    def _render_default_page(self, context: Dict[str, Any]) -> str:
        """渲染默认页面模板"""
        lang_attr_map = {
            'zh': 'zh-CN', 'en': 'en', 'ja': 'ja',
            'fr': 'fr', 'de': 'de', 'es': 'es', 'ko': 'ko',
        }
        lang_attr = lang_attr_map.get(context.get('lang', 'zh'), 'zh-CN')

        reading_time_block = ''
        if context.get('reading_time'):
            reading_time_block = (
                f'<span class="reading-time" style="color:#666;font-size:0.9rem;'
                f'margin-left:1rem;">📖 {context["reading_time"]}</span>'
            )

        template = """<!DOCTYPE html>
<html lang=\"""" + lang_attr + """\">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - {{ site_title }}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <link rel="alternate" type="application/rss+xml" title="RSS" href="{{ feed_url }}">
</head>
<body>
    <header class="site-header">
        <div class="container" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
            <div>
                <h1 class="site-title"><a href="/{{ lang }}/">{{ site_title }}</a></h1>
            </div>
            <div style="display:flex;align-items:center;flex-wrap:wrap;gap:0.5rem;">
                <nav class="site-nav">
                    {{ nav }}
                </nav>
                {{ lang_switch }}
                <a href="/search.html" class="search-link" style="padding:0.5rem;color:#666;text-decoration:none;"
                   onmouseover="this.style.color='#1976d2'" onmouseout="this.style.color='#666'">🔍 搜索</a>
            </div>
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
                    {% if date or tags or reading_time %}
                    <div class="page-meta">
                        {% if date %}
                        <span class="date">{{ date }}</span>
                        {% endif %}
""" + reading_time_block + """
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
        """渲染导航栏（保留旧接口兼容性）"""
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

    def _process_wiki_links(self, html: str, current_lang: str = None) -> str:
        """处理 [[page-name]] 格式的站内链接"""
        pattern = r'\[\[([^\]]+)\]\]'

        def replace_link(match):
            link_text = match.group(1)
            url = self.site.resolve_wiki_link(link_text, current_lang)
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

        nav_html = self._render_nav_items(self.site.nav_items) if self.site.nav_items else ''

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

        from .generator_css import DEFAULT_THEME_CSS

        tags_index_template = """<!DOCTYPE html>
<html lang=\"zh-CN\">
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
</html>"""

        tags_index_html = self.template_engine.render_string(tags_index_template, tags_index_context)
        with open(os.path.join(tags_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(tags_index_html)

        tag_page_template = """<!DOCTYPE html>
<html lang=\"zh-CN\">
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
</html>"""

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

            tag_html = self.template_engine.render_string(tag_page_template, tag_context)
            with open(os.path.join(tag_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(tag_html)

        print(f"Generated {len(self.site.tags)} tag pages")

    def _generate_search_index_and_page(self):
        """生成搜索索引文件和搜索页面"""
        search_index = SearchIndexBuilder.build_index(self.site.pages)
        SearchIndexBuilder.save_index(search_index, self.output_dir)

        SearchIndexBuilder.generate_search_page(
            output_dir=self.output_dir,
            site_title=self.site_title,
            all_tags=self.site.all_tags,
            all_langs=self.site.all_langs,
            default_lang=self.config.default_lang
        )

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

            desc_text = re.sub(r'<[^>]+>', '', page.html_content)[:500]
            item_description.text = desc_text + '...' if len(desc_text) >= 500 else desc_text

        tree = ET.ElementTree(rss)
        rss_path = os.path.join(self.output_dir, 'feed.xml')

        ET.indent(tree, space='  ')
        tree.write(rss_path, encoding='utf-8', xml_declaration=True)

        print("Generated RSS feed")

    def _generate_language_redirect_index(self):
        """生成根目录的语言重定向首页"""
        default_lang = self.config.default_lang

        if not self.site.all_langs:
            langs = [default_lang]
        else:
            langs = self.site.all_langs

        redirect_html = f"""<!DOCTYPE html>
<html lang=\"{default_lang}\">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="0; url=/{default_lang}/">
    <title>{self.site_title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            background: #f5f5f5;
            margin: 0;
        }}
        .redirect-box {{
            text-align: center;
            background: white;
            padding: 3rem;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
            max-width: 400px;
        }}
        .site-title {{
            font-size: 1.8rem;
            color: #222;
            margin-bottom: 1rem;
        }}
        .loading {{
            color: #666;
            margin-bottom: 1.5rem;
        }}
        .lang-links {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            justify-content: center;
        }}
        .lang-link {{
            display: inline-block;
            padding: 0.5rem 1rem;
            background: #2196f3;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            transition: background 0.2s;
        }}
        .lang-link:hover {{
            background: #1976d2;
        }}
    </style>
</head>
<body>
    <div class="redirect-box">
        <h1 class="site-title">{self.site_title}</h1>
        <p class="loading">正在跳转到默认语言版本...</p>
        <p style="color:#999;font-size:0.9rem;margin-bottom:1rem;">
            请选择语言 / Select language:
        </p>
        <div class="lang-links">
            {"".join([f'<a class="lang-link" href="/{lang}/">{lang.upper()}</a>' for lang in langs])}
        </div>
    </div>
    <script>
        setTimeout(function() {{
            window.location.replace("/{default_lang}/");
        }}, 100);
    </script>
</body>
</html>"""

        index_path = os.path.join(self.output_dir, 'index.html')
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(redirect_html)
        print(f"Generated language redirect index (default: {default_lang})")
