"""Punto de entrada del servidor MCP falso local para pruebas."""

from contextlib import contextmanager
from time import sleep as default_sleep


@contextmanager
def mcp_fake_server(*, bearer, tools=(), script=None, sleep=default_sleep):
    yield None
