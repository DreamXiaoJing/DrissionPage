# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.
"""
from pathlib import Path
from typing import Union, List, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .._pages.chromium_base import ChromiumBase


class ActionRecorder(object):
    _owner: 'ChromiumBase' = ...
    _records: List[Dict] = ...
    _running: bool = ...
    _script_id: Optional[str] = ...
    _start_url: Optional[str] = ...
    _last_action: float = ...
    _last_url: Optional[str] = ...

    def __init__(self, owner: ChromiumBase):
        """
        :param owner: 页面对象
        """
        ...

    @property
    def running(self) -> bool:
        """是否正在录制"""
        ...

    @property
    def records(self) -> List[Dict]:
        """已录制的动作列表"""
        ...

    @property
    def start_url(self) -> Optional[str]:
        """开始录制时的页面地址"""
        ...

    def start(self, clear: bool = False) -> ActionRecorder:
        """开始录制
        :param clear: 是否先清空之前录制的动作
        """
        ...

    def stop(self) -> ActionRecorder:
        """停止录制"""
        ...

    def clear(self) -> ActionRecorder:
        """清空已录制的动作"""
        ...

    def to_code(self, var: str = 'page', header: bool = False) -> str:
        """生成 DrissionPage 代码
        :param var: 生成的页面对象变量名
        :param header: 是否在开头生成创建浏览器的代码
        :return: 代码字符串
        """
        ...

    def save(self, path: Union[str, Path], var: str = 'page', header: bool = True) -> str:
        """把生成的代码保存到文件
        :param path: 文件路径
        :param var: 生成的页面对象变量名
        :param header: 是否在开头生成创建浏览器的代码
        :return: 文件路径
        """
        ...

    def __enter__(self) -> ActionRecorder:
        ...

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        ...

    def _on_binding(self, name: str = None, payload: str = None, **kwargs) -> None:
        ...

    def _on_frame_navigated(self, frame: dict = None, **kwargs) -> None:
        ...

    def _get_url(self) -> Optional[str]:
        ...
