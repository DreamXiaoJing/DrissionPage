# -*- coding: utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.
"""
from json import dumps, loads, JSONDecodeError
from queue import Queue, Empty
from threading import Thread
from time import perf_counter, sleep

from requests import Session
from requests import adapters
from websocket import (WebSocketTimeoutException, WebSocketConnectionClosedException, create_connection,
                       WebSocketException, WebSocketBadStatusException)

from .._functions.settings import Settings as _S
from ..errors import BrowserConnectError

adapters.DEFAULT_RETRIES = 5
debug = False
# debug = True


class Driver(object):
    def __init__(self, _id, address, owner=None):
        self.id = _id
        self.address = address
        self.owner = owner
        self.alert_flag = set()  # 标记alert出现，跳过一条请求后复原

        self._cur_id = 0
        self._ws = None

        self._recv_th = Thread(target=self._recv_loop)
        self._recv_th.daemon = True
        self._session_owner = {}

        self.is_running = False
        self.method_results = {}
        self.event_queue = Queue()

        self.start()

    def _send(self, message, timeout):
        self._cur_id += 1
        ws_id = self._cur_id
        if debug:
            message = {'id': ws_id, **message}
            print(f'发 {message}')
        else:
            message['id'] = ws_id

        message_json = dumps(message)
        self.method_results[ws_id] = Queue()
        try:
            self._ws.send(message_json)
            if not timeout:
                self.method_results.pop(ws_id, None)
                return {'id': ws_id, 'result': {}}

        except (OSError, WebSocketConnectionClosedException):
            self.method_results.pop(ws_id, None)
            return {'error': {'message': 'connection disconnected'}, 'type': 'connection_error'}

        end_time = perf_counter() + timeout
        while self.is_running:
            try:
                result = self.method_results[ws_id].get(timeout=.2)
                self.method_results.pop(ws_id, None)
                return result

            except Empty:
                if (self.alert_flag and message['params']['sessionId'] in self.alert_flag
                        and message['method'].startswith(('Input.', 'Runtime.'))):
                    return {'error': {'message': 'alert exists.'}, 'type': 'alert_exists'}

                if timeout is not None and perf_counter() > end_time:
                    self.method_results.pop(ws_id, None)
                    return {'error': {'message': 'timeout'}, 'type': 'timeout'}

        return {'error': {'message': 'connection disconnected'}, 'type': 'connection_error'}

    def _recv_loop(self):
        while self.is_running:
            try:
                msg = loads(self._ws.recv())
            except WebSocketTimeoutException:
                continue
            except (WebSocketException, OSError, WebSocketConnectionClosedException, JSONDecodeError):
                self._stop()
                return

            if 'method' in msg:
                if debug:
                    print(f'收 {msg}')
                if msg['method'].startswith('Page.javascriptDialog'):
                    sid = msg.get('params', []).get('sessionId', None)
                    if sid:
                        (self.alert_flag.add if msg['method'].endswith('Opening') else self.alert_flag.discard)(sid)
                self._session_owner.get(msg.get('sessionId', None), NoSession())._recv_event(msg)

            elif msg.get('id') in self.method_results:
                if debug:
                    print(f'回 {msg}')
                self.method_results[msg['id']].put(msg)

    def attach(self, target_id):
        return self.run('Target.attachToTarget', targetId=target_id, flatten=True)['sessionId']

    def add_session_owner(self, session_id, obj):
        self._session_owner[session_id] = obj

    def detach(self, session_id):
        self.run('Target.detachFromTarget', sessionId=session_id, _timeout=0)
        self._session_owner.pop(session_id, None)

    def run(self, _method, _timeout=None, _session_id=None, **kwargs):
        if not self.is_running:
            return {'error': 'connection disconnected', 'type': 'connection_error'}

        if _timeout is None:
            _timeout = _S.cdp_timeout
        if _session_id:
            result = self._send({'method': _method, 'params': kwargs, 'sessionId': _session_id}, timeout=_timeout)
        else:
            result = self._send({'method': _method, 'params': kwargs}, timeout=_timeout)
        if 'result' not in result and 'error' in result:
            return {'error': result['error']['message'], 'type': result.get('type', 'call_method_error'),
                    'method': _method, 'args': kwargs, 'data': result['error'].get('data'), 'timeout': _timeout}
        else:
            return result['result']

    def start(self):
        self.is_running = True
        try:
            self._ws = create_connection(self.address, enable_multithread=True, suppress_origin=True)
        except WebSocketBadStatusException as e:
            if 'Handshake status 403 Forbidden' in str(e):
                raise EnvironmentError(_S._lang.join(_S._lang.UPGRADE_WS))
            else:
                raise
        except ConnectionRefusedError:
            raise BrowserConnectError(_S._lang.BROWSER_NOT_EXIST)
        self._recv_th.start()
        return True

    def stop(self):
        self._stop()
        while self._recv_th.is_alive():
            sleep(.01)
        return True

    def _stop(self):
        if debug:
            print('driver stop')
        if not self.is_running:
            return False

        self.is_running = False
        if self._ws:
            self._ws.close()
            self._ws = None

        self.method_results.clear()
        self._session_owner.clear()
        self.alert_flag.clear()

        if hasattr(self.owner, '_on_disconnect'):
            self.owner._on_disconnect()


class BrowserDriver(Driver):
    BROWSERS = {}

    def __new__(cls, _id, address, owner):
        if address in cls.BROWSERS:
            return cls.BROWSERS[address]
        return object.__new__(cls)

    def __init__(self, _id, address, owner):
        if hasattr(self, '_created'):
            return
        self._created = True
        BrowserDriver.BROWSERS[address] = self
        super().__init__(_id, address, owner)
        if owner:
            self.add_session_owner(None, owner)

    def __repr__(self):
        return f'<BrowserDriver {self.id}>'

    @staticmethod
    def get(url):
        s = Session()
        s.trust_env = False
        s.keep_alive = False
        r = s.get(url, headers={'Connection': 'close'})
        r.close()
        s.close()
        return r


class NoSession(object):
    obj = None

    def __new__(cls):
        if cls.obj is None:
            cls.obj = object.__new__(cls)
        return cls.obj

    def _recv_event(self, msg):
        pass
