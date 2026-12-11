# ✨️ 概述

DrissionPage 是一个基于 python 的网页自动化工具。

它既能控制浏览器，也能收发数据包，还能把两者合而为一。

可兼顾浏览器自动化的便利性和 requests 的高效率。

它功能强大，内置无数人性化设计和便捷功能。

它的语法简洁而优雅，代码量少，对新手友好。

官方网站：[https://DrissionPage.cn](https://drissionpage.cn)

项目地址：[gitee](https://gitee.com/g1879/DrissionPage)    |    [github](https://github.com/g1879/DrissionPage)     |    [gitcode](https://gitcode.com/g1879/DrissionPage) 

您的星星是对我最大的支持💖

> **说明：本仓库是 DrissionPage 的个人增强分支（fork），不是官方仓库。**
>
> 仓库地址：[DreamXiaoJing/DrissionPage](https://github.com/DreamXiaoJing/DrissionPage)
>
> 在保留原有 API 的基础上，重点改造了请求层、请求拦截、下载器和性能。与上游原版的差异见下方[「与原版的区别」](#differences)。

--- 

<table>
<tr>
<td>
  <a href="https://mooproxy.net/?utm_source=drissionpage"><img src="https://drissionpage.cn/img/mooproxy.jpeg"/></a><br/>
<a href="https://mooproxy.net/?utm_source=drissionpage">Mooproxy 全球住宅代理 IP｜海量优质 IP 池，拥有1亿优质住宅IP资源，一手自营IP池，低至 0.2 U/GB｜注册即送 500M 免费流量，先体验，好用再买｜流量永久有效，不限使用时间，大规模 IP 池、低门槛体验、长期有效流量，让代理预算真正花在业务上！</a>
  </td>
</tr>
  
  </table>

---

# 💡 理念

简洁而强大！

--- 

# ☀️ 特性和亮点

作者经过长期实践，踩过无数坑，总结出的经验全写到这个库里了。

## 🎇 强大的自研内核

本库采用全自研的内核，内置无数实用功能，对常用功能作了整合和优化，对比 selenium，有以下优点：

- 不基于 webdriver
- 无需为不同版本的浏览器下载不同的驱动
- 运行速度更快
- 可以跨 iframe 查找元素，无需切入切出
- 把 iframe 看作普通元素，逻辑更清晰
- 可同时操作多个标签页，无需切换
- 可以直接读取浏览器缓存保存图片，无需用 GUI 点击另存
- 可以对整个网页截图，包括视口外的部分
- 可处理非`open`状态的 shadow-root

## 🎇 亮点功能

除了以上优点，本库还内置了无数人性化设计。

- 极简的定位语法，查找元素更加容易
- 集成大量常用功能，代码更优雅，功能强大稳定
- 无处不在的等待和自动重试，使不稳定的网络变得易于控制，程序更稳定，编写更省心
- 提供强大的下载工具，操作浏览器时也能享受快捷可靠的下载功能
- 内置动作录制器，可把手动操作转换成 DrissionPage 代码
- 允许反复使用已经打开的浏览器，无需每次运行从头启动浏览器，调试方便
- 使用 ini 文件保存常用配置，自动调用，提供便捷的设置，远离繁杂的配置项
- 内置 lxml 作为解析引擎，解析速度成几个数量级提升
- 使用 POM 模式封装，可直接用于测试，便于扩展
- 高度集成的便利功能，从每个细节中体现
- 还有很多细节，这里不一一列举，欢迎实际使用中体验：D

---

<a id="differences"></a>
# 🔀 与原版的区别

本仓库基于上游 `dev` 分支（`5.0.0b1`）继续开发，当前版本为 `5.0.1`。以下差异以本仓库与上游 `dev` 对比，上游后续提交可能未同步。

## 请求层：requests → curl_cffi

- `SessionPage` 及内部 HTTP 请求由 `requests` 切换为 `curl_cffi`，请求时默认使用 `chrome` 的 TLS/JA3 指纹，降低被指纹识别的概率。
- 新增 `SessionOptions.impersonate` / `SessionOptions.set_impersonate()`，以及运行时的 `SessionPage.set.impersonate()`；传 `None` 或 `False` 可关闭伪装。
- 内部 CDP 连接使用 `Session(impersonate=None)`，不启用指纹伪装。
- 适配 curl_cffi 的 `Response`、Cookie、编码探测和 `stream` 行为。
- 依赖由 `requests` 改为 `curl_cffi>=0.17.1`，Python 最低版本由 3.6 提升到 3.10。

兼容性注意：

- `SessionPage` 不再接受 `requests.Session`；请使用 `SessionOptions`，或传入本库包装后的 `Session` 对象。
- `Session.mount()` / `adapters` 和 `hooks` 仅为兼容接口保留，不会像 requests 那样生效。
- curl_cffi 使用 c-ares 解析 DNS。如果系统 DNS 中存在不可达的 IPv6 DNS，首次请求可能多等约 2 秒；可显式指定 DNS：

```python
from DrissionPage import SessionPage

page = SessionPage()

# 方式一：给会话设置
page.session.dns = '223.5.5.5'  # 或当前网络可用的 DNS

# 方式二：单次请求指定
page.get(url, dns='223.5.5.5')
```

## 请求拦截：set.fulfill()

Chromium 页面新增 `set.fulfill()`、`set.cancel_fulfill()` 和 `set.real_response`：

| 用法 | 行为 |
|---|---|
| `body` 为 `str` / `bytes` / `dict` / `list` | Request 阶段拦截，直接返回指定内容，不发起真实网络请求 |
| `body=None` | Response 阶段读取服务器真实响应后原样放行，并记录到 `set.real_response` |
| `body` 为函数 | Response 阶段把真实响应 dict 传给函数，返回修改后的 body；返回 `None` 表示不修改 |

- `dict` / `list` 自动序列化为 JSON；未指定 `Content-Type` 时自动推断并补充 charset；声明为 JSON 时校验 body 是否合法。
- 支持 `response_code`、`headers`、`content_type`、`encoding` 参数。
- `set.real_response` 包含最近一次真实响应的 `url`、`status`、`headers`、`body`；3xx、204、304、流式响应等情况下 `body` 为 `None`。
- 新增 `FetchManager` 统一调度 `fulfill`、代理认证和监听器使用的 Fetch 域，避免同时启用时互相覆盖。

示例：

```python
page.set.fulfill('*security-check.html*', '<html><body>ok</body></html>')
page.get('https://example.com/security-check.html')
```

## 动作录制

Chromium 页面新增 `page.recorder`，可以记录手动操作并生成 DrissionPage 代码：

```python
from DrissionPage import Chromium

browser = Chromium()
page = browser.latest_tab
page.get('https://example.com')

page.recorder.start()
# 在浏览器里手动点击、输入、选择……
page.recorder.stop()

print(page.recorder.to_code())
page.recorder.save('record.py')
```

也可以使用上下文管理器：

```python
with page.recorder:
    ...
code = page.recorder.to_code()
```

- 记录：页面跳转、左/右/中键点击、双击、文本输入、复选框/单选框、下拉选择。
- 录制期间新开的标签页会自动跟随，生成 `tab1 = page.browser.latest_tab` 切换代码。
- 点击触发下载时会生成 `click.to_download()`；录制期间会启用下载管理，下载文件保存到当前下载路径，避免普通 `click()` 无法下载或不等待下载的问题。
- 纯结构定位的普通点击会生成“找不到就跳过”的保护，避免可选弹层或浏览器扩展注入的按钮中断后续下载动作。
- `page.recorder.records` 查看原始记录；`clear()` 清空；`start(clear=True)` 可在开始前清空旧记录；`to_code(var='page')` 生成代码；`save(path)` 保存为可直接运行的脚本。
- 同源 iframe 会自动生成 `get_frame()` 切换代码；跨域 iframe 会给出提示，DrissionPage 本身支持跨 iframe 查找。
- 暂不记录：录制开始前已经打开的其他标签页、文件上传路径、键盘特殊键、滚动、悬停和拖拽；Shadow DOM 内的元素定位可能需要手动调整。

## 下载器与数据记录

- 外部 `DrissionGet` 替换为内置 `_units/get`（源自 DrissionGet 1.2.1），改用 curl_cffi，下载请求同样支持 TLS 指纹伪装。
- 保留多线程/分块下载、重试、进度显示、日志、文件存在策略等接口。
- 适配 curl_cffi 0.17.1 的流式读取；下载完成后的文件移动放到工作线程，避免阻塞 CDP 事件线程；修复最后一个线程退出/入队竞态和 `show_msg` 透传。
- 外部 `DrissionRecord` 替换为内置 `_record`（DrissionRecord 2.0.2 源码），下载日志等内部使用不再需要单独安装；Excel 支持由 `openpyxl` 提供。
- 依赖移除 `DrissionGet`、`DrissionRecord`，新增 `curl_cffi>=0.17.1`、`openpyxl`。

## 浏览器用户目录

- 使用 `use_system_user_path(True)`（未启用 `old_ver`）时，不再把系统 Chrome/Edge 用户目录复制到临时目录，而是创建目录链接（Windows 使用 `mklink /J` junction，其他平台使用 symlink）。
- 启动更快、不占额外磁盘；但会直接使用系统真实配置目录，可能与正在运行的系统浏览器冲突。需要隔离环境时请指定独立的用户数据目录。
- 退出清理只删除链接，不会删除系统真实目录；链接创建失败会抛出 `RuntimeError`。

## 性能优化

- `SessionPage` 按 response/encoding 缓存 lxml 根树，重复查找元素不再重新解析整页；`TLDExtract` 按后缀表缓存。
- 元素查找：延迟解析 `objectId`，复用 `describeNode` 返回的标签；XPath JS 缓存；多选只派发一次 `change`。
- 点击/状态：`viewport_click_point` 单次 `getBoxModel`，`is_clickable` 合并 JS，`is_displayed` 单次 JS。
- 框架：递归遍历 `frameTree`，一次注册全部子帧。
- 其他：`str.translate` 清理空白字符，优化 `any_of_s` / `any_of_c` 循环，`ChromiumTab` 创建改用 `Event` 等待，配置解析移除 `exec`，并修复下载/配置相关隐患。

## 版本与依赖对比

| 项目 | 上游原版（dev） | 本仓库 |
|---|---|---|
| 版本 | 5.0.0b1 | 5.0.1 |
| Python | >=3.6 | >=3.10 |
| HTTP 请求 | requests | curl_cffi>=0.17.1 |
| 下载器 | 外部 DrissionGet | 内置 DrissionGet |
| 数据记录 | 外部 DrissionRecord | 内置 DrissionRecord 2.0.2 |
| 请求拦截 | 无内置 fulfill | `set.fulfill()` |
| 动作录制 | 无 | `page.recorder` |
| 系统浏览器配置 | 复制目录 | 目录链接 |

--- 

# 📝 使用条款

允许任何人以个人身份使用或分发本项目源代码，但仅限于学习和合法非盈利目的。
个人或组织如未获得版权持有人授权，不得将本项目以源代码或二进制形式用于商业行为。

使用本项目需满足以下条款，如使用过程中出现违反任意一项条款的情形，授权自动失效。
- 禁止将DrissionPage应用到任何可能违反当地法律规定和道德约束的项目中
- 禁止将DrissionPage用于任何可能有损他人利益的项目中
- 禁止将DrissionPage用于攻击与骚扰行为
- 遵守Robots协议，禁止将DrissionPage用于采集法律或系统Robots协议不允许的数据

使用DrissionPage发生的一切行为均由使用人自行负责。
因使用DrissionPage进行任何行为所产生的一切纠纷及后果均与版权持有人无关，
版权持有人不承担任何使用DrissionPage带来的风险和损失。
版权持有人不对DrissionPage可能存在的缺陷导致的任何损失负任何责任。

---  

# ☕ 请我喝咖啡

作者是个人开发者，开发和写文档工作量较为繁重。

如果本项目对您有所帮助，不妨打赏一下作者 ：）

![](https://drissionpage.cn/img/code.jpg)
