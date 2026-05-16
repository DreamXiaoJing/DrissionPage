# -*- coding:utf-8 -*-
from .._browsers.chromium import Chromium


class BrowserPermSetter(object):
    _owner: Chromium = ...
    _cid: str = ...

    def __init__(self, owner: Chromium):
        ...

    def geolocation(self, allow: bool = True) -> None:
        """读取地理信息权限
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def notifications(self, allow: bool = True) -> None:
        """通知权限
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def push(self, allow: bool = True) -> None:
        """推送权限
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def midi(self, allow: bool = True, sysex: bool = None) -> None:
        """读取设备信息权限
        :param allow: 允许或禁止
        :param sysex: 是否使用系统独占消息发送
        :return: None
        """
        ...

    def camera(self, allow: bool = True, panTiltZoom:bool=None) -> None:
        """使用照相机权限
        :param allow: 允许或禁止
        :param panTiltZoom: 是否允许变焦
        :return: None
        """
        ...

    def microphone(self, allow: bool = True) -> None:
        """使用电话权限
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def background_fetch(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def background_sync(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def persistent_storage(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def ambient_light_sensor(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def accelerometer(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def gyroscope(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def magnetometer(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def screen_wake_lock(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def nfc(self, allow: bool = True) -> None:
        """nfc权限
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def display_capture(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def clipboard_read(self, allow: bool = True, allowWithoutSanitization:bool=None) -> None:
        """剪贴板读取权限
        :param allow: 允许或禁止
        :param allowWithoutSanitization: 是否允许不进行清理操作
        :return: None
        """
        ...

    def clipboard_write(self, allow: bool = True, allowWithoutSanitization:bool=None) -> None:
        """剪贴板写入权限
        :param allow: 允许或禁止
        :param allowWithoutSanitization: 是否允许不进行清理操作
        :return: None
        """
        ...

    def payment_handler(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def idle_detection(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def periodic_background_sync(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def system_wake_lock(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def storage_access(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def window_management(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def local_fonts(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def top_level_storage_access(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def captured_surface_control(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def speaker_selection(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def keyboard_lock(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def pointer_lock(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def fullscreen(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def web_app_installation(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def local_network_access(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def local_network(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def loopback_network(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...

    def geolocation_approximate(self, allow: bool = True) -> None:
        """
        :param allow: 允许或禁止
        :return: None
        """
        ...
