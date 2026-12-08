# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.

curl_cffi 兼容层：把请求层从 requests 切换到 curl_cffi，
默认启用浏览器 TLS / JA3 指纹伪装，同时保留 requests.Session 的常用接口形态。
"""
from collections.abc import MutableMapping

from curl_cffi.requests import Response
from curl_cffi.requests import Session as _CurlSession
from curl_cffi.requests.cookies import Cookies


DEFAULT_IMPERSONATE = 'chrome'


class CaseInsensitiveDict(MutableMapping):
    """大小写不敏感字典，行为与 requests.structures.CaseInsensitiveDict 一致。"""

    def __init__(self, data=None, **kwargs):
        self._store = {}
        if data is not None:
            self.update(data)
        if kwargs:
            self.update(kwargs)

    def __getitem__(self, key):
        return self._store[key.lower()][1]

    def __setitem__(self, key, value):
        self._store[key.lower()] = (key, value)

    def __delitem__(self, key):
        del self._store[key.lower()]

    def __iter__(self):
        return (original for original, _ in self._store.values())

    def __len__(self):
        return len(self._store)

    def lower_items(self):
        return ((key, value[1]) for key, value in self._store.items())

    def __repr__(self):
        return f'{self.__class__.__name__}({dict(self.lower_items())!r})'

    def copy(self):
        return self.__class__(self)


class Session(_CurlSession):
    """带 TLS 指纹伪装的会话，兼容 requests.Session 常用接口。

    默认使用 chrome 指纹；可通过 set.impersonate() 或 SessionOptions 切换。
    """

    def __init__(self, impersonate=DEFAULT_IMPERSONATE, **kwargs):
        self.impersonate = impersonate
        # requests.Session 的这两个属性在本项目中有读写，保留以免外部代码报错
        self.hooks = {}
        self.adapters = {}
        super().__init__(impersonate=impersonate, **kwargs)

    def request(self, method, url, **kwargs):
        kwargs.setdefault('impersonate', self.impersonate)
        return super().request(method, url, **kwargs)

    def mount(self, url, adapter):
        """requests 兼容接口：curl_cffi 无适配器概念，仅记录，不生效。"""
        self.adapters[url] = adapter


def get_apparent_encoding(content):
    """从字节内容推断编码，替代 requests 的 Response.apparent_encoding。"""
    if not content:
        return 'utf-8'
    try:
        from charset_normalizer import from_bytes
        best = from_bytes(content).best()
        if best and best.encoding:
            return best.encoding
    except ImportError:
        pass
    return 'utf-8'


def iter_cookies(cookies):
    """兼容 requests.CookieJar 与 curl_cffi.Cookies 的迭代。"""
    if isinstance(cookies, Cookies):
        return iter(cookies.jar)
    return iter(cookies)
