# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.
"""
from json import dumps
from re import DOTALL, compile as re_compile, escape
from threading import RLock


def _compile_pattern(pattern):
    """把 CDP 的 urlPattern 转成正则，支持 * 和 ? 通配符。"""
    if not pattern or pattern == '*':
        return re_compile('.*', DOTALL)
    parts = []
    i = 0
    length = len(pattern)
    while i < length:
        char = pattern[i]
        if char == '*':
            parts.append('.*')
        elif char == '?':
            parts.append('.')
        elif char == '\\' and i + 1 < length:
            i += 1
            parts.append(escape(pattern[i]))
        else:
            parts.append(escape(char))
        i += 1
    return re_compile(''.join(parts), DOTALL)


class _FetchConsumer(object):
    __slots__ = ('name', 'patterns', 'callback', 'auth_callback', 'handle_auth', 'priority', '_matchers')

    def __init__(self, name, patterns, callback, handle_auth=False, auth_callback=None, priority=10):
        self.name = name
        self.patterns = list(patterns or ())
        self.callback = callback
        self.auth_callback = auth_callback
        self.handle_auth = bool(handle_auth and auth_callback)
        self.priority = priority
        self._matchers = []
        for p in self.patterns:
            self._matchers.append((p.get('requestStage', 'Request'),
                                   p.get('resourceType'),
                                   _compile_pattern(p.get('urlPattern', '*'))))

    def matches(self, url, resource_type, stage):
        for p_stage, p_type, regex in self._matchers:
            if p_stage != stage:
                continue
            if p_type is not None and p_type != resource_type:
                continue
            if regex.fullmatch(url):
                return True
        return False


class FetchManager(object):
    """协调同一 CDP target 上的 Fetch 使用者，避免 enable/disable 和回调互相覆盖。

    同一 target 上可能同时存在 fulfill、代理认证、浏览器监听等 Fetch 使用者。
    Fetch 域每个 target 只能有一套 patterns，因此这里统一合并 patterns、
    分发 requestPaused 事件，并在最后一个使用者退出时才关闭 Fetch。
    """

    def __init__(self, owner):
        self._owner = owner
        self._consumers = {}
        self._lock = RLock()
        self._request_cb = False
        self._auth_cb = False
        self._applied = None

    @property
    def active(self):
        """是否有 Fetch 使用者。"""
        return bool(self._consumers)

    def add(self, name, patterns, callback, handle_auth=False, auth_callback=None, priority=10):
        """注册一个 Fetch 使用者，同名的旧使用者会被替换。"""
        with self._lock:
            self._consumers[name] = _FetchConsumer(name, patterns, callback, handle_auth,
                                                   auth_callback, priority)
            self._sync()
        return self

    def remove(self, name):
        """移除一个 Fetch 使用者，全部移除后关闭 Fetch。"""
        with self._lock:
            if self._consumers.pop(name, None) is None:
                return False
            self._sync()
            return True

    def reset(self):
        """连接断开时清空状态，不发送 CDP 命令。"""
        with self._lock:
            if self._request_cb:
                self._owner._remove_callback('Fetch.requestPaused', self._on_request_paused)
                self._request_cb = False
            if self._auth_cb:
                self._owner._remove_callback('Fetch.authRequired', self._on_auth_required)
                self._auth_cb = False
            self._consumers.clear()
            self._applied = None

    def _sync(self):
        consumers = sorted(self._consumers.values(), key=lambda c: c.priority)
        if not consumers:
            if self._request_cb:
                self._owner._remove_callback('Fetch.requestPaused', self._on_request_paused)
                self._request_cb = False
            if self._auth_cb:
                self._owner._remove_callback('Fetch.authRequired', self._on_auth_required)
                self._auth_cb = False
            if self._applied is not None:
                self._owner._run_cdp('Fetch.disable', _ignore=True)
                self._applied = None
            return

        if not self._request_cb:
            self._owner._set_callback('Fetch.requestPaused', self._on_request_paused)
            self._request_cb = True

        need_auth = any(c.handle_auth for c in consumers)
        if need_auth and not self._auth_cb:
            self._owner._set_callback('Fetch.authRequired', self._on_auth_required)
            self._auth_cb = True
        elif not need_auth and self._auth_cb:
            self._owner._remove_callback('Fetch.authRequired', self._on_auth_required)
            self._auth_cb = False

        patterns = []
        for consumer in consumers:
            patterns.extend(consumer.patterns)
        if not patterns:
            # CDP 里 patterns=[] 表示拦截所有请求，这里用永不匹配的模式表示“不拦截”
            patterns = [{'urlPattern': 'drissionpage://no-match'}]
        state = (dumps(patterns, sort_keys=True, ensure_ascii=False), need_auth)
        if state == self._applied:
            return
        self._owner._run_cdp('Fetch.enable', patterns=patterns,
                             handleAuthRequests=need_auth, _ignore=True)
        self._applied = state

    def _on_request_paused(self, **kwargs):
        request_id = kwargs.get('requestId')
        if not request_id:
            return
        stage = 'Response' if 'responseStatusCode' in kwargs or 'responseErrorReason' in kwargs else 'Request'
        request = kwargs.get('request') or {}
        url = request.get('url', '')
        resource_type = kwargs.get('resourceType')
        with self._lock:
            consumers = sorted(self._consumers.values(), key=lambda c: c.priority)
        for consumer in consumers:
            if consumer.matches(url, resource_type, stage):
                consumer.callback(**kwargs)
                return
        self._continue(request_id, stage)

    def _on_auth_required(self, **kwargs):
        request_id = kwargs.get('requestId')
        if not request_id:
            return
        with self._lock:
            consumers = [c for c in self._consumers.values() if c.handle_auth]
        for consumer in consumers:
            if consumer.auth_callback:
                consumer.auth_callback(**kwargs)
                return
        self._owner._run_cdp('Fetch.continueWithAuth', requestId=request_id,
                             authChallengeResponse={'response': 'Default'}, _ignore=True, _timeout=0)

    def _continue(self, request_id, stage):
        if stage == 'Response':
            self._owner._run_cdp('Fetch.continueResponse', requestId=request_id, _ignore=True, _timeout=0)
        else:
            self._owner._run_cdp('Fetch.continueRequest', requestId=request_id, _ignore=True, _timeout=0)
