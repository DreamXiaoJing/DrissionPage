# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.
"""
from base64 import b64decode, b64encode
from collections.abc import Mapping
from json import dumps, loads
from pathlib import Path
from re import compile as re_compile, I
from time import sleep

from .http import CaseInsensitiveDict
from .cookies_setter import SessionCookiesSetter, CookiesSetter, BrowserCookiesSetter, ChromiumTabCookiesSetter
from .perm_setter import BrowserPermSetter
from .._functions.settings import Settings as _S
from .._functions.tools import show_or_hide_browser
from .._functions.web import format_headers
from ..errors import ElementLostError, JavaScriptError

_CHARSET_RE = re_compile(r'charset\s*=\s*["\']?([^\s;"\']+)', I)
_HTML_RE = re_compile(r'^\s*(?:<!doctype\s+html\b|<html[\s>]|<head[\s>]|<body[\s>]|<[a-z][\w:.-]*[\s/>])', I)
_TEXT_TYPES = ('text/', 'application/xml', 'application/javascript', 'image/svg+xml')
_FILE_EXISTS_MODES = {'rename': 'rename', 'overwrite': 'overwrite', 'skip': 'skip',
                      'r': 'rename', 'o': 'overwrite', 's': 'skip'}


def _check_file_exists_mode(mode):
    """规范化并校验下载文件已存在时的处理方式。"""
    mode = _FILE_EXISTS_MODES.get(mode, mode)
    if mode not in _FILE_EXISTS_MODES:
        raise ValueError(_S._lang.joinn(_S._lang.INCORRECT_VAL_, 'mode',
                                        ALLOW_VAL="', '".join(_FILE_EXISTS_MODES.keys()), CURR_VAL=mode))
    return mode


def _get_charset(content_type):
    m = _CHARSET_RE.search(content_type)
    return m.group(1) if m else None


def _header_value(headers, name):
    """从 CDP 响应头列表中取指定头的值，不存在返回空字符串。"""
    name = name.lower()
    return next((h.get('value', '') for h in headers if h.get('name', '').lower() == name), '')


def _body_to_bytes(body, charset):
    """把 str、bytes、bytearray、dict、list、tuple 统一转成 bytes。"""
    if isinstance(body, (dict, list, tuple)):
        body = dumps(body, ensure_ascii=False)
    if isinstance(body, str):
        return body.encode(charset)
    if isinstance(body, bytearray):
        return bytes(body)
    if isinstance(body, bytes):
        return body
    raise TypeError(f'body 只支持 str、bytes、dict、list，当前为 {type(body).__name__}')


def _add_charset(content_type, encoding):
    """给文本类 Content-Type 补上 charset，已是 UTF-8 的 JSON 保持原样。"""
    if _CHARSET_RE.search(content_type):
        return content_type
    lower = content_type.lower()
    media_type = lower.split(';', 1)[0].strip()
    if media_type.startswith(_TEXT_TYPES):
        return f'{content_type}; charset={encoding}'
    if 'json' in media_type:
        return content_type if encoding.lower().replace('_', '-') in ('utf-8', 'utf8') \
            else f'{content_type}; charset={encoding}'
    return content_type


def _guess_content_type(text):
    """根据文本内容推断 Content-Type。"""
    stripped = text.lstrip()
    if stripped[:1] in ('{', '['):
        try:
            loads(stripped)
        except ValueError:
            pass
        else:
            return 'application/json'
    lower = stripped.lower()
    if lower.startswith('<?xml'):
        return 'application/xml'
    if lower.startswith('<svg'):
        return 'image/svg+xml'
    if not lower or _HTML_RE.match(lower):
        return 'text/html'
    return 'text/plain'


def _make_fulfill_headers(headers):
    """把 dict / (name, value) 列表等格式统一成 [(name, value)]，并忽略 Content-Length。"""
    if headers is None:
        return []
    if isinstance(headers, Mapping):
        items = list(headers.items())
    elif isinstance(headers, (list, tuple)):
        items = []
        for h in headers:
            if isinstance(h, Mapping):
                if 'name' in h:
                    items.append((h['name'], h.get('value', '')))
                else:
                    raise ValueError(f'响应头格式不正确：{h!r}')
            elif isinstance(h, (list, tuple)) and len(h) == 2:
                items.append(h)
            else:
                raise ValueError(f'响应头格式不正确：{h!r}')
    else:
        raise ValueError(f'响应头只支持 dict 或 list，当前为 {type(headers).__name__}')
    return [(str(k), str(v)) for k, v in items if str(k).lower() != 'content-length']


class BaseSetter(object):
    def __init__(self, owner):
        self._owner = owner

    def NoneElement_value(self, value=None, on_off=True):
        self._owner._none_ele_return_value = on_off
        self._owner._none_ele_value = value

    def retry_times(self, times):
        self._owner.retry_times = times

    def retry_interval(self, interval):
        self._owner.retry_interval = interval

    def download_path(self, path):
        if path is None:
            path = '.'
        self._owner._download_path = str(Path(path).resolve())


class SessionPageSetter(BaseSetter):
    def __init__(self, owner):
        super().__init__(owner)
        self._cookies_setter = None

    @property
    def cookies(self):
        if self._cookies_setter is None:
            self._cookies_setter = SessionCookiesSetter(self._owner)
        return self._cookies_setter

    def download_path(self, path):
        super().download_path(path)
        if self._owner._downloader:
            self._owner._downloader.set.save_path(self._owner._download_path)

    def timeout(self, second):
        self._owner._timeout = second

    def encoding(self, encoding, set_all=True):
        if set_all:
            self._owner._encoding = encoding if encoding else None
        if self._owner.response:
            self._owner.response.encoding = encoding

    def headers(self, headers):
        self._owner._headers = CaseInsensitiveDict(format_headers(headers))

    def header(self, name, value):
        self._owner._headers[name] = value

    def user_agent(self, ua):
        self._owner._headers['user-agent'] = ua

    def proxies(self, http=None, https=None):
        self._owner.session.proxies = {'http': http, 'https': https}

    def auth(self, auth):
        self._owner.session.auth = auth

    def hooks(self, hooks):
        self._owner.session.hooks = hooks

    def params(self, params):
        self._owner.session.params = params

    def verify(self, on_off):
        self._owner.session.verify = on_off

    def cert(self, cert):
        self._owner.session.cert = cert

    def stream(self, on_off):
        """设置后续请求是否流式读取；curl_cffi 的 stream 是请求参数，不是 Session 属性。"""
        self._owner._stream = on_off
        self._owner._session_options.set_stream(on_off)

    def trust_env(self, on_off):
        self._owner.session.trust_env = on_off

    def max_redirects(self, times):
        self._owner.session.max_redirects = times

    def impersonate(self, browser):
        """设置 TLS 指纹伪装目标，传 None 或 False 关闭伪装。"""
        self._owner.session.impersonate = browser or None
        self._owner._session_options.set_impersonate(browser)

    def add_adapter(self, url, adapter):
        self._owner.session.mount(url, adapter)


class BrowserContextSetter(object):
    def __init__(self, owner):
        self._owner = owner
        self._perm_setter = None
        self._cookies_setter = None

    @property
    def perm(self):
        if self._perm_setter is None:
            self._perm_setter = BrowserPermSetter(self._owner,
                                                  None if self._owner._default_context else self._owner._context_id)
        return self._perm_setter

    @property
    def cookies(self):
        if self._cookies_setter is None:
            self._cookies_setter = BrowserCookiesSetter(self._owner)
        return self._cookies_setter


class BrowserBaseSetter(BaseSetter):
    def __init__(self, owner):
        super().__init__(owner)
        self._cookies_setter = None

    @property
    def load_mode(self):
        return LoadMode(self._owner)

    def timeouts(self, base=None, page_load=None, script=None):
        if base is not None:
            self._owner.timeouts.base = base

        if page_load is not None:
            self._owner.timeouts.page_load = page_load

        if script is not None:
            self._owner.timeouts.script = script


class BrowserSetter(BrowserContextSetter, BrowserBaseSetter):
    def auto_handle_alert(self, on_off=True, accept=True):
        self._owner._auto_handle_alert = None if on_off is None else accept if on_off else 'close'

    def download_path(self, path):
        super().download_path(path)
        self._owner._dl_mgr.set_path('browser', self._owner._download_path)

    def download_file_name(self, name=None, suffix=None):
        self._owner._dl_mgr.set_rename('browser', name, suffix)

    def when_download_file_exists(self, mode):
        self._owner._dl_mgr.set_file_exists('browser', _check_file_exists_mode(mode))


class ChromiumBaseSetter(BrowserBaseSetter):
    def __init__(self, owner):
        super().__init__(owner)
        self._mouse_trail = False
        self._real_response = None

    @property
    def real_response(self):
        """最近一次 fulfill() 真实响应模式命中的响应，dict 含 url、status、headers、body。

        headers 为 CDP 的 [{'name': ..., 'value': ...}] 列表；
        3xx、204、304、流式响应或请求失败时 body 为 None；
        body 回调抛出异常时 error 键保存该异常，响应按真实内容放行。
        """
        return self._real_response

    @property
    def scroll(self):
        return PageScrollSetter(self._owner.scroll)

    @property
    def cookies(self):
        if self._cookies_setter is None:
            self._cookies_setter = CookiesSetter(self._owner)
        return self._cookies_setter

    def headers(self, headers):
        self._owner._enable_domain('Network')
        self._owner._run_cdp('Network.setExtraHTTPHeaders', headers=format_headers(headers))

    def _capture_real_response(self, kwargs):
        """读取 Response 阶段暂停的真实响应，返回响应信息 dict，流式响应不读取 body。"""
        status = kwargs.get('responseStatusCode')
        headers = kwargs.get('responseHeaders') or []
        content_type = _header_value(headers, 'content-type')
        body = None
        if (not kwargs.get('responseErrorReason') and status not in (204, 304)
                and not (status and 300 <= status < 400)
                and kwargs.get('resourceType') != 'EventSource'
                and 'text/event-stream' not in content_type.lower()):
            r = self._owner._run_cdp('Fetch.getResponseBody', requestId=kwargs['requestId'], _ignore=True)
            if 'error' not in r:
                body = r.get('body') or ''
                body = b64decode(body) if r.get('base64Encoded') else body.encode('utf-8', 'replace')
        self._real_response = {'url': (kwargs.get('request') or {}).get('url'),
                               'status': status, 'headers': headers, 'body': body}
        return self._real_response

    def _fulfill_request(self, request_id, status, headers, body_b64):
        """用 CDP 响应头和已编码的 body 完成 Fetch.fulfillRequest。"""
        self._owner._run_cdp('Fetch.fulfillRequest', requestId=request_id,
                             responseCode=status or 200, responseHeaders=headers,
                             body=body_b64, _ignore=True)

    def fulfill(self, url_pattern, body=None, response_code=200, headers=None,
                content_type=None, encoding='utf-8'):
        """拦截匹配的请求：body 为 None 或函数时基于真实响应返回，否则伪造响应内容。

        body 为 None 时在 Response 阶段拦截，读取真实响应后原样放行，不发起额外请求。
        body 为函数时同样在 Response 阶段拦截，把真实响应 dict 传给函数，
        用返回值作为篡改后的 body；函数返回 None 时原样放行。
        最近一次真实响应可从 real_response 属性获取。
        body 不为 None 且不是函数时，在 Request 阶段拦截并立即返回指定内容，不发起真实网络请求，
        用于让页面在指定 URL 上就位（如安全校验页），随后可注入 JS 执行计算。
        匹配使用 CDP urlPattern 语法（支持 * 通配）。

        body 支持 str、bytes、dict、list：dict/list 会自动序列化为 JSON。
        未显式指定 Content-Type 时，会根据 body 自动推断（JSON、HTML、XML、文本等），
        并自动补充 charset。若 Content-Type 为 JSON 但 body 不是合法 JSON，会抛出 ValueError。

        :param url_pattern: CDP URL 匹配模式，如 '*security-check.html*'
        :param body: 返回内容，str、bytes、dict 或 list；为 None 时返回服务器真实响应；
                     为函数时接收真实响应 dict，返回篡改后的内容（None 表示不修改）
        :param response_code: HTTP 状态码，默认 200；body 为 None 或函数时不可指定
        :param headers: 响应头列表或 dict，默认根据 body 自动生成 Content-Type；
                        body 为 None 或函数时不可指定
        :param content_type: 显式指定 Content-Type，优先级高于 headers 中的值；
                             body 为 None 或函数时不可指定
        :param encoding: str 的编码方式，同时作为默认 charset，默认 utf-8
        :return: 当前 setter 对象
        """
        owner = self._owner
        if not isinstance(response_code, int) or not 100 <= response_code <= 599:
            raise ValueError(f'response_code 必须是 100~599 的整数，当前为 {response_code!r}')
        if content_type is not None and (not isinstance(content_type, str) or not content_type.strip()):
            raise ValueError(f'content_type 必须是非空字符串，当前为 {content_type!r}')

        if body is None or callable(body):
            if response_code != 200 or headers is not None or content_type is not None:
                raise ValueError('body 为 None 或函数时基于真实响应返回，不能同时指定 response_code、'
                                 'headers 或 content_type')

            def on_paused(**kwargs):
                request_id = kwargs.get('requestId')
                if not request_id:
                    return
                real = self._capture_real_response(kwargs)
                if callable(body) and real['body'] is not None:
                    try:
                        new_body = body(real)
                        if new_body is not None:
                            charset = _get_charset(_header_value(real['headers'], 'content-type')) or encoding
                            data = _body_to_bytes(new_body, charset)
                            # 真实 body 已解码，篡改后需去掉编码和长度相关的响应头
                            resp_headers = [h for h in real['headers']
                                            if h.get('name', '').lower()
                                            not in ('content-encoding', 'content-length', 'transfer-encoding')]
                            self._fulfill_request(request_id, real['status'], resp_headers,
                                                  b64encode(data).decode())
                            return
                    except Exception as e:
                        real['error'] = e
                owner._fetch._continue(request_id, 'Response')

            self._real_response = None
            owner._fetch.add('fulfill', [{'urlPattern': url_pattern, 'requestStage': 'Response'}],
                             on_paused, priority=0)
            return self

        json_checked = False
        if isinstance(body, (dict, list, tuple)):
            body_text = dumps(body, ensure_ascii=False)
            auto_type = 'application/json'
            json_checked = True
        elif isinstance(body, str):
            body_text = body
            auto_type = None
        elif isinstance(body, (bytes, bytearray)):
            body_text = None
            auto_type = None
        else:
            raise ValueError(f'body 只支持 str、bytes、dict、list，当前为 {type(body).__name__}')

        resp_headers = _make_fulfill_headers(headers)
        ct_index = next((i for i, (k, _) in enumerate(resp_headers) if k.lower() == 'content-type'), None)
        if content_type is None and ct_index is not None:
            content_type = resp_headers[ct_index][1]
        if content_type is None:
            if auto_type is not None:
                content_type = auto_type
            elif body_text is not None:
                content_type = _guess_content_type(body_text)
                json_checked = content_type == 'application/json'
            else:
                try:
                    content_type = _guess_content_type(bytes(body).decode(encoding))
                except (UnicodeDecodeError, LookupError):
                    content_type = 'application/octet-stream'
        content_type = content_type.strip()
        content_type = _add_charset(content_type, encoding)
        if ct_index is None:
            resp_headers.append(('Content-Type', content_type))
        else:
            resp_headers[ct_index] = (resp_headers[ct_index][0], content_type)

        charset = _get_charset(content_type) or encoding
        body = _body_to_bytes(body_text if body_text is not None else body, charset)

        # Content-Type 声明为 JSON 时校验内容，尽早发现格式错误（自动推断时已解析过）
        if 'json' in content_type.split(';', 1)[0].strip().lower() and not json_checked:
            try:
                loads(body.decode(charset))
            except (UnicodeDecodeError, LookupError, ValueError) as e:
                raise ValueError(f'body 不是合法的 JSON（charset={charset}）：{e}') from e

        encoded = b64encode(body).decode()
        resp_headers = [{'name': k, 'value': v} for k, v in resp_headers]

        def on_paused(**kwargs):
            request_id = kwargs.get('requestId')
            if not request_id:
                return
            # Fetch.enable 的 patterns 已按 url_pattern 过滤，无需再次匹配
            self._fulfill_request(request_id, response_code, resp_headers, encoded)

        # 用普通事件队列回调：immediate 回调会在接收线程执行，
        # 而其中调用 run_cdp 需等接收线程送回结果，会死锁
        owner._fetch.add('fulfill', [{'urlPattern': url_pattern, 'requestStage': 'Request'}],
                         on_paused, priority=0)
        return self

    def cancel_fulfill(self):
        """取消 fulfill() 设置的请求拦截。"""
        self._owner._fetch.remove('fulfill')
        return self

    def user_agent(self, ua, platform=None):
        keys = {'userAgent': ua}
        if platform:
            keys['platform'] = platform
        self._owner._run_cdp('Emulation.setUserAgentOverride', **keys)

    def _storage(self, item, value, is_local):
        """设置或删除一项 DOMStorage，value 为 False 时删除。"""
        self._owner.wait.doc_loaded()
        self._owner._enable_domain('DOMStorage')
        i = self._owner._run_cdp('Storage.getStorageKeyForFrame', frameId=self._owner._frame_id)['storageKey']
        storage_id = {'storageKey': i, 'isLocalStorage': is_local}
        if value is False:
            self._owner._run_cdp('DOMStorage.removeDOMStorageItem', storageId=storage_id, key=item)
        else:
            self._owner._run_cdp('DOMStorage.setDOMStorageItem', storageId=storage_id, key=item, value=value)
        self._owner.wait.doc_loaded()
        self._owner._disable_domain('DOMStorage')

    def session_storage(self, item, value):
        """设置或删除 sessionStorage 项，value 为 False 时删除。"""
        self._storage(item, value, False)

    def local_storage(self, item, value):
        """设置或删除 localStorage 项，value 为 False 时删除。"""
        self._storage(item, value, True)

    def upload_files(self, files):
        if not self._owner._upload_list:
            self._owner._set_callback('Page.fileChooserOpened', self._owner._onFileChooserOpened)
            self._owner._run_cdp('Page.setInterceptFileChooserDialog', enabled=True)

        if isinstance(files, str):
            files = files.split('\n')
        elif isinstance(files, Path):
            files = (files,)
        self._owner._upload_list = [str(Path(i).resolve()) for i in files]

    def auto_handle_alert(self, on_off=True, accept=True):
        self._owner._alert.auto = None if on_off is None else accept if on_off else 'close'

    def blocked_urls(self, urls):
        if not urls:
            urls = []
        elif isinstance(urls, str):
            urls = (urls,)
        if not isinstance(urls, (list, tuple)):
            raise ValueError(_S._lang.joinn(_S._lang.INCORRECT_TYPE_, 'urls',
                                            ALLOW_TYPE='str, list, tuple', CURR_VAL=urls))
        self._owner._enable_domain('Network')
        self._owner._run_cdp('Network.setBlockedURLs', urls=urls)

    def show_trail(self, on_off=True):
        if not self._mouse_trail:
            js = '''
             // 鼠标轨迹跟踪器 - 使用IIFE避免全局变量污染
            (function () {
              // 状态变量
              let enabled = false;
              let isDragging = false;

              // 配置参数
              const config = {
                size: 8,                           // 轨迹点大小
                color: 'rgba(255, 0, 0, 0.5)',    // 轨迹点颜色
                duration: 1000,                    // 轨迹点存在时间
                clickScale: 6,                     // 点击时放大倍数
                clickDuration: 500                 // 点击效果持续时间
              };

              const styleId = 'mouse-trail-style';

              // 添加CSS样式
              function addStyle() {
                if (document.getElementById(styleId)) return;
                const style = document.createElement('style');
                style.id = styleId;
                style.textContent = `
                  .mouse-trail-dot {
                    position: absolute;
                    width: ${config.size}px;
                    height: ${config.size}px;
                    background-color: ${config.color};
                    border-radius: 50%;
                    pointer-events: none;
                    z-index: 9999;
                    transition: transform 0.3s ease, opacity 0.3s ease;
                    opacity: 1;
                  }
                `;
                document.head.appendChild(style);
              }

              // 创建轨迹点
              function createDot(x, y, scale = 1) {
                const dot = document.createElement('div');
                dot.className = 'mouse-trail-dot';
                dot.style.left = `${x}px`;
                dot.style.top = `${y}px`;
                dot.style.transform = `translate(-50%, -50%) scale(${scale})`;
                document.body.appendChild(dot);

                // 淡出动画
                setTimeout(() => {
                  dot.style.opacity = '0';
                }, config.duration - 300);

                // 移除元素
                setTimeout(() => {
                  dot.remove();
                }, config.duration);

                return dot;
              }

              // 鼠标移动事件 - 创建普通轨迹点
              function onMove(e) {
                createDot(e.pageX, e.pageY);
              }

              // 鼠标按下事件 - 标记拖拽开始
              function onMouseDown(e) {
                isDragging = true;
                createDot(e.pageX, e.pageY, 1.5); // 拖拽开始点稍大
              }

              // 鼠标释放事件 - 标记拖拽结束
              function onMouseUp(e) {
                if (isDragging) {
                  createDot(e.pageX, e.pageY, 1.5); // 拖拽结束点稍大
                  isDragging = false;
                }
              }

              // 鼠标点击事件 - 创建放大轨迹点
              function onClick(e) {
                const dot = createDot(e.pageX, e.pageY, config.clickScale);
                // 点击后缩放动画
                setTimeout(() => {
                  dot.style.transform = `translate(-50%, -50%) scale(1)`;
                }, config.clickDuration);
              }

              // 全局API
              window.MouseTrail = {
                // 启用功能
                enable() {
                  if (enabled) return;
                  enabled = true;
                  addStyle();
                  document.addEventListener('mousemove', onMove);
                  document.addEventListener('click', onClick);
                  document.addEventListener('mousedown', onMouseDown);
                  document.addEventListener('mouseup', onMouseUp);
                },

                // 禁用功能
                disable() {
                  if (!enabled) return;
                  enabled = false;
                  document.removeEventListener('mousemove', onMove);
                  document.removeEventListener('click', onClick);
                  document.removeEventListener('mousedown', onMouseDown);
                  document.removeEventListener('mouseup', onMouseUp);
                  const style = document.getElementById(styleId);
                  if (style) style.remove();
                }
              };
            })();
            '''
            self._owner.run_js(js)
            self._mouse_trail = True
        js = f'MouseTrail.enable(); ' if on_off else f'MouseTrail.disable();'
        self._owner.run_js(js)
        return self


class ChromiumTabSetter(ChromiumBaseSetter):
    def __init__(self, owner):
        super().__init__(owner)
        self._session_setter = SessionPageSetter(self._owner)
        self._chromium_setter = ChromiumBaseSetter(self._owner)

    @property
    def window(self):
        return WindowSetter(self._owner)

    @property
    def cookies(self):
        if self._cookies_setter is None:
            self._cookies_setter = ChromiumTabCookiesSetter(self._owner)
        return self._cookies_setter

    def headers(self, headers):
        if self._owner._session:
            self._session_setter.headers(headers)
        if self._owner._messenger_running:
            self._chromium_setter.headers(headers)

    def user_agent(self, ua, platform=None):
        if self._owner._session:
            self._session_setter.user_agent(ua)
        if self._owner._messenger_running:
            self._chromium_setter.user_agent(ua, platform)

    def timeouts(self, base=None, page_load=None, script=None):
        super().timeouts(base=base, page_load=page_load, script=script)
        if base is not None:
            self._owner._timeout = base

    def download_path(self, path):
        super().download_path(path)
        self._owner.browser._dl_mgr.set_path(self._owner, self._owner._download_path)
        if self._owner._downloader:
            self._owner._downloader.set.save_path(self._owner._download_path)

    def download_file_name(self, name=None, suffix=None):
        self._owner.browser._dl_mgr.set_rename(self._owner.tab_id, name, suffix)

    def when_download_file_exists(self, mode):
        self._owner.browser._dl_mgr.set_file_exists(self._owner.tab_id, _check_file_exists_mode(mode))


class ChromiumElementSetter(object):
    def __init__(self, ele):
        self._ele = ele

    def attr(self, name, value=''):
        try:
            self._ele.owner._run_cdp('DOM.setAttributeValue',
                                     nodeId=self._ele._node_id, name=name, value=str(value))
        except ElementLostError:
            self._ele._refresh_id()
            self._ele.owner._run_cdp('DOM.setAttributeValue',
                                     nodeId=self._ele._node_id, name=name, value=str(value))

    def property(self, name, value):
        value = value.replace('"', r'\"')
        self._ele._run_js(f'this.{name}="{value}";')

    def style(self, name, value):
        try:
            self._ele._run_js(f'this.style.{name}="{value}";')
        except JavaScriptError:
            raise RuntimeError(_S._lang.joinn(_S._lang.SET_FAILED_, name, VALUE=value))

    def innerHTML(self, html):
        self.property('innerHTML', html)

    def value(self, value):
        self.property('value', value)


class ChromiumFrameSetter(ChromiumBaseSetter):
    def attr(self, name, value):
        self._owner.frame_ele.set.attr(name, value)

    def property(self, name, value):
        self._owner.frame_ele.set.property(name=name, value=value)

    def style(self, name, value):
        self._owner.frame_ele.set.style(name=name, value=value)


class LoadMode(object):
    def __init__(self, owner):
        self._owner = owner

    def __call__(self, value):
        if value.lower() not in ('normal', 'eager', 'none'):
            raise ValueError(_S._lang.joinn(_S._lang.INCORRECT_VAL_, 'value',
                                            ALLOW_VAL="'normal', 'eager', 'none'", CURR_VAL=value))
        self._owner._load_mode = value

    def normal(self):
        self.__call__('normal')

    def eager(self):
        self.__call__('eager')

    def none(self):
        self.__call__('none')


class PageScrollSetter(object):
    def __init__(self, scroll):
        self._scroll = scroll

    def wait_complete(self, on_off=True):
        if not isinstance(on_off, bool):
            raise ValueError(_S._lang.joinn(_S._lang.INCORRECT_TYPE_, 'on_off',
                                            ALLOW_TYPE='bool', CURR_TYPE=type(on_off)))
        self._scroll._wait_complete = on_off

    def smooth(self, on_off=True):
        if not isinstance(on_off, bool):
            raise ValueError(_S._lang.joinn(_S._lang.INCORRECT_TYPE_, 'on_off',
                                            ALLOW_TYPE='bool', CURR_TYPE=type(on_off)))
        b = 'smooth' if on_off else 'auto'
        self._scroll._owner._run_js(f'document.documentElement.style.setProperty("scroll-behavior","{b}");')
        self._scroll._wait_complete = on_off


class WindowSetter(object):
    def __init__(self, owner):
        self._owner = owner
        self._window_id = self._get_info()['windowId']

    def max(self):
        s = self._get_info()['bounds']['windowState']
        if s in ('fullscreen', 'minimized'):
            self._perform({'windowState': 'normal'})
        self._perform({'windowState': 'maximized'})

    def mini(self):
        s = self._get_info()['bounds']['windowState']
        if s == 'fullscreen':
            self._perform({'windowState': 'normal'})
        self._perform({'windowState': 'minimized'})

    def full(self):
        s = self._get_info()['bounds']['windowState']
        if s == 'minimized':
            self._perform({'windowState': 'normal'})
        self._perform({'windowState': 'fullscreen'})

    def normal(self):
        s = self._get_info()['bounds']['windowState']
        if s != 'normal':
            self._perform({'windowState': 'normal'})

    def size(self, width=None, height=None):
        if width or height:
            s = self._get_info()['bounds']['windowState']
            if s != 'normal':
                self._perform({'windowState': 'normal'})
            info = self._get_info()['bounds']
            width = width - 16 if width else info['width']
            height = height + 7 if height else info['height']
            self._perform({'width': width, 'height': height})

    def location(self, x=None, y=None):
        if x is not None or y is not None:
            self.normal()
            info = self._get_info()['bounds']
            x = x if x is not None else info['left']
            y = y if y is not None else info['top']
            self._perform({'left': x - 8, 'top': y})

    def hide(self):
        show_or_hide_browser(self._owner, hide=True)

    def show(self):
        show_or_hide_browser(self._owner, hide=False)

    def _get_info(self):
        for _ in range(50):
            try:
                return self._owner._run_cdp('Browser.getWindowForTarget')
            except:
                sleep(.02)
        raise RuntimeError(_S._lang.joinn(_S._lang.GET_WINDOW_SIZE_FAILED))

    def _perform(self, bounds):
        try:
            self._owner._run_cdp('Browser.setWindowBounds', windowId=self._window_id, bounds=bounds)
        except:
            raise RuntimeError(_S._lang.joinn(TIP=_S._lang.SET_WINDOW_NORMAL))
