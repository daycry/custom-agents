from _projection_check import run


def check(adapter, cfg):
    probes = adapter.health(cfg)['capacidades'][:3]
    return 3 if len(probes) == 3 and all(p['estado']=='sano' for p in probes) else 0


if __name__ == '__main__':
    raise SystemExit(run('claude-mem', 'CLAUDE_MEM_IT_URL', check))
