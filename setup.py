# -*- coding:utf-8 -*-
import re
from pathlib import Path

from setuptools import setup, find_namespace_packages

# 单一版本源：只改 DrissionPage/version.py 即可，构建版本自动跟随
_version_file = Path(__file__).parent / 'DrissionPage' / 'version.py'
_match = re.search(r"^__version__\s*=\s*['\"]([^'\"]+)['\"]",
                   _version_file.read_text(encoding='utf-8'), re.M)
if not _match:
    raise RuntimeError(f'无法读取版本号：{_version_file}')
VERSION = _match.group(1)

with open("README.md", "r", encoding='utf-8') as fh:
    long_description = fh.read()

setup(
    name="DrissionPage",
    version=VERSION,
    author="g1879",
    author_email="g1879@qq.com",
    description="Python based web automation tool. It can control the browser and send and receive data packets.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    # license="BSD",
    keywords="DrissionPage",
    url="https://DrissionPage.cn",
    include_package_data=True,
    # 多数内部目录没有 __init__.py，find_packages() 会漏掉并触发 BuildBackendWarning
    packages=find_namespace_packages(include=['DrissionPage*'], exclude=['*__pycache__*']),
    zip_safe=False,
    install_requires=[
        'lxml',
        'curl_cffi>=0.17.1',
        'cssselect',
        'openpyxl',
        'websocket-client',
        'click',
        'tldextract>=3.4.4',
        'psutil',
        'ftfy'
    ],
    classifiers=[
        "Programming Language :: Python :: 3.10",
        "Development Status :: 4 - Beta",
        "Topic :: Utilities",
        # "License :: OSI Approved :: BSD License",
    ],
    python_requires='>=3.10',
    entry_points={
        'console_scripts': [
            'dp = DrissionPage._functions.cli:main',
        ],
    },
)
