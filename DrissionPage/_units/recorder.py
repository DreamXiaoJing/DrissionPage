# -*- coding:utf-8 -*-
"""
@Author   : g1879
@Contact  : g1879@qq.com
@Website  : https://DrissionPage.cn
@Copyright: (c) 2020 by g1879, Inc. All Rights Reserved.
"""
from json import loads
from pathlib import Path
from threading import RLock, Thread
from time import perf_counter, sleep


_BINDING = '__drissionpage_action_recorder__'

# 注入到页面的录制脚本。使用 window 上的 binding 把动作送回 Python，
# 不使用 console.log，避免和页面自身的控制台输出混在一起。
_RECORDER_JS = r'''
(() => {
    if (window.__dp_action_recorder_installed) return;
    window.__dp_action_recorder_installed = true;

    const BINDING = '__drissionpage_action_recorder__';

    const ownerDoc = (el) => el && el.ownerDocument ? el.ownerDocument : document;

    const cssEscape = (value) => {
        const text = String(value);
        if (window.CSS && CSS.escape) return CSS.escape(text);
        return text.replace(/[^a-zA-Z0-9_\u00a0-\uffff-]/g, '\\$&');
    };

    const quote = (value) => JSON.stringify(String(value));

    const unique = (selector, el) => {
        try {
            return ownerDoc(el).querySelectorAll(selector).length === 1;
        } catch (e) {
            return false;
        }
    };

    const xpathLiteral = (value) => {
        const text = String(value);
        if (!text.includes('"')) return `"${text}"`;
        if (!text.includes("'")) return `'${text}'`;
        const parts = text.split('"');
        let result = 'concat(';
        parts.forEach((part, index) => {
            result += `"${part}"`;
            if (index < parts.length - 1) result += `, '"'`;
        });
        return result + ')';
    };

    const uniqueXPath = (expression, el) => {
        try {
            const doc = ownerDoc(el);
            const result = doc.evaluate(expression, doc, null, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
            return result.snapshotLength === 1;
        } catch (e) {
            return false;
        }
    };

    const locator = (el) => {
        if (!el || el.nodeType !== 1) return '';

        if (el.id && !/^\d+$/.test(el.id)) {
            const selector = '#' + cssEscape(el.id);
            if (unique(selector, el)) return selector;
        }

        for (const testidName of ['data-testid', 'data-test', 'data-test-id']) {
            const testid = el.getAttribute(testidName);
            if (testid) {
                const selector = `[${testidName}=${quote(testid)}]`;
                if (unique(selector, el)) return selector;
            }
        }

        for (const name of ['name', 'aria-label', 'placeholder', 'title']) {
            const value = el.getAttribute(name);
            if (value) {
                const selector = `${el.localName}[${name}=${quote(value)}]`;
                if (unique(selector, el)) return selector;
            }
        }

        const tag = el.localName;
        if (tag === 'a' || tag === 'button' || tag === 'label' || el.getAttribute('role') === 'button') {
            const text = String((el.innerText || el.textContent || '').trim().replace(/\s+/g, ' '));
            if (text && text.length <= 120) {
                const expression = `//${tag}[normalize-space(.)=${xpathLiteral(text)}]`;
                if (uniqueXPath(expression, el)) return 'xpath:' + expression;
            }
        }

        const parts = [];
        let cur = el;
        while (cur && cur.nodeType === 1) {
            let part = cur.localName;

            if (cur.id && !/^\d+$/.test(cur.id)) {
                const selector = '#' + cssEscape(cur.id);
                if (unique(selector, cur)) {
                    parts.unshift(selector);
                    break;
                }
            }

            const parent = cur.parentElement;
            if (parent) {
                let index = 1;
                let sibling = cur.previousElementSibling;
                while (sibling) {
                    if (sibling.localName === cur.localName) index++;
                    sibling = sibling.previousElementSibling;
                }

                let sameTagCount = 0;
                for (const child of parent.children) {
                    if (child.localName === cur.localName) sameTagCount++;
                }
                if (sameTagCount > 1) part += `:nth-of-type(${index})`;
            }

            parts.unshift(part);
            cur = parent;
        }
        return parts.join(' > ');
    };

    const frameChain = () => {
        const chain = [];
        let win = window;
        while (win !== win.top) {
            let frame;
            try {
                frame = win.frameElement;
            } catch (e) {
                return null;
            }
            if (!frame) return null;
            chain.unshift(locator(frame));
            win = win.parent;
        }
        return chain;
    };

    const textOf = (el) => String((el.innerText || el.textContent || '')
        .trim().replace(/\s+/g, ' ').slice(0, 120));

    const info = (el) => {
        if (!el || el.nodeType !== 1) return {};
        const type = (el.getAttribute('type') || '').toLowerCase();
        return {
            tag: el.localName,
            input_type: type,
            text: textOf(el),
            value: el.isContentEditable
                ? textOf(el)
                : (el.value === undefined || el.value === null ? '' : String(el.value)),
            checked: typeof el.checked === 'boolean' ? el.checked : null,
            multiple: el.localName === 'select' ? !!el.multiple : null,
            selected: el.localName === 'select'
                ? Array.from(el.selectedOptions).map(o => ({value: o.value, text: o.text}))
                : null,
            locator: locator(el),
            frames: frameChain(),
            frameHref: window.top === window ? '' : location.href,
            top: window.top === window
        };
    };

    const actionTarget = (el) => {
        if (!el || el.nodeType !== 1) return el;
        return el.closest('a,button,input,select,textarea,label,[role="button"]') || el;
    };

    const send = (type, el, extra) => {
        try {
            if (typeof window[BINDING] !== 'function') return;
            window[BINDING](JSON.stringify(Object.assign({}, info(el), extra || {}, {type: type})));
        } catch (e) {
        }
    };

    const inputTimers = new WeakMap();
    const lastValues = new WeakMap();
    const dirtyInputs = new WeakSet();

    const valueOf = (el) => el.isContentEditable
        ? textOf(el)
        : (el.value === undefined || el.value === null ? '' : String(el.value));

    const sendInput = (el) => {
        const value = valueOf(el);
        dirtyInputs.delete(el);
        if (lastValues.get(el) === value) return;
        lastValues.set(el, value);
        send('input', el);
    };

    const scheduleInput = (el) => {
        dirtyInputs.add(el);
        const oldTimer = inputTimers.get(el);
        if (oldTimer) clearTimeout(oldTimer);
        inputTimers.set(el, setTimeout(() => {
            inputTimers.delete(el);
            sendInput(el);
        }, 400));
    };

    const flushInput = (el) => {
        if (!dirtyInputs.has(el)) return;
        const timer = inputTimers.get(el);
        if (timer) {
            clearTimeout(timer);
            inputTimers.delete(el);
        }
        sendInput(el);
    };

    document.addEventListener('click', e => {
        if (e.button !== 0) return;
        const el = actionTarget(e.target);
        if (!el || el.nodeType !== 1) return;

        const type = (el.getAttribute('type') || '').toLowerCase();
        const isInput = el.localName === 'input';
        const isClickableInput = isInput
            && ['button', 'submit', 'reset', 'image'].includes(type);
        if (isInput && !isClickableInput) return;
        if (el.localName === 'textarea' || el.localName === 'select' || el.localName === 'option') return;
        if (el.localName === 'label' && el.querySelector('input,textarea,select')) return;

        send('click', el, {count: e.detail || 1});
    }, true);

    document.addEventListener('contextmenu', e => {
        const el = actionTarget(e.target);
        if (!el || el.nodeType !== 1) return;
        const type = (el.getAttribute('type') || '').toLowerCase();
        if (el.localName === 'input' && ['checkbox', 'radio', 'file'].includes(type)) return;
        if (el.localName === 'option') return;
        send('right_click', el);
    }, true);

    document.addEventListener('auxclick', e => {
        if (e.button !== 1) return;
        const el = actionTarget(e.target);
        if (!el || el.nodeType !== 1) return;
        const type = (el.getAttribute('type') || '').toLowerCase();
        if (el.localName === 'input' && ['checkbox', 'radio', 'file'].includes(type)) return;
        if (el.localName === 'option') return;
        send('middle_click', el);
    }, true);

    document.addEventListener('change', e => {
        const el = e.target;
        if (!el || el.nodeType !== 1) return;
        const type = (el.getAttribute('type') || '').toLowerCase();

        if (el.localName === 'select') return send('select', el);
        if (el.localName === 'input' && ['checkbox', 'radio'].includes(type)) return send('check', el);
        if (el.localName === 'input' && type === 'file') return send('upload', el);
        if (el.localName === 'input' && ['range', 'color', 'button', 'submit', 'reset', 'hidden'].includes(type)) return;
        if (el.localName === 'input' || el.localName === 'textarea' || el.isContentEditable) return flushInput(el);
    }, true);

    document.addEventListener('input', e => {
        const el = e.target;
        if (!el || el.nodeType !== 1) return;
        const type = (el.getAttribute('type') || '').toLowerCase();
        if (el.localName === 'select') return;
        if (el.localName === 'input'
            && ['checkbox', 'radio', 'file', 'range', 'color', 'button', 'submit', 'reset', 'hidden'].includes(type)) {
            return;
        }
        if (el.localName === 'input' || el.localName === 'textarea' || el.isContentEditable) {
            scheduleInput(el);
        }
    }, true);

    // 输入框失焦、contenteditable 停止编辑时兜底。
    document.addEventListener('focusout', e => {
        const el = e.target;
        if (!el || el.nodeType !== 1) return;
        if (el.localName === 'input' || el.localName === 'textarea' || el.isContentEditable) {
            flushInput(el);
        }
    }, true);
})();
'''


