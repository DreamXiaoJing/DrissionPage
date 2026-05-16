# -*- coding:utf-8 -*-
from .chromium import Chromium


class ChromiumContext(object):
    browser: Chromium = ...
    _context_id: str = ...

    def __init__(self, browser: Chromium, cid: str):
        ...
