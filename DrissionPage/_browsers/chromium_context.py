# -*- coding:utf-8 -*-
class ChromiumContext(object):
    def __init__(self, browser, cid):
        self.browser = browser
        self._context_id = cid