class ActionRecorder(object):
    """记录 Chromium 页面上的用户操作，并生成 DrissionPage 代码。

    目前记录：页面跳转、左/右/中键点击、文本输入、复选框/单选框、
    下拉选择、下载动作。录制期间会启用下载管理，新开的标签页会自动跟随；支持同源 iframe
    的自动 frame 切换，跨域 iframe 会提示动作位置，并依赖 DrissionPage 的
    跨 iframe 查找。文件上传路径、键盘特殊键、滚动/悬停/拖拽暂不记录。
    """

    def __init__(self, owner, parent=None, label='page'):
        self._owner = owner
        self._parent = parent
        self._label = label
        self._running = False
        self._script_id = None
        self._start_url = None
        self._last_action = 0
        self._last_url = None
        if parent is None:
            self._records = []
            self._lock = RLock()
            self._children = {}
        else:
            self._records = parent._records
            self._lock = parent._lock
            self._children = None

    def __repr__(self):
        return f'<ActionRecorder running={self._running} records={len(self._records)}>'

    @property
    def running(self):
        """是否正在录制。"""
        return self._running

    @property
    def records(self):
        """已录制的动作列表（副本）。"""
        with self._lock:
            return [dict(i) for i in self._records]

    @property
    def start_url(self):
        """开始录制时的页面地址。"""
        return self._start_url

    def start(self, clear=False):
        """开始录制。重复调用不会重复注入脚本。

        :param clear: 是否先清空之前录制的动作
        """
        if clear:
            self.clear()
        if self._running:
            return self
        if self._parent is not None and not self._parent._running:
            return self

        owner = self._owner
        if self._parent is None:
            browser = owner.browser
            browser._set_callback('Target.targetCreated', self._on_target_created)
            browser._set_callback('Target.targetDestroyed', self._on_target_destroyed)
            browser._set_callback('Browser.downloadWillBegin', self._on_download_will_begin)
            if not browser._dl_mgr._running:
                try:
                    browser.set.download_path(browser.download_path)
                except Exception:
                    pass

        owner._run_cdp('Runtime.enable', _ignore=True)
        owner._run_cdp('Runtime.addBinding', name=_BINDING, _ignore=True)
        owner._set_callback('Runtime.bindingCalled', self._on_binding)
        owner._set_callback('Page.frameNavigated', self._on_frame_navigated)

        r = owner._run_cdp('Page.addScriptToEvaluateOnNewDocument',
                           source=_RECORDER_JS, runImmediately=True, _ignore=True)
        self._script_id = r.get('identifier') if isinstance(r, dict) else None
        if self._script_id is None:
            # 旧版本 Chrome 不支持 runImmediately 时退回普通注入。
            r = owner._run_cdp('Page.addScriptToEvaluateOnNewDocument',
                               source=_RECORDER_JS, _ignore=True)
            self._script_id = r.get('identifier') if isinstance(r, dict) else None

        self._start_url = self._get_url()
        self._last_url = self._start_url
        self._last_action = 0
        self._running = True

        # runImmediately 已经覆盖大部分 Chrome 版本，这里再对当前页面注入一次作为兜底。
        try:
            owner.run_js_loaded(_RECORDER_JS)
        except Exception:
            # 页面正在跳转时由 addScriptToEvaluateOnNewDocument 负责新文档。
            pass
        return self

    def stop(self):
        """停止录制。已录制的动作不会丢失。"""
        if not self._running:
            return self
        self._running = False

        owner = self._owner
        owner._remove_callback('Runtime.bindingCalled', self._on_binding)
        owner._remove_callback('Page.frameNavigated', self._on_frame_navigated)

        if self._script_id:
            owner._run_cdp('Page.removeScriptToEvaluateOnNewDocument',
                           identifier=self._script_id, _ignore=True)
            self._script_id = None
        owner._run_cdp('Runtime.removeBinding', name=_BINDING, _ignore=True)

        if self._parent is None:
            browser = owner.browser
            browser._remove_callback('Target.targetCreated', self._on_target_created)
            browser._remove_callback('Target.targetDestroyed', self._on_target_destroyed)
            browser._remove_callback('Browser.downloadWillBegin', self._on_download_will_begin)
            with self._lock:
                children = list(self._children.values())
                self._children.clear()
            for child in children:
                try:
                    child.stop()
                except Exception:
                    pass
        return self

    def clear(self):
        """清空已录制的动作。"""
        with self._lock:
            self._records.clear()
        return self

    def to_code(self, var='page', header=False):
        """生成 DrissionPage 代码。

        :param var: 生成的页面对象变量名，默认为 page
        :param header: 是否在开头生成创建浏览器的代码
        :return: 代码字符串
        """
        with self._lock:
            records = [dict(i) for i in self._records]

        lines = []
        if self._start_url and self._start_url != 'about:blank':
            lines.append(f'{var}.get({self._start_url!r})')
            lines.append('')

        current_tab = self._label
        tab_vars = {self._label: var}
        frame_chain = []
        frame_vars = []
        frame_href = None
        for index, record in enumerate(records):
            type_ = record.get('type')
            tab = record.get('tab', self._label)
            if tab != current_tab:
                current_tab = tab
                frame_chain = []
                frame_vars = []
                frame_href = None
                if tab not in tab_vars:
                    tab_vars[tab] = tab
                    lines.append(f'{tab} = {var}.browser.latest_tab')
                    lines.append('')
            tab_base = tab_vars.get(tab, var)

            if type_ == 'navigate':
                frame_chain = []
                frame_vars = []
                frame_href = None
                lines.append(f'{tab_base}.get({record.get("url")!r})')
                lines.append('')
                continue

            # 多选清空后紧跟着一次选择时，只保留后面的选择动作。
            if (type_ == 'select' and not record.get('selected') and record.get('multiple')
                    and index + 1 < len(records)):
                next_record = records[index + 1]
                if (next_record.get('type') == 'select'
                        and next_record.get('tab', self._label) == tab
                        and next_record.get('locator') == record.get('locator')):
                    continue

            frames = record.get('frames')
            if record.get('top') is False and frames is None:
                href = record.get('frameHref') or '未知地址'
                if href != frame_href:
                    lines.append(f'# 该动作位于 iframe（{href}）；DrissionPage 支持跨 iframe 查找。')
                    frame_href = href
                target = tab_base
            else:
                frames = frames or []
                frame_href = None if not frames else record.get('frameHref')
                if frames != frame_chain:
                    frame_chain = frames
                    frame_vars = []
                    parent = tab_base
                    for i, loc in enumerate(frames):
                        name = f'frame{i + 1}' if len(frames) > 1 else 'frame'
                        lines.append(f'{name} = {parent}.get_frame({_css_locator(loc)!r})')
                        parent = name
                        frame_vars.append(name)
                target = frame_vars[-1] if frame_vars else tab_base

            locator = _css_locator(record.get('locator'))
            if not locator:
                continue

            if type_ == 'click':
                if record.get('download'):
                    arg = 'new_tab=True' if record.get('download_new_tab') else ''
                    lines.append(f'{target}.ele({locator!r}).click.to_download({arg})')
                elif _is_generic_locator(locator):
                    # 纯结构路径容易受动态 DOM 影响，找不到时跳过，避免中断后续下载等动作。
                    lines.append(f'ele = {target}.ele({locator!r}, timeout=1)')
                    lines.append('if ele:')
                    count = record.get('count') or 1
                    if count > 1:
                        lines.append(f'    ele.click.at(count={count})')
                    else:
                        lines.append('    ele.click()')
                else:
                    count = record.get('count') or 1
                    if count > 1:
                        lines.append(f'{target}.ele({locator!r}).click.at(count={count})')
                    else:
                        lines.append(f'{target}.ele({locator!r}).click()')
            elif type_ == 'right_click':
                lines.append(f'{target}.ele({locator!r}).click.right()')
            elif type_ == 'middle_click':
                lines.append(f'{target}.ele({locator!r}).click.at(button="middle")')
            elif type_ == 'input':
                lines.append(f'{target}.ele({locator!r}).input({record.get("value", "")!r}, clear=True)')
            elif type_ == 'check':
                if record.get('checked') is False:
                    lines.append(f'{target}.ele({locator!r}).check(False)')
                else:
                    lines.append(f'{target}.ele({locator!r}).check()')
            elif type_ == 'select':
                lines.extend(_make_select_code(target, locator, record))
            elif type_ == 'upload':
                lines.append('# TODO: 文件上传需要手动填写文件路径。')
                lines.append(f'# {target}.ele({locator!r}).click.to_upload("文件路径")')

        code = '\n'.join(lines).rstrip()
        if header:
            code = (f'from DrissionPage import Chromium\n\n'
                    f'browser = Chromium()\n'
                    f'{var} = browser.latest_tab\n\n'
                    f'{code}')
        return code

    def save(self, path, var='page', header=True):
        """把生成的代码保存到文件。

        :param path: 文件路径
        :param var: 生成的页面对象变量名
        :param header: 是否在开头生成创建浏览器的代码
        :return: 文件路径
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_code(var=var, header=header), encoding='utf-8')
        return str(path)

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()

    def _on_binding(self, name=None, payload=None, **kwargs):
        if not self._running or name != _BINDING or not payload:
            return
        try:
            data = loads(payload)
        except (TypeError, ValueError):
            return
        if not isinstance(data, dict):
            return

        type_ = data.get('type')
        if type_ not in ('click', 'right_click', 'middle_click', 'input', 'check', 'select', 'upload'):
            return

        data['tab'] = self._label
        data['_ts'] = perf_counter()
        with self._lock:
            if type_ in ('input', 'check', 'select'):
                last = self._records[-1] if self._records else None
                if (last and last.get('tab') == self._label
                        and last.get('type') == type_ and last.get('locator') == data.get('locator')):
                    if type_ == 'input' and last.get('value') == data.get('value'):
                        return
                    if type_ == 'check' and last.get('checked') == data.get('checked'):
                        return
                    if type_ == 'select' and last.get('selected') == data.get('selected'):
                        return
            self._records.append(data)
            self._last_action = perf_counter()

    def _on_frame_navigated(self, frame=None, **kwargs):
        if not self._running or not frame:
            return
        if frame.get('id') != getattr(self._owner, '_frame_id', None):
            return

        url = frame.get('url') or ''
        if not url or url == 'about:blank' or url == self._last_url:
            return
        self._last_url = url

        # 点击/输入等动作通常自己会触发跳转，避免生成重复的 get()。
        if perf_counter() - self._last_action < 1.5:
            return
        with self._lock:
            self._records.append({'type': 'navigate', 'url': url, 'tab': self._label,
                                  '_ts': perf_counter()})

    def _on_download_will_begin(self, guid=None, url=None, suggestedFilename=None, frameId=None, **kwargs):
        if self._parent is not None or not self._running:
            return

        browser = self._owner.browser
        download_tab_id = browser._tabs.frame_ids.get(frameId)
        with self._lock:
            label_tabs = {self._label: getattr(self._owner, 'tab_id', None)}
            for child in self._children.values():
                label_tabs[child._label] = getattr(child._owner, 'tab_id', None)

            now = perf_counter()
            for record in reversed(self._records):
                if record.get('type') not in ('click', 'right_click', 'middle_click'):
                    continue
                if record.get('download'):
                    continue
                if now - record.get('_ts', 0) > 8:
                    break
                record['download'] = True
                record['download_url'] = url
                record['download_name'] = suggestedFilename
                click_tab_id = label_tabs.get(record.get('tab'))
                if download_tab_id and click_tab_id and download_tab_id != click_tab_id:
                    record['download_new_tab'] = True
                break

    def _on_target_created(self, **kwargs):
        if not self._running or self._parent is not None:
            return
        info = kwargs.get('targetInfo') or {}
        if info.get('type') != 'page':
            return

        tab_id = info.get('targetId')
        url = info.get('url') or ''
        if not tab_id or tab_id == getattr(self._owner, 'tab_id', None):
            return
        if url.startswith(('chrome-extension://', 'devtools://', 'chrome://')):
            return

        with self._lock:
            if tab_id in self._children:
                return
        Thread(target=self._start_child_recorder,
               args=(tab_id, info.get('browserContextId')), daemon=True).start()

    def _on_target_destroyed(self, targetId=None, **kwargs):
        if self._parent is not None or not targetId:
            return
        with self._lock:
            child = self._children.pop(targetId, None)
        if child is not None:
            try:
                child.stop()
            except Exception:
                pass

    def _start_child_recorder(self, tab_id, context_id):
        if not self._running:
            return
        browser = self._owner.browser
        context_id = context_id or self._owner._context_id
        tab = None
        for _ in range(100):
            if not self._running:
                return
            try:
                tab = browser._get_tab(context_id, tab_id)
                break
            except Exception:
                sleep(.02)
        if tab is None:
            return

        with self._lock:
            if not self._running or tab_id in self._children:
                return
            label = f'tab{len(self._children) + 1}'
            child = ActionRecorder(tab, parent=self, label=label)
            self._children[tab_id] = child

        try:
            child.start()
        except Exception:
            with self._lock:
                self._children.pop(tab_id, None)
            try:
                child.stop()
            except Exception:
                pass

    def _get_url(self):
        try:
            return self._owner.url
        except Exception:
            return None


def _css_locator(locator):
    if not locator:
        return ''
    return locator if locator.startswith(('css:', 'xpath:', '@')) else f'css:{locator}'


def _is_generic_locator(locator):
    """判断是否为只靠标签层级生成的定位，这类定位容易受动态 DOM 影响。"""
    if not locator:
        return False
    return not (locator.startswith(('xpath:', '@')) or '#' in locator or '[' in locator
                or '"' in locator or "'" in locator)


def _make_select_code(target, locator, record):
    selected = record.get('selected') or []
    multiple = record.get('multiple') is True
    lines = []

    if not selected:
        return [f'{target}.ele({locator!r}).select.clear()'] if multiple else []

    values = [i.get('value', '') for i in selected]
    texts = [i.get('text', '') for i in selected]

    if multiple:
        lines.append(f'{target}.ele({locator!r}).select.clear()')

    if all(i != '' for i in values):
        arg = values if multiple and len(values) > 1 else values[0]
        lines.append(f'{target}.ele({locator!r}).select.by_value({arg!r})')
    else:
        arg = texts if multiple and len(texts) > 1 else texts[0]
        lines.append(f'{target}.ele({locator!r}).select.by_text({arg!r})')
    return lines
