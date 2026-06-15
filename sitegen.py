#!/usr/bin/env python3
"""Markdown静态站点生成器CLI"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sitegen.cli import main

if __name__ == "__main__":
    main()
