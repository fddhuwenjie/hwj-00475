"""简单的YAML front-matter解析器"""

import re
from typing import Dict, Any, Tuple


def parse_front_matter(text: str) -> Tuple[Dict[str, Any], str]:
    """解析YAML front-matter，返回(元数据, 剩余内容)"""
    if not text.startswith('---'):
        return {}, text

    lines = text.split('\n')
    if lines[0].strip() != '---':
        return {}, text

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end_idx = i
            break

    if end_idx is None:
        return {}, text

    yaml_lines = lines[1:end_idx]
    yaml_text = '\n'.join(yaml_lines)
    content = '\n'.join(lines[end_idx + 1:])

    metadata = _parse_simple_yaml(yaml_text)
    return metadata, content


def _parse_simple_yaml(yaml_text: str) -> Dict[str, Any]:
    """简单的YAML解析器，支持基本的键值对、列表和嵌套对象"""
    result = {}
    lines = yaml_text.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip().startswith('#'):
            i += 1
            continue

        stripped = line.rstrip()

        if ':' in stripped and not stripped.strip().startswith('-'):
            key, _, value = stripped.partition(':')
            key = key.strip()
            value = value.strip()

            if value == '':
                nested, i = _parse_nested_yaml(lines, i + 1)
                result[key] = nested
            elif value.startswith('[') and value.endswith(']'):
                result[key] = _parse_inline_list(value)
            elif value.startswith("'") and value.endswith("'"):
                result[key] = value[1:-1]
            elif value.startswith('"') and value.endswith('"'):
                result[key] = value[1:-1]
            elif value.lower() == 'true':
                result[key] = True
            elif value.lower() == 'false':
                result[key] = False
            elif _is_number(value):
                result[key] = _convert_number(value)
            else:
                result[key] = value
        elif stripped.strip().startswith('- '):
            list_items, i = _parse_yaml_list(lines, i)
            if not result:
                result = list_items
            else:
                last_key = list(result.keys())[-1]
                if isinstance(result[last_key], list):
                    result[last_key].extend(list_items)
                else:
                    result[last_key] = list_items

        i += 1

    return result


def _parse_nested_yaml(lines, start_idx):
    """解析嵌套的YAML结构"""
    result = {}
    i = start_idx
    base_indent = None

    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip().startswith('#'):
            i += 1
            continue

        current_indent = len(line) - len(line.lstrip())

        if base_indent is None:
            base_indent = current_indent
        elif current_indent < base_indent:
            i -= 1
            break

        stripped = line.strip()

        if stripped.startswith('- '):
            list_items, i = _parse_yaml_list(lines, i)
            if result:
                last_key = list(result.keys())[-1]
                result[last_key] = list_items
            else:
                return list_items, i
            continue

        if ':' in stripped:
            key, _, value = stripped.partition(':')
            key = key.strip()
            value = value.strip()

            if value == '':
                nested, i = _parse_nested_yaml(lines, i + 1)
                result[key] = nested
            elif value.startswith('[') and value.endswith(']'):
                result[key] = _parse_inline_list(value)
            elif value.startswith("'") and value.endswith("'"):
                result[key] = value[1:-1]
            elif value.startswith('"') and value.endswith('"'):
                result[key] = value[1:-1]
            elif value.lower() == 'true':
                result[key] = True
            elif value.lower() == 'false':
                result[key] = False
            elif _is_number(value):
                result[key] = _convert_number(value)
            else:
                result[key] = value

        i += 1

    return result, i


def _parse_yaml_list(lines, start_idx):
    """解析YAML列表"""
    items = []
    i = start_idx
    base_indent = None

    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip().startswith('#'):
            i += 1
            continue

        current_indent = len(line) - len(line.lstrip())

        if base_indent is None:
            base_indent = current_indent
        elif current_indent < base_indent:
            i -= 1
            break

        stripped = line.strip()

        if stripped.startswith('- '):
            item_text = stripped[2:].strip()
            if item_text == '':
                nested, i = _parse_nested_yaml(lines, i + 1)
                items.append(nested)
            elif ':' in item_text and not (item_text.startswith("'") or item_text.startswith('"')):
                key, _, value = item_text.partition(':')
                key = key.strip()
                value = value.strip()
                item_dict = {}
                if value == '':
                    nested, i = _parse_nested_yaml(lines, i + 1)
                    item_dict[key] = nested
                else:
                    item_dict[key] = _parse_scalar(value)
                items.append(item_dict)
            else:
                items.append(_parse_scalar(item_text))
        else:
            break

        i += 1

    return items, i


def _parse_inline_list(value):
    """解析内联列表 [a, b, c]"""
    content = value[1:-1].strip()
    if not content:
        return []
    items = [item.strip() for item in content.split(',')]
    return [_parse_scalar(item) for item in items]


def _parse_scalar(value):
    """解析标量值"""
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    if value.lower() == 'true':
        return True
    if value.lower() == 'false':
        return False
    if _is_number(value):
        return _convert_number(value)
    return value


def _is_number(value):
    """检查是否是数字"""
    try:
        float(value)
        return True
    except ValueError:
        return False


def _convert_number(value):
    """转换数字"""
    if '.' in value:
        return float(value)
    return int(value)
