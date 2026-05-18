# -*- coding:utf-8 -*-
from .._functions.cookies import CookiesList


class ChromiumContext(object):
    def __init__(self, browser, cid):
        self.browser = browser
        self._context_id = cid
        self._set = None

    def cookies(self, all_info=False):
        cks = self.browser._run_cdp('Storage.getCookies', browserContextId=self._context_id)['cookies']
        r = cks if all_info else [{'name': c['name'], 'value': c['value'], 'domain': c['domain']} for c in cks]
        return CookiesList(r)

    def new_tab(self, url=None, new_window=False, background=False, hidden=False):
        return self.browser._new_tab(url=url, new_window=new_window, background=background,
                                     hidden=hidden, context_id=self._context_id)

    def close(self):
        self.browser._run_cdp('Target.disposeBrowserContext', browserContextId=self._context_id)
