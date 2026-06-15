"""全文搜索索引生成"""

import os
import re
import json
import html
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class SearchIndexEntry:
    """搜索索引条目"""
    title: str
    url: str
    summary: str
    tags: List[str]
    lang: str = "zh"
    content: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'title': self.title,
            'url': self.url,
            'summary': self.summary,
            'tags': self.tags,
            'lang': self.lang
        }


class SearchIndexBuilder:
    """搜索索引构建器"""

    @staticmethod
    def strip_html(html_content: str) -> str:
        """去除HTML标签，返回纯文本"""
        text = re.sub(r'<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<style\b[^<]*(?:(?!<\/style>)<[^<]*)*<\/style>', '', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<[^>]+>', '', text)
        text = html.unescape(text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    @staticmethod
    def make_summary(html_content: str, max_length: int = 200) -> str:
        """生成摘要（去除HTML后截取前max_length字）"""
        plain_text = SearchIndexBuilder.strip_html(html_content)
        if len(plain_text) <= max_length:
            return plain_text
        return plain_text[:max_length] + '...'

    @staticmethod
    def build_index(pages: List[Any]) -> List[Dict[str, Any]]:
        """从页面列表构建搜索索引"""
        index = []
        for page in pages:
            if page.is_draft:
                continue
            entry = SearchIndexEntry(
                title=page.title,
                url=page.url,
                summary=SearchIndexBuilder.make_summary(page.html_content),
                tags=list(page.tags) if hasattr(page, 'tags') and page.tags else [],
                lang=getattr(page, 'lang', 'zh')
            )
            index.append(entry.to_dict())
        return index

    @staticmethod
    def save_index(index: List[Dict[str, Any]], output_dir: str, lang: str = "") -> str:
        """保存搜索索引到JSON文件"""
        os.makedirs(output_dir, exist_ok=True)
        if lang:
            filename = f'search_index_{lang}.json'
        else:
            filename = 'search_index.json'
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        print(f"Search index saved: {filepath} ({len(index)} pages)")
        return filepath

    @staticmethod
    def generate_search_page(output_dir: str, site_title: str,
                             all_tags: List[str] = None,
                             all_langs: List[str] = None,
                             default_lang: str = "zh") -> str:
        """生成search.html页面"""
        if all_tags is None:
            all_tags = []
        if all_langs is None:
            all_langs = [default_lang]

        search_page_html = SearchIndexBuilder._get_search_page_template(
            site_title=site_title,
            all_tags=all_tags,
            all_langs=all_langs,
            default_lang=default_lang
        )

        filepath = os.path.join(output_dir, 'search.html')
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(search_page_html)
        print(f"Search page generated: {filepath}")
        return filepath

    @staticmethod
    def _get_search_page_template(site_title: str, all_tags: List[str],
                                   all_langs: List[str], default_lang: str) -> str:
        """获取搜索页面模板"""
        tags_json = json.dumps(all_tags, ensure_ascii=False)
        langs_json = json.dumps(all_langs, ensure_ascii=False)

        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>搜索 - {site_title}</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <style>
        .search-container {{ max-width: 900px; margin: 0 auto; }}
        .search-box {{
            display: flex;
            gap: 1rem;
            margin-bottom: 2rem;
        }}
        .search-box input[type="text"] {{
            flex: 1;
            padding: 0.75rem 1rem;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1rem;
            outline: none;
            transition: border-color 0.2s;
        }}
        .search-box input[type="text"]:focus {{
            border-color: #2196f3;
        }}
        .search-box button {{
            padding: 0.75rem 1.5rem;
            background: #2196f3;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 1rem;
            cursor: pointer;
            transition: background 0.2s;
        }}
        .search-box button:hover {{
            background: #1976d2;
        }}
        .search-filters {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.75rem;
            margin-bottom: 2rem;
            padding: 1rem;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .filter-group {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            align-items: center;
        }}
        .filter-label {{
            font-weight: 500;
            color: #666;
            margin-right: 0.5rem;
        }}
        .filter-tag {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            background: #fff;
            border: 1px solid #e0e0e0;
            border-radius: 20px;
            cursor: pointer;
            font-size: 0.85rem;
            transition: all 0.2s;
            user-select: none;
        }}
        .filter-tag:hover {{
            border-color: #2196f3;
            color: #2196f3;
        }}
        .filter-tag.active {{
            background: #2196f3;
            color: white;
            border-color: #2196f3;
        }}
        .search-stats {{
            margin-bottom: 1rem;
            color: #666;
            font-size: 0.9rem;
        }}
        .search-results {{
            list-style: none;
            padding: 0;
        }}
        .search-result-item {{
            padding: 1.25rem 0;
            border-bottom: 1px solid #e0e0e0;
        }}
        .search-result-item:last-child {{
            border-bottom: none;
        }}
        .search-result-title {{
            font-size: 1.2rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
        }}
        .search-result-title a {{
            color: #1976d2;
            text-decoration: none;
        }}
        .search-result-title a:hover {{
            text-decoration: underline;
        }}
        .search-result-url {{
            color: #4caf50;
            font-size: 0.85rem;
            margin-bottom: 0.5rem;
            word-break: break-all;
        }}
        .search-result-summary {{
            color: #555;
            line-height: 1.6;
            margin-bottom: 0.5rem;
        }}
        .search-result-tags {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.3rem;
        }}
        .search-result-tags .tag {{
            font-size: 0.75rem;
        }}
        .highlight {{
            background: #fff59d;
            padding: 0 2px;
            border-radius: 2px;
            color: #d84315;
            font-weight: 500;
        }}
        .no-results {{
            text-align: center;
            padding: 3rem 1rem;
            color: #999;
        }}
        .no-results-icon {{
            font-size: 3rem;
            margin-bottom: 1rem;
        }}
        .search-lang-badge {{
            display: inline-block;
            padding: 0.1rem 0.5rem;
            background: #e3f2fd;
            color: #1976d2;
            border-radius: 4px;
            font-size: 0.75rem;
            margin-left: 0.5rem;
            vertical-align: middle;
        }}
    </style>
