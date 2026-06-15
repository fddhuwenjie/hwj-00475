"""命令行接口"""

import sys
import os
import argparse
import shutil
import http.server
import socketserver
import threading
import time
import re
from datetime import datetime
from pathlib import Path

from .generator import SiteGenerator


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        prog='sitegen',
        description='Markdown静态站点生成器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
命令示例:
  python sitegen.py build              # 构建站点
  python sitegen.py build --theme dark # 使用暗色主题
  python sitegen.py build --drafts     # 包含草稿
  python sitegen.py serve --port 8000  # 启动预览服务器
  python sitegen.py clean              # 清理输出目录
  python sitegen.py new "文章标题"     # 创建新文章
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    build_parser = subparsers.add_parser('build', help='构建站点')
    build_parser.add_argument('--theme', default='default',
                              choices=['default', 'dark', 'minimal'],
                              help='主题 (default/dark/minimal)')
    build_parser.add_argument('--drafts', action='store_true',
                              help='包含草稿文件')
    build_parser.add_argument('--watch', action='store_true',
                              help='监控文件变化自动重建')
    build_parser.add_argument('--source', default='.',
                              help='源文件目录 (默认: 当前目录)')
    build_parser.add_argument('--output', default='_site',
                              help='输出目录 (默认: _site)')

    serve_parser = subparsers.add_parser('serve', help='启动本地预览服务器')
    serve_parser.add_argument('--port', type=int, default=8000,
                              help='端口号 (默认: 8000)')
    serve_parser.add_argument('--theme', default='default',
                              choices=['default', 'dark', 'minimal'],
                              help='主题 (default/dark/minimal)')
    serve_parser.add_argument('--drafts', action='store_true',
                              help='包含草稿文件')
    serve_parser.add_argument('--source', default='.',
                              help='源文件目录 (默认: 当前目录)')
    serve_parser.add_argument('--output', default='_site',
                              help='输出目录 (默认: _site)')

    clean_parser = subparsers.add_parser('clean', help='清理输出目录')
    clean_parser.add_argument('--output', default='_site',
                              help='输出目录 (默认: _site)')

    new_parser = subparsers.add_parser('new', help='创建新文章')
    new_parser.add_argument('title', help='文章标题')
    new_parser.add_argument('--dir', default='.',
                            help='文章目录 (默认: 当前目录)')
    new_parser.add_argument('--tags', default='',
                            help='标签，用逗号分隔')
    new_parser.add_argument('--draft', action='store_true',
                            help='标记为草稿')

    args = parser.parse_args()

    if args.command == 'build':
        cmd_build(args)
    elif args.command == 'serve':
        cmd_serve(args)
    elif args.command == 'clean':
        cmd_clean(args)
    elif args.command == 'new':
        cmd_new(args)
    else:
        parser.print_help()


def cmd_build(args):
    """build命令"""
    source_dir = os.path.abspath(args.source)
    output_dir = os.path.abspath(args.output)

    site_title = _get_site_title(source_dir)

    generator = SiteGenerator(
        source_dir=source_dir,
        output_dir=output_dir,
        theme=args.theme,
        include_drafts=args.drafts,
        site_title=site_title
    )

    generator.build()

    if args.watch:
        print("\nWatching for file changes... (Ctrl+C to stop)")
        watch_files(source_dir, output_dir, generator)


def cmd_serve(args):
    """serve命令"""
    source_dir = os.path.abspath(args.source)
    output_dir = os.path.abspath(args.output)

    site_title = _get_site_title(source_dir)

    generator = SiteGenerator(
        source_dir=source_dir,
        output_dir=output_dir,
        theme=args.theme,
        include_drafts=args.drafts,
        site_title=site_title
    )

    generator.build()

    print(f"\nStarting preview server on http://localhost:{args.port}")
    print("Watching for file changes... (Ctrl+C to stop)")

    server_thread = threading.Thread(target=run_server, args=(output_dir, args.port))
    server_thread.daemon = True
    server_thread.start()

    try:
        watch_files(source_dir, output_dir, generator)
    except KeyboardInterrupt:
        print("\nServer stopped.")


