"""插件系统"""

import os
import sys
import importlib.util
from typing import Dict, Any, List, Callable, Optional
from dataclasses import dataclass, field


class Hooks:
    """钩子管理器"""

    def __init__(self):
        self._hooks: Dict[str, List[Callable]] = {
            'on_page_read': [],
            'on_before_render': [],
            'on_after_render': [],
            'on_build_complete': [],
        }

    def on_page_read(self, callback: Callable) -> None:
        """注册on_page_read钩子：在读取md文件后触发"""
        self._hooks['on_page_read'].append(callback)

    def on_before_render(self, callback: Callable) -> None:
        """注册on_before_render钩子：在渲染HTML前触发"""
        self._hooks['on_before_render'].append(callback)

    def on_after_render(self, callback: Callable) -> None:
        """注册on_after_render钩子：在渲染后触发"""
        self._hooks['on_after_render'].append(callback)

    def on_build_complete(self, callback: Callable) -> None:
        """注册on_build_complete钩子：在全站构建完成后触发"""
        self._hooks['on_build_complete'].append(callback)

    def trigger(self, hook_name: str, *args, **kwargs) -> Any:
        """触发钩子并返回最后一个钩子的返回值"""
        if hook_name not in self._hooks:
            return None
        result = None
        for callback in self._hooks[hook_name]:
            try:
                result = callback(*args, **kwargs)
                if result is not None and hook_name in ('on_page_read', 'on_before_render', 'on_after_render'):
                    if len(args) > 0:
                        args = (result,) + args[1:]
            except Exception as e:
                print(f"Plugin hook error [{hook_name}]: {e}")
        return result if len(self._hooks[hook_name]) > 0 else (args[0] if args else None)

    def get_callbacks(self, hook_name: str) -> List[Callable]:
        """获取指定钩子的所有回调"""
        return self._hooks.get(hook_name, [])


class PluginManager:
    """插件管理器"""

    def __init__(self, plugins_dir: Optional[str] = None):
        self.plugins_dir = plugins_dir
        self.hooks = Hooks()
        self._loaded_plugins: List[str] = []

    def load_plugins(self) -> List[str]:
        """加载_plugins目录下的所有插件"""
        if not self.plugins_dir or not os.path.exists(self.plugins_dir):
            return []

        self._loaded_plugins = []

        for filename in sorted(os.listdir(self.plugins_dir)):
            if not filename.endswith('.py') or filename.startswith('_'):
                continue

            filepath = os.path.join(self.plugins_dir, filename)
            plugin_name = os.path.splitext(filename)[0]

            try:
                spec = importlib.util.spec_from_file_location(f"sitegen_plugin_{plugin_name}", filepath)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                if hasattr(module, 'register') and callable(module.register):
                    module.register(self.hooks)
                    self._loaded_plugins.append(plugin_name)
                    print(f"Loaded plugin: {plugin_name}")
                else:
                    print(f"Warning: Plugin {plugin_name} has no register() function")

            except Exception as e:
                print(f"Error loading plugin {plugin_name}: {e}")

        return self._loaded_plugins

    def trigger_hook(self, hook_name: str, *args, **kwargs) -> Any:
        """触发钩子"""
        return self.hooks.trigger(hook_name, *args, **kwargs)

    @property
    def loaded_plugins(self) -> List[str]:
        """获取已加载的插件列表"""
        return self._loaded_plugins.copy()
