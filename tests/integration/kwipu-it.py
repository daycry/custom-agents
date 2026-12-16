from _projection_check import run


def check(adapter, cfg):
    deadline = adapter.common.deadline(cfg)
    if not adapter._healthy(cfg, deadline):
        return 0
    # A disposable project must have no indexed chunks before the test.
    adapter._read_snapshot(cfg, adapter._limits(cfg), deadline, {})
    return 2


if __name__ == '__main__':
    raise SystemExit(run('kwipu', 'KWIPU_IT_URL', check))