def cmd_clean(args):
    """clean命令"""
    output_dir = os.path.abspath(args.output)

    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
        print(f"Cleaned {output_dir}")
    else:
        print(f"Nothing to clean: {output_dir} does not exist")


def cmd_new(args):
    """new命令"""
    title = args.title
    target_dir = os.path.abspath(args.dir)

    slug = _slugify(title)
    today = datetime.now().strftime('%Y-%m-%d')

    tags_list = [t.strip() for t in args.tags.split(',') if t.strip()]

    os.makedirs(target_dir, exist_ok=True)

    filename = f"{slug}.md"
    filepath = os.path.join(target_dir, filename)

    if os.path.exists(filepath):
        print(f"Error: {filepath} already exists")
        return

    if tags_list:
        tags_yaml = '\n'.join([f'  - {tag}' for tag in tags_list])
        tags_line = f'tags:\n{tags_yaml}'
    else:
        tags_line = 'tags: []'

    content = f"""---
title: "{title}"
date: {today}
{tags_line}
draft: {'true' if args.draft else 'false'}
---

# {title}

在这里写下你的内容...

## 小标题

更多内容...
"""

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Created new post: {filepath}")


def _get_site_title(source_dir: str) -> str:
    """获取站点标题"""
    config_path = os.path.join(source_dir, 'sitegen.config')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.startswith('title='):
                        return line.strip().split('=', 1)[1]
        except Exception:
            pass
    return 'My Site'


def _slugify(text: str) -> str:
    """生成URL友好的slug"""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return text.strip('-')


def run_server(directory: str, port: int):
    """运行HTTP服务器"""
    os.chdir(directory)
    Handler = http.server.SimpleHTTPRequestHandler

    class QuietHandler(Handler):
        def log_message(self, format, *args):
            pass

    with socketserver.TCPServer(("", port), QuietHandler) as httpd:
        httpd.serve_forever()


def watch_files(source_dir: str, output_dir: str, generator: SiteGenerator):
    """监控文件变化"""
    file_mtimes = {}

    def get_all_files():
        files = {}
        for root, dirs, filenames in os.walk(source_dir):
            if '_templates' in root:
                pass
            if '_site' in root or root == output_dir:
                continue
            dirs[:] = [d for d in dirs if not d.startswith('_') and d != 'static']

            for filename in filenames:
                if filename.endswith('.md'):
                    filepath = os.path.join(root, filename)
                    try:
                        files[filepath] = os.path.getmtime(filepath)
                    except OSError:
                        pass

        template_dir = os.path.join(source_dir, '_templates')
        if os.path.exists(template_dir):
            for root, dirs, filenames in os.walk(template_dir):
                for filename in filenames:
                    if filename.endswith('.html'):
                        filepath = os.path.join(root, filename)
                        try:
                            files[filepath] = os.path.getmtime(filepath)
                        except OSError:
                            pass

        static_dir = os.path.join(source_dir, 'static')
        if os.path.exists(static_dir):
            for root, dirs, filenames in os.walk(static_dir):
                for filename in filenames:
                    filepath = os.path.join(root, filename)
                    try:
                        files[filepath] = os.path.getmtime(filepath)
                    except OSError:
                        pass

        return files

    file_mtimes = get_all_files()

    try:
        while True:
            time.sleep(1)
            current_mtimes = get_all_files()

            changed = False

            for filepath, mtime in current_mtimes.items():
                if filepath not in file_mtimes or file_mtimes[filepath] != mtime:
                    print(f"\nFile changed: {filepath}")
                    changed = True

            for filepath in file_mtimes:
                if filepath not in current_mtimes:
                    print(f"\nFile deleted: {filepath}")
                    changed = True

            if changed:
                print("Rebuilding site...")
                try:
                    generator.build()
                    print("Site rebuilt successfully!")
                except Exception as e:
                    print(f"Error rebuilding: {e}")
                file_mtimes = current_mtimes
                print("Watching for file changes... (Ctrl+C to stop)")

    except KeyboardInterrupt:
        print("\nStopped watching.")


if __name__ == '__main__':
    main()
