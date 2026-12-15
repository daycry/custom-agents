"""Preserve Windows Git environment entries across pytest fixture teardown."""
import os

import pytest


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    # Python restores an empty string in os.environ, but the Windows CRT
    # interprets _wputenv("NAME=") as a deletion. A child inheriting the
    # process environment then sees GIT_CONFIG_COUNT with missing values.
    _empty_values = tuple(name for name, value in os.environ.items()
                          if name.startswith("GIT_CONFIG_VALUE_") and value == "")
    _set_variable = ctypes.WinDLL("kernel32", use_last_error=True).SetEnvironmentVariableW
    _set_variable.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    _set_variable.restype = wintypes.BOOL

    @pytest.hookimpl(hookwrapper=True, tryfirst=True)
    def pytest_runtest_teardown():
        yield
        for name in _empty_values:
            if os.environ.get(name) == "" and not _set_variable(name, ""):
                raise ctypes.WinError(ctypes.get_last_error())
