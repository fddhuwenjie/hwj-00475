"""站点结构管理"""

import os
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .markdown_parser import MarkdownParser
from .frontmatter import parse_front_matter
from .highlighter import SyntaxHighlighter
from .toc import generate_toc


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


@dataclass
class NavItem:
    """导航项"""
    title: str
    url: str
    children: List['NavItem'] = field(default_factory=list)


class Site:
    """站点管理器"""

    def __init__(self, source_dir: str, output_dir: str, include_drafts: bool = False):
        self.source_dir = os.path.abspath(source_dir)
        self.output_dir = os.path.abspath(output_dir)
        self.include_drafts = include_drafts
        self.pages: List[Page] = []
        self.pages_by_url: Dict[str, Page] = {}
        self.tags: Dict[str, List[Page]] = {}
        self.nav_items: List[NavItem] = []
        self.parser = MarkdownParser()
        self.highlighter = SyntaxHighlighter()

    def build(self):
        """构建站点"""
        self._collect_pages()
        self._build_navigation()
        self._build_tags()

    def _collect_pages(self):
        """收集所有页面"""
        self.pages = []
        self.pages_by_url = {}

        for root, dirs, files in os.walk(self.source_dir):
            if '_templates' in root or 'static' in root or '_site' in root:
                continue

            dirs[:] = [d for d in dirs if not d.startswith('_') and d != 'static']

            for filename in files:
                if filename.endswith('.md'):
                    filepath = os.path.join(root, filename)
                    page = self._load_page(filepath)
                    if page and (not page.is_draft or self.include_drafts):
                        self.pages.append(page)
                        self.pages_by_url[page.url] = page

        self.pages.sort(key=lambda p: p.url)

    def _load_page(self, filepath: str) -> Optional[Page]:
        """加载单个页面"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            metadata, md_content = parse_front_matter(content)

            rel_path = os.path.relpath(filepath, self.source_dir)
            url_path = rel_path.replace(os.sep, '/')

            is_index = os.path.basename(filepath) == 'index.md'

            if is_index:
                if url_path == 'index.md':
                    url = '/'
                else:
                    url = '/' + url_path.replace('index.md', '')
            else:
                url = '/' + url_path.replace('.md', '/')

            title = metadata.get('title', os.path.splitext(os.path.basename(filepath))[0])
            is_draft = metadata.get('draft', False)
            tags = metadata.get('tags', [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(',')]
            date = metadata.get('date', None)

            html_content, headings = self.parser.parse(md_content)
            html_content = self.highlighter.highlight_code_blocks(html_content)

            toc_html = generate_toc(headings)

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
                is_index=is_index
            )

            return page
        except Exception as e:
            print(f"Error loading page {filepath}: {e}")
            return None

    def _build_navigation(self):
        """构建导航结构"""
        nav_tree: Dict[str, Any] = {'_children': {}}

        for page in self.pages:
            if page.is_draft and not self.include_drafts:
                continue

            if page.url == '/':
                continue

            parts = page.url.strip('/').split('/')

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

        self.nav_items = self._build_nav_items(nav_tree['_children'], '/')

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
                url = parent_url + key + '/'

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

    def get_breadcrumb(self, page: Page) -> List[Dict[str, str]]:
        """获取面包屑导航"""
        breadcrumb = [{'title': '首页', 'url': '/'}]

        parts = page.url.strip('/').split('/')

        current_path = ''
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

        if page.is_index and len(parts) > 0:
            pass
        elif not page.is_index:
            pass

        if page.url != '/':
            last = breadcrumb[-1]
            if last['url'].rstrip('/') == page.url.rstrip('/') and last['title'] == page.title:
                pass
            else:
                breadcrumb.append({'title': page.title, 'url': page.url})

        return breadcrumb

    def resolve_wiki_link(self, link_text: str) -> Optional[str]:
        """解析[[page-name]]格式的站内链接"""
        target = link_text.strip()

        for page in self.pages:
            if page.title.lower() == target.lower():
                return page.url

        target_slug = target.lower().replace(' ', '-')
        for page in self.pages:
            page_slug = page.url.strip('/').split('/')[-1]
            if page_slug.lower() == target_slug.lower():
                return page.url

        for page in self.pages:
            if target.lower() in page.title.lower():
                return page.url

        return None