</head>
<body>
    <header class="site-header">
        <div class="container">
            <h1 class="site-title"><a href="/">{site_title}</a></h1>
            <nav class="site-nav">
                <ul class="nav-menu">
                    <li class="nav-item"><a href="/">首页</a></li>
                    <li class="nav-item"><a href="/tags/">标签</a></li>
                    <li class="nav-item"><a href="/search.html">🔍 搜索</a></li>
                </ul>
            </nav>
        </div>
    </header>

    <main class="site-main">
        <div class="container">
            <div class="content-wrapper">
                <article class="content">
                    <div class="search-container">
                        <h1 style="margin-bottom:1.5rem;">🔍 全站搜索</h1>
                        
                        <div class="search-box">
                            <input type="text" id="searchInput" placeholder="输入关键词搜索..." autocomplete="off">
                            <button onclick="performSearch()">搜索</button>
                        </div>

                        <div class="search-filters">
                            <div class="filter-group">
                                <span class="filter-label">标签筛选:</span>
                                <span class="filter-tag" data-tag="" onclick="toggleTagFilter(this)">全部</span>
                                {''.join([f'<span class="filter-tag" data-tag="{tag}" onclick="toggleTagFilter(this)">{tag}</span>' for tag in all_tags])}
                            </div>
                            {f'''
                            <div class="filter-group">
                                <span class="filter-label">语言:</span>
                                {''.join([f'<span class="filter-tag {"active" if lang == default_lang else ""}" data-lang="{lang}" onclick="toggleLangFilter(this)">{lang}</span>' for lang in all_langs])}
                            </div>
                            ''' if len(all_langs) > 1 else ''}
                        </div>

                        <div class="search-stats" id="searchStats"></div>
                        <ul class="search-results" id="searchResults"></ul>
                    </div>
                </article>
            </div>
        </div>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>&copy; 2024 {site_title}. Powered by SiteGen.</p>
        </div>
    </footer>

    <script>
        let searchIndex = [];
        let activeTags = new Set();
        let activeLangs = new Set({json.dumps([default_lang] if len(all_langs) == 1 else [default_lang])});
        const ALL_TAGS = {tags_json};
        const ALL_LANGS = {langs_json};

        async function loadSearchIndex() {{
            try {{
                const response = await fetch('/search_index.json');
                searchIndex = await response.json();
                const urlParams = new URLSearchParams(window.location.search);
                const q = urlParams.get('q');
                if (q) {{
                    document.getElementById('searchInput').value = q;
                    performSearch();
                }}
            }} catch (e) {{
                console.error('Failed to load search index:', e);
                document.getElementById('searchResults').innerHTML =
                    '<div class="no-results"><div class="no-results-icon">⚠️</div><p>搜索索引加载失败</p></div>';
            }}
        }}

        function tokenize(text) {{
            if (!text) return [];
            const tokens = [];
            text = text.toLowerCase();
            const chineseRegex = /[\u4e00-\u9fa5]/g;
            const chineseChars = text.match(chineseRegex) || [];
            chineseChars.forEach(c => tokens.push(c));
            const wordRegex = /[a-z0-9]+/g;
            const words = text.match(wordRegex) || [];
            words.forEach(w => {{
                if (w.length >= 2) tokens.push(w);
            }});
            for (let i = 0; i < chineseChars.length - 1; i++) {{
                tokens.push(chineseChars[i] + chineseChars[i + 1]);
            }}
            for (let i = 0; i < chineseChars.length - 2; i++) {{
                tokens.push(chineseChars[i] + chineseChars[i + 1] + chineseChars[i + 2]);
            }}
            return [...new Set(tokens)];
        }}

        function highlightText(text, keywords) {{
            if (!keywords.length || !text) return text;
            let result = text;
            const sortedKeywords = [...keywords].sort((a, b) => b.length - a.length);
            for (const kw of sortedKeywords) {{
                if (!kw) continue;
                const regex = new RegExp(kw.replace(/[.*+?^${{}}()|[\]\\\\]/g, '\\\\$&'), 'gi');
                result = result.replace(regex, match => `<span class="highlight">${{match}}</span>`);
            }}
            return result;
        }}

        function computeScore(entry, queryTokens, queryText) {{
            let score = 0;
            const titleLower = entry.title.toLowerCase();
            const summaryLower = entry.summary.toLowerCase();
            const tagsLower = entry.tags.map(t => t.toLowerCase());
            const queryLower = queryText.toLowerCase();

            if (titleLower.includes(queryLower)) {{
                score += 100;
            }}
            if (summaryLower.includes(queryLower)) {{
                score += 30;
            }}
            for (const tag of tagsLower) {{
                if (tag.includes(queryLower) || queryLower.includes(tag)) {{
                    score += 50;
                }}
            }}
            for (const token of queryTokens) {{
                const tokenLower = token.toLowerCase();
                if (titleLower.includes(tokenLower)) {{
                    score += 20;
                }}
                if (summaryLower.includes(tokenLower)) {{
                    score += 5;
                }}
                for (const tag of tagsLower) {{
                    if (tag.includes(tokenLower)) {{
                        score += 10;
                    }}
                }}
            }}
            return score;
        }}

        function performSearch() {{
            const query = document.getElementById('searchInput').value.trim();
            const resultsEl = document.getElementById('searchResults');
            const statsEl = document.getElementById('searchStats');

            if (!query && activeTags.size === 0 && activeLangs.size === 0) {{
                resultsEl.innerHTML = '<div class="no-results"><div class="no-results-icon">🔎</div><p>请输入关键词或选择筛选条件开始搜索</p></div>';
                statsEl.textContent = '';
                return;
            }}

            const queryTokens = tokenize(query);
            const queryKeywords = [...queryTokens];
            if (query && query.length >= 2) {{
                queryKeywords.push(query);
            }}

            let results = searchIndex.map(entry => {{
                return {{ ...entry, _score: computeScore(entry, queryTokens, query) }};
            }});

            if (query) {{
                results = results.filter(r => r._score > 0);
            }}
            if (activeTags.size > 0) {{
                results = results.filter(r => r.tags.some(t => activeTags.has(t)));
            }}
            if (activeLangs.size > 0 && activeLangs.size < ALL_LANGS.length) {{
                results = results.filter(r => activeLangs.has(r.lang));
            }}

            results.sort((a, b) => b._score - a._score);

            statsEl.textContent = `找到 ${{results.length}} 条结果`;

            if (results.length === 0) {{
                resultsEl.innerHTML = '<div class="no-results"><div class="no-results-icon">📭</div><p>没有找到匹配的内容</p><p style="font-size:0.9rem;margin-top:0.5rem;">试试其他关键词或调整筛选条件</p></div>';
                return;
            }}

            resultsEl.innerHTML = results.map(entry => `
                <li class="search-result-item">
                    <div class="search-result-title">
                        <a href="${{entry.url}}">${{highlightText(entry.title, queryKeywords)}}</a>
                        ${{ALL_LANGS.length > 1 ? `<span class="search-lang-badge">${{entry.lang}}</span>` : ''}}
                    </div>
                    <div class="search-result-url">${{entry.url}}</div>
                    <div class="search-result-summary">${{highlightText(entry.summary, queryKeywords)}}</div>
                    ${{entry.tags.length > 0 ? `
                        <div class="search-result-tags">
                            ${{entry.tags.map(t => `<a href="/tags/${{t}}/" class="tag">${{t}}</a>`).join('')}}
                        </div>
                    ` : ''}}
                </li>
            `).join('');
        }}

        function toggleTagFilter(el) {{
            const tag = el.dataset.tag;
            if (tag === '') {{
                activeTags.clear();
                document.querySelectorAll('.filter-tag[data-tag]').forEach(t => {{
                    if (t.dataset.tag !== '') t.classList.remove('active');
                }});
                el.classList.add('active');
            }} else {{
                const allTag = document.querySelector('.filter-tag[data-tag=""]');
                allTag.classList.remove('active');
                if (activeTags.has(tag)) {{
                    activeTags.delete(tag);
                    el.classList.remove('active');
                    if (activeTags.size === 0) {{
                        allTag.classList.add('active');
                    }}
                }} else {{
                    activeTags.add(tag);
                    el.classList.add('active');
                }}
            }}
            performSearch();
        }}

        function toggleLangFilter(el) {{
            const lang = el.dataset.lang;
            if (activeLangs.has(lang)) {{
                if (activeLangs.size > 1) {{
                    activeLangs.delete(lang);
                    el.classList.remove('active');
                }}
            }} else {{
                activeLangs.add(lang);
                el.classList.add('active');
            }}
            performSearch();
        }}

        document.getElementById('searchInput').addEventListener('keydown', function(e) {{
            if (e.key === 'Enter') {{
                performSearch();
            }}
        }});
        document.getElementById('searchInput').addEventListener('input', function() {{
            clearTimeout(this._searchTimer);
            this._searchTimer = setTimeout(performSearch, 200);
        }});
        document.querySelector('.filter-tag[data-tag=""]').classList.add('active');
        loadSearchIndex();
    </script>
</body>
</html>
'''
