"""站点结构管理"""

import os
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .markdown_parser import MarkdownParser
from .frontmatter import parse_front_matter
from .highlighter import SyntaxHighlighter
from .toc import generate_toc
from .shortcodes import ShortcodeProcessor
from .plugins import PluginManager


@dataclass
class Page:
    """页面对象"""
    title: str = ""
    url: str = ""
    path: str = ""
    content: str = ""
    html_content: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    headings: List[Dict[str, Any]] = field(default_factory=list)
    toc_html: str = ""
    is_draft: bool = False
    tags: List[str] = field(default_factory=list)
    date: Optional[str] = None
    is_index: bool = False
    lang: str = "zh"
    reading_time: str = ""
    reading_minutes: int = 0


@dataclass
class NavItem:
    """导航项"""
    title: str
    url: str
    children: List['NavItem'] = field(default_factory=list)


@dataclass
class SiteConfig:
    """站点配置"""
    title: str = "My Site"
    default_lang: str = "zh"
    supported_langs: List[str] = field(default_factory=lambda: ["zh"])
    base_url: str = "/"


class Site:
    """站点管理器"""

    def __init__(self, source_dir: str, output_dir: str, include_drafts: bool = False,
                 target_lang: Optional[str] = None,
                 config: Optional[SiteConfig] = None,
                 plugin_manager: Optional[PluginManager] = None,
                 shortcode_processor: Optional[ShortcodeProcessor] = None):
        self.source_dir = os.path.abspath(source_dir)
        self.output_dir = os.path.abspath(output_dir)
        self.include_drafts = include_drafts
        self.target_lang = target_lang
        self.config = config or SiteConfig()
        self.plugin_manager = plugin_manager
        self.shortcode_processor = shortcode_processor or ShortcodeProcessor()

        self.pages: List[Page] = []
        self.pages_by_url: Dict[str, Page] = {}
        self.tags: Dict[str, List[Page]] = {}
        self.nav_items: List[NavItem] = []
        self.all_langs: List[str] = []
        self.all_tags: List[str] = []

        self.parser = MarkdownParser()
        self.highlighter = SyntaxHighlighter()

        self._current_file_hashes: set = set()
        self._page_changed_status: Dict[str, tuple] = {}

    def build(self, cache_manager=None):
        """构建站点"""
        self._collect_pages(cache_manager)
        self._build_navigation()
        self._build_tags()
        self._collect_langs_and_tags()

    def _collect_pages(self, cache_manager=None):
        """收集所有页面"""
        self.pages = []
        self.pages_by_url = {}
        self._current_file_hashes = set()
        self._page_changed_status = {}

        for root, dirs, files in os.walk(self.source_dir):
            if '_templates' in root or 'static' in root or '_site' in root or '_plugins' in root or '_shortcodes' in root:
                continue

            dirs[:] = [d for d in dirs if not d.startswith('_') and d != 'static']

            for filename in files:
                if filename.endswith('.md'):
                    filepath = os.path.join(root, filename)
                    abs_filepath = os.path.abspath(filepath)

                    if cache_manager:
                        changed, content_hash = cache_manager.is_file_changed(filepath)
                        self._current_file_hashes.add(abs_filepath)
                        is_new = abs_filepath not in cache_manager.cache.files
                        self._page_changed_status[abs_filepath] = (changed, content_hash, is_new)
                    else:
                        changed, content_hash = True, ""
                        is_new = False
                        self._page_changed_status[abs_filepath] = (changed, content_hash, is_new)

                    page = self._load_page(filepath, cache_manager, changed, content_hash)
                    if page and (not page.is_draft or self.include_drafts):
                        if self.target_lang and page.lang != self.target_lang:
                            continue
                        self.pages.append(page)
                        self.pages_by_url[page.url] = page

        self.pages.sort(key=lambda p: p.url)

    def _load_page(self, filepath: str, cache_manager=None,
                   changed: bool = True, content_hash: str = "") -> Optional[Page]:
        """加载单个页面"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                raw_content = f.read()

            metadata, md_content = parse_front_matter(raw_content)

            rel_path = os.path.relpath(filepath, self.source_dir)

            filename = os.path.basename(filepath)
            base_filename = os.path.splitext(filename)[0]
            lang = self._extract_lang_from_filename(base_filename, metadata)

            clean_base = self._strip_lang_suffix(base_filename)
            is_index = clean_base == 'index'

            url_path = rel_path.replace(os.sep, '/')
            url_path = url_path.replace(filename, f"{clean_base}.md")

            url = self._build_url(url_path, is_index, lang)

            title = metadata.get('title', clean_base)
            is_draft = metadata.get('draft', False)
            tags = metadata.get('tags', [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(',')]
            date = metadata.get('date', None)

            if changed or cache_manager is None:
                if self.shortcode_processor:
                    self.shortcode_processor.set_markdown_parser(self.parser)
                    md_content = self.shortcode_processor.process(md_content)

                html_content, headings = self.parser.parse(md_content)
                html_content = self.highlighter.highlight_code_blocks(html_content)
                toc_html = generate_toc(headings)
            else:
                html_content = ""
                headings = []
                toc_html = ""

            page = Page(
                title=title,
                url=url,
                path=rel_path,
                content=md_content,
                html_content=html_content,
                metadata=metadata,
                headings=headings,
                toc_html=toc_html,
                is_draft=is_draft,
                tags=tags,
                date=date,
                is_index=is_index,
                lang=lang
            )

            if self.plugin_manager:
                page = self.plugin_manager.trigger_hook('on_page_read', page) or page

            return page
        except Exception as e:
            print(f"Error loading page {filepath}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _extract_lang_from_filename(self, base_filename: str, metadata: Dict[str, Any]) -> str:
        """从文件名后缀或metadata中提取语言"""
        if 'lang' in metadata and metadata['lang']:
            return str(metadata['lang'])

        supported_langs = self.config.supported_langs if self.config else ["zh"]

        for lang in supported_langs:
            suffix = f".{lang}"
            if base_filename.endswith(suffix):
                return lang

        if "." in base_filename:
            parts = base_filename.split(".")
            possible_lang = parts[-1]
            if len(possible_lang) == 2 and possible_lang.isalpha():
                return possible_lang.lower()

        return self.config.default_lang if self.config else "zh"

    def _strip_lang_suffix(self, base_filename: str) -> str:
        """去除文件名中的语言后缀"""
        supported_langs = self.config.supported_langs if self.config else ["zh"]

        for lang in supported_langs:
            suffix = f".{lang}"
            if base_filename.endswith(suffix):
                return base_filename[:-len(suffix)]

        if "." in base_filename:
            parts = base_filename.split(".")
            if len(parts) > 1:
                possible_lang = parts[-1]
                if len(possible_lang) == 2 and possible_lang.isalpha():
                    return ".".join(parts[:-1])

        return base_filename

    def _build_url(self, url_path: str, is_index: bool, lang: str) -> str:
        """构建页面URL，考虑语言子目录"""
        url = "/"

        if is_index:
            if url_path == 'index.md':
                url = f"/{lang}/"
            else:
                dir_part = url_path.rsplit('/', 1)[0] if '/' in url_path else ''
                if dir_part:
                    url = f"/{lang}/{dir_part}/"
                else:
                    url = f"/{lang}/"
        else:
            page_base = url_path.replace('.md', '')
            url = f"/{lang}/{page_base}/"

        return url.replace('//', '/')

    def get_page_translations(self, page: Page) -> List[Dict[str, str]]:
        """获取页面的其他语言版本链接"""
        translations = []
        rel_path = page.path
        filename = os.path.basename(rel_path)
        base_with_md = filename
        dir_part = os.path.dirname(rel_path)

        clean_base = self._strip_lang_suffix(os.path.splitext(filename)[0])

        supported_langs = self.all_langs or (self.config.supported_langs if self.config else ["zh"])

        for lang in supported_langs:
            if lang == page.lang:
                translations.append({
                    'lang': lang,
                    'url': page.url,
                    'is_current': True
                })
                continue

            possible_filenames = [
                f"{clean_base}.{lang}.md",
            ]

            for pf in possible_filenames:
                possible_path = os.path.join(dir_part, pf) if dir_part else pf
                abs_possible = os.path.join(self.source_dir, possible_path)
                if os.path.exists(abs_possible):
                    target_url = f"/{lang}/"
                    if not (clean_base == 'index' and dir_part == ''):
                        if clean_base == 'index':
                            target_url = f"/{lang}/{dir_part}/" if dir_part else f"/{lang}/"
                        else:
                            if dir_part:
                                target_url = f"/{lang}/{dir_part}/{clean_base}/"
                            else:
                                target_url = f"/{lang}/{clean_base}/"
                    target_url = target_url.replace('//', '/')

                    translations.append({
                        'lang': lang,
                        'url': target_url,
                        'is_current': False
                    })
                    break

        return translations

    def _build_navigation(self):
        """构建导航结构"""
        nav_tree: Dict[str, Any] = {'_children': {}}

        for page in self.pages:
            if page.is_draft and not self.include_drafts:
                continue
            if page.url == f"/{page.lang}/" or page.url == '/':
                continue

            url_for_nav = page.url
            if url_for_nav.startswith(f"/{page.lang}/"):
                rest = url_for_nav[len(f"/{page.lang}/"):]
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

        self.nav_items = self._build_nav_items(nav_tree['_children'], f"/{self.config.default_lang}/")

    def _build_nav_items(self, nav_tree: Dict, parent_url: str) -> List[NavItem]:
        """递归构建导航项"""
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

            child_items = self._build_nav_items(children, url)

            nav_item = NavItem(
                title=title,
                url=url,
                children=child_items
            )
            items.append(nav_item)

        return items

    def _build_tags(self):
        """构建标签索引"""
        self.tags = {}
        for page in self.pages:
            if page.is_draft and not self.include_drafts:
                continue
            for tag in page.tags:
                if tag not in self.tags:
                    self.tags[tag] = []
                self.tags[tag].append(page)

    def _collect_langs_and_tags(self):
        """收集所有语言和标签"""
        langs_set = set()
        for page in self.pages:
            if not page.is_draft or self.include_drafts:
                langs_set.add(page.lang)
        self.all_langs = sorted(langs_set)

        self.all_tags = sorted(self.tags.keys())

    def get_breadcrumb(self, page: Page) -> List[Dict[str, str]]:
        """获取面包屑导航"""
        breadcrumb = [{'title': '首页', 'url': f"/{page.lang}/"}]

        url_for_parse = page.url
        prefix = f"/{page.lang}/"
        if url_for_parse.startswith(prefix):
            rest = url_for_parse[len(prefix):]
        else:
            rest = url_for_parse.lstrip('/')

        parts = rest.rstrip('/').split('/') if rest else []

        current_path = f"/{page.lang}"
        for i, part in enumerate(parts):
            current_path += '/' + part
            url = current_path + '/'

            title = None
            for p in self.pages:
                if p.url.rstrip('/') == current_path.rstrip('/'):
                    title = p.title
                    break

            if title is None:
                title = part.replace('-', ' ').replace('_', ' ').title()

            if i < len(parts) - 1 or not page.is_index:
                breadcrumb.append({'title': title, 'url': url})

        if page.url != f"/{page.lang}/":
            last = breadcrumb[-1] if breadcrumb else None
            if not last or not (last['url'].rstrip('/') == page.url.rstrip('/') and last['title'] == page.title):
                breadcrumb.append({'title': page.title, 'url': page.url})

        return breadcrumb

    def resolve_wiki_link(self, link_text: str, current_lang: str = None) -> Optional[str]:
        """解析[[page-name]]格式的站内链接"""
        target = link_text.strip()
        lang = current_lang or self.config.default_lang

        for page in self.pages:
            if page.title.lower() == target.lower() and page.lang == lang:
                return page.url

        target_slug = target.lower().replace(' ', '-')
        for page in self.pages:
            page_parts = page.url.strip('/').split('/')
            page_slug = page_parts[-1] if page_parts else ''
            if page_slug.lower() == target_slug.lower() and page.lang == lang:
                return page.url

        for page in self.pages:
            if target.lower() in page.title.lower() and page.lang == lang:
                return page.url

        for page in self.pages:
            if page.title.lower() == target.lower():
                return page.url

        return None
