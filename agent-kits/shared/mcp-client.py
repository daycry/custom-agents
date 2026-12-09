"""Generic MCP client over HTTP."""


def http_request(url, *, method, body=None, headers=None, allow_remote=False, write=False, clock=None):
    """Make a bounded HTTP request for MCP and direct HTTP callers."""
    pass


class McpClient:
    def __init__(self, base_url, *, bearer, allow_remote=False, clock=None):
        pass

    def initialize(self):
        pass

    def list_tools(self):
        pass

    def call_tool(self, name, arguments, *, write=False):
        pass
