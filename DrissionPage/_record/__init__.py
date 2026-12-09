# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn/DrissionRecord
@Copyright: (c) 2025 by g1879, Inc. All Rights Reserved.
"""
# 本包为 DrissionRecord 2.0.2 的内置源码，随 DrissionPage 分发，避免外部依赖。
from .recorder import Recorder
from .header import Col

__version__ = '2.0.2'


def CellStyle():
    from .cell_style import CellStyle
    return CellStyle()
