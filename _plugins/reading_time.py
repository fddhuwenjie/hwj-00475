"""阅读时间估算插件
按中文300字/分钟计算，英文按200词/分钟计算
通过on_page_read钩子注入reading_time模板变量
"""

import re


def register(hooks):
    """注册插件钩子"""
    hooks.on_page_read(calculate_reading_time)


def calculate_reading_time(page):
    """计算文章预估阅读时间并注入模板变量"""
    if not page or not hasattr(page, 'content'):
        return page

    text = page.content or ''

    chinese_chars = len(re.findall(r'[\u4e00-\u9fa5]', text))

    english_text = re.sub(r'[\u4e00-\u9fa5]', ' ', text)
    english_words = len(re.findall(r'[a-zA-Z]+', english_text))

    chinese_minutes = chinese_chars / 300.0
    english_minutes = english_words / 200.0

    total_minutes = chinese_minutes + english_minutes

    if total_minutes < 1:
        reading_time = "约1分钟阅读"
    elif total_minutes < 60:
        reading_time = f"约{max(1, int(round(total_minutes)))}分钟阅读"
    else:
        hours = int(total_minutes // 60)
        mins = int(round(total_minutes % 60))
        if mins == 0:
            reading_time = f"约{hours}小时阅读"
        else:
            reading_time = f"约{hours}小时{mins}分钟阅读"

    if not hasattr(page, 'metadata'):
        page.metadata = {}

    page.metadata['reading_time'] = reading_time
    page.metadata['reading_minutes'] = max(1, int(round(total_minutes)))
    page.reading_time = reading_time
    page.reading_minutes = max(1, int(round(total_minutes)))

    return page
