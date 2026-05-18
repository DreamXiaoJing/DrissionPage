# -*- coding:utf-8 -*-
from .chromium import Chromium
from .._functions.cookies import CookiesList
from .._pages.chromium_tab import ChromiumTab


class ChromiumContext(object):
    browser: Chromium = ...
    _context_id: str = ...

    def __init__(self, browser: Chromium, cid: str):
        """
        :param browser:
        :param cid:
        """
        ...

    def cookies(self, all_info=False) -> CookiesList:
        """"""
        ...

    def new_tab(self) -> ChromiumTab:
        ...

    def close(self) -> None:
        """"""
        ...
