"""CU CA-22: check the control center stylesheet without a browser."""
from itertools import product
from pathlib import Path
import re

import pytest


CSS = Path(__file__).resolve().parents[1] / 'skills/plugin-panel/assets/control-center.css'
FOREGROUNDS = ('--muted', '--subtle')
BACKGROUNDS = ('--surface', '--raised', '--bg')

# Inventory of all 63 undersized declarations, with four selectors repeated in media queries.
AUXILIARY_SELECTORS = frozenset("""
.eyebrow
.brand small
.workspace-label
.palette-trigger kbd
.nav-label
.nav-count
.live-label
.local-status small
.connection-state
.local-avatar
.page-heading .eyebrow
.button.small
.workspace-footer
.metric-card small
.panel-head .small-muted
.runtime-chip
.compact-row small
.compact-progress small
.segmented button
.date
.plan-card-bottom
.kanban-column h3
.column-count
.task-card small
.task-card-footer
.task-card-footer .badge
.column-empty
.session-row .provider-mark
.session-row small
.provider-label
.conversation-header .muted
.chat-message-avatar
.chat-message-header
.chat-message time
.composer-footer>span
.session-inspector .small-muted
.session-inspector h3
.context-section h4
.pill
.tool-row
.tool-row strong
.tool-row small
.request-card pre
.agent-node p
.timeline-item small
.timeline-item time
.detail-list dt
.knowledge-meta
.comment header
.comment time
.dialog-heading .eyebrow
.field-help
.native-limits
.heading-actions .button
.breadcrumbs
.metric-label
.markdown pre
.native-session-card code
.native-session-card .pill
""".strip().splitlines())


@pytest.fixture(scope='module')
def rules():
    css = re.sub(r'/\*.*?\*/', '', CSS.read_text(encoding='utf-8'), flags=re.S)
    # Leaf blocks include the declarations inside media queries.
    return [(selector.strip(), body) for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css)]


def theme_palette(rules, theme):
    palette = {}
    found_theme = False
    for selector, body in rules:
        themed = selector.replace('"', '').replace("'", '') == f':root[data-theme={theme}]'
        if selector == ':root' or themed:
            palette.update(re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', body))
        found_theme |= themed
    assert theme == 'dark' or found_theme, f'Missing {theme} theme'
    return palette


def luminance(color):
    assert re.fullmatch(r'#(?:[0-9a-f]{3}|[0-9a-f]{6})', color, re.I), color
    rgb = color[1:]
    if len(rgb) == 3:
        rgb = ''.join(digit * 2 for digit in rgb)
    channels = [int(rgb[i:i+2], 16) / 255 for i in (0, 2, 4)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    return sum(channel * weight for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


@pytest.mark.parametrize('theme', ('dark', 'light'))
def test_secondary_text_contrast_in_each_theme(rules, theme):
    palette = theme_palette(rules, theme)
    missing = set(FOREGROUNDS + BACKGROUNDS) - palette.keys()
    assert not missing, f'Missing colors in {theme}: {sorted(missing)}'
    failures = []
    for foreground, background in product(FOREGROUNDS, BACKGROUNDS):
        darker, lighter = sorted(luminance(palette[token].strip()) for token in (foreground, background))
        ratio = (lighter + 0.05) / (darker + 0.05)
        if ratio < 4.5:
            failures.append(f'{foreground} on {background}: {ratio:.3f}:1')
    assert not failures, '\n'.join(failures)


def test_auxiliary_text_is_at_least_11px(rules):
    covered = set()
    undersized = []
    for selectors, body in rules:
        members = {re.sub(r'\s*>\s*', '>', ' '.join(s.split())) for s in selectors.split(',')}
        for value in re.findall(r'(?:^|;)\s*font-size\s*:\s*([^;]+)', body):
            size = re.fullmatch(r'(\d+(?:\.\d+)?)px\s*(?:!\s*important)?', value.strip())
            if size:
                covered.update(members)
                if float(size[1]) < 11:
                    undersized.append(f'{selectors}: {size[1]}px')
    assert not (missing := AUXILIARY_SELECTORS - covered), f'Missing size declarations: {sorted(missing)}'
    assert not undersized, '\n'.join(undersized)


@pytest.mark.parametrize('theme', ('dark', 'light'))
def test_component_contrast_in_each_theme(rules, theme):
    """Cover inherited text on interactive surfaces and explicit component colors."""
    palette = theme_palette(rules, theme)
    failures = []

    def check(label, fg, bg):
        dark, light = sorted(map(luminance, (fg, bg)))
        ratio = (light + 0.05) / (dark + 0.05)
        if ratio < 4.5:
            failures.append(f'{label} {fg}/{bg} {ratio:.3f}')

    for fg, bg in product(('--text', '--muted', '--subtle', '--accent', '--teal', '--amber', '--danger'),
                          ('--bg', '--surface', '--raised', '--sidebar', '--hover', '--accent-soft')):
        check(f'{fg} on {bg}', palette[fg], palette[bg])

    def colors(selector):
        result = {}
        for selectors, body in rules:
            if selector in (s.strip() for s in selectors.split(',')):
                for key, value in re.findall(r'(?:^|;)\s*(color|background)\s*:\s*([^;]+)', body):
                    result[key] = palette[value[4:-1]] if value.startswith('var(') else value
        return result

    for selector in ('.skip-link', '.send-button', '.markdown code', '.timeline-mark', '.provider-mark',
                     '.provider-mark.codex', '.provider-mark.claude-code', '.provider-mark.opencode',
                     '.badge.neutral', '.badge.active', '.badge.success', '.badge.warning', '.badge.error'):
        pair = colors(selector)
        pair.update(colors(f':root[data-theme={theme}] {selector}'))
        check(selector, pair['color'], pair['background'])

    for selector in ('.button.primary', '.button.primary:hover', '.brand-symbol'):
        base = colors(selector.split(':')[0])
        stops = re.findall(r'#[0-9a-f]{6}', colors(selector)['background'])
        assert len(stops) == 2, selector
        for stop in stops:
            check(selector, base['color'], stop)
            if selector == '.brand-symbol':
                check(selector + ' span', colors(selector + ' span')['color'], stop)

    assert not failures, '\n'.join(failures)
