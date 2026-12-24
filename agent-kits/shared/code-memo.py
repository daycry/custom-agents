"""Compile each Python file once per process, without sharing module instances.

The hooks load plugin modules by path and every load creates a new instance on purpose, so each caller keeps
its own state. With bytecode files disabled, every load also compiled the file again: `local-read.py` was
compiled 21 times in one SessionStart. `install()` keeps the compiled code in memory; the loader still reads
the file each time and the code is reused only when the bytes are the same, so a changed file is compiled
again. Nothing is written to disk and no loader changes: their own checks run as before.

Only the entry point of a short-lived hook process calls `install()`; importing this module changes nothing.
"""
import importlib.machinery


def install():
    """Wrap the compile step of the standard source loader for the rest of this process (idempotent)."""
    loader = importlib.machinery.SourceFileLoader
    compile_source = loader.source_to_code
    if getattr(compile_source, 'code_memo', False):
        return
    memo = {}   # path -> (source bytes, code): one entry per file, the last content seen

    def source_to_code(self, data, path, *args, **options):
        if options or not isinstance(data, bytes):      # explicit optimization level, AST or text: not ours
            return compile_source(self, data, path, *args, **options)
        known = memo.get(path)
        if known is None or known[0] != data:
            known = memo[path] = (data, compile_source(self, data, path, *args))
        return known[1]

    source_to_code.code_memo = True
    loader.source_to_code = source_to_code
