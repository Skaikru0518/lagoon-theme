"""Patch theme-converter output with colors the converter does not know about.

The converter targets VS 2022, so on VS 2026 the new Fluent shell (title bar, tool windows,
tabs, status bar) and a few C# classifications fall back to the stock Dark/Light theme.
VS 2026's own tinted themes (e.g. Theme.CoolSlate.pkgdef) override the same Shell/ShellInternal
tokens set here. The converter also writes some entries with only a background or only a
foreground, which drops the other half (e.g. dark-on-dark Quick Info tooltips); those halves are
filled from the stock theme of the local Visual Studio install.
Safe to re-run: values are merged into the existing pkgdef.

Usage: python vs2026.py   (after regenerating lagoon-*.pkgdef with theme-converter;
                           set VS_IDE to <VS install>/Common7/IDE if auto-detection fails)
"""
import glob
import os
import struct
import uuid

from pkgdef import CT_RAW, decode, encode, read_pkgdef, rgba, write_pkgdef

SHELL = uuid.UUID('73708ded-2d56-4aad-b8eb-73b20d3f4bff')
SHELL_INTERNAL = uuid.UUID('5af241b7-5627-4d12-bfb1-2b67d11127d7')
ROSLYN = uuid.UUID('75a05685-00a8-4ded-bae5-e7a50bfa929a')
TEXT_MANAGER = uuid.UUID('58e96763-1d3b-4e05-b6ba-ff7115fd0b7b')
ENVIRONMENT = uuid.UUID('624ed9c3-bdfd-41fa-96c3-7c824ea32e3d')
EDITOR_TOOLTIP = uuid.UUID('a9a5637f-b2a8-422e-8fb5-dfb4625f0111')

STOCK_THEMES = {'dark': '1ded0138-47ce-435e-84ef-9ec1f439b749',
                'light': 'de3dbbcd-f642-433c-8353-8f1df4370aba'}

# category name -> (guid, {color name: background}) ; FG marks foreground values
FG = 'fg:'

OVERRIDES = {
    'dark': {
        'Shell': (SHELL, {
            'AccentFillDefault': '#4DBDA8', 'AccentFillSecondary': '#4DBDA8E5',
            'AccentFillTertiary': '#4DBDA8CC', 'AccentFillSenary': '#4DBDA81F',
            'AccentFillAlt': '#A6E3D7', 'AccentFillSelectedTextBackground': '#2D7A72',
            'AccentFillSelectedTextBackgroundSubtle': '#4DBDA866',
            'AccentTextFillPrimary': '#7FD6C6', 'AccentTextFillSecondary': '#7FD6C6',
            'AccentTextFillTertiary': '#4DBDA8', 'TextOnAccentFillPrimary': '#05100E',
            'SolidBackgroundFillBaseAlt': '#07090C', 'SolidBackgroundFillSecondary': '#0D1015',
            'SolidBackgroundFillBase': '#11141A', 'SolidBackgroundFillTertiary': '#0F1217',
            'SolidBackgroundFillQuaternary': '#161A21', 'SolidBackgroundFillQuinary': '#1E2733',
            'SolidBackgroundFillSenary': '#22303B', 'SurfaceBackgroundFillDefault': '#161A21',
            'SurfaceStrokeDefault': '#36424E66', 'LayerFillDefault': '#1E27334D',
            'CardStrokeDefaultSolid': '#0F1217', 'CardStrokeDefaultSolidAlt': '#07090C',
            'ControlSolidFillDefault': '#36424E', 'ControlFillActiveInput': '#0D1015B2',
            'SmokeFillInverse': '#0F1217B2', 'FocusStrokeOuter': '#4DBDA8',
            'TextFillPrimary': '#D4DCE3', 'TextFillSecondary': '#B6BEC7',
            'TextFillTertiary': '#828E96', 'TextFillDisabled': '#565F69',
            'HyperlinkFillPrimary': '#82D6E6', 'HyperlinkFillSecondary': '#5FC2D6',
            'HyperlinkFillTertiary': '#5FC2D6E6',
            'SystemFillAttention': '#5FC2D6', 'SystemFillCaution': '#E0B458',
            'SystemFillCautionBackground': '#3A2F18', 'SystemFillCritical': '#E66A6A',
            'SystemFillCriticalBackground': '#3A1A1A', 'SystemFillSuccess': '#88A496',
            'SystemFillSuccessBackground': '#17302A', 'SystemFillSolidNeutral': '#828E96',
            'SystemFillSolidAttentionBackground': '#161A21',
            'SystemFillSolidNeutralBackground': '#161A21',
        }),
        'ShellInternal': (SHELL_INTERNAL, {
            'EnvironmentBackground': '#0D1015', 'EnvironmentBody': '#0D1015',
            'EnvironmentBodyText': '#D4DCE3', 'EnvironmentHeader': '#0D1015',
            'EnvironmentHeaderInactive': '#0D1015', 'EnvironmentTab': '#0F1217',
            'EnvironmentTabInactive': '#0F1217', 'EnvironmentBorder': '#2D7A72',
            'EnvironmentBorderInactive': '#22303B', 'EnvironmentLogo': '#4DBDA8',
            'EnvironmentIndicator': '#4DBDA860',
            'StatusBarBackgroundFillBuilding': '#5C5292',
            'StatusBarBackgroundFillDebugging': '#2D7A72',
            'StatusBarBackgroundFillSolutionLoading': '#1F3B39',
        }),
        'Roslyn Text Editor MEF Items': (ROSLYN, {
            'local name': FG + '#8E94A6', 'parameter name': FG + '#BCC4CD',
            'extension method name': FG + '#6B9AC2', 'operator - overloaded': FG + '#9AA2AC',
            'punctuation': FG + '#9AA2AC',
        }),
        'Text Editor Text Manager Items': (TEXT_MANAGER, {'Indicator Margin': '#11141A'}),
        'Environment': (ENVIRONMENT, {'ToolTip': FG + '#B6BEC7', 'ToolTipHintText': '#828E96'}),
        'Editor Tooltip': (EDITOR_TOOLTIP, {'Plain Text': FG + '#B6BEC7'}),
    },
    'light': {
        'Shell': (SHELL, {
            'AccentFillDefault': '#0E8C7A', 'AccentFillSecondary': '#0E8C7AE5',
            'AccentFillTertiary': '#0E8C7ACC', 'AccentFillSenary': '#0E8C7A1F',
            'AccentFillSelectedTextBackground': '#0E8C7A',
            'AccentFillSelectedTextBackgroundSubtle': '#0E8C7A40',
            'AccentTextFillPrimary': '#0C7A6B', 'AccentTextFillSecondary': '#0C7A6B',
            'AccentTextFillTertiary': '#0E8C7A', 'TextOnAccentFillPrimary': '#FFFFFF',
            'SolidBackgroundFillBaseAlt': '#D2E0DD', 'SolidBackgroundFillSecondary': '#E6EFED',
            'SolidBackgroundFillBase': '#F2F7F6', 'SolidBackgroundFillTertiary': '#EAF2F0',
            'SolidBackgroundFillQuaternary': '#F7FAF9', 'SolidBackgroundFillQuinary': '#E2EEEB',
            'SolidBackgroundFillSenary': '#DCEBE7', 'SurfaceBackgroundFillDefault': '#F7FAF9',
            'ControlSolidFillDefault': '#C2D6D2', 'FocusStrokeOuter': '#0E8C7A',
            'TextFillPrimary': '#1A2B2E', 'TextFillSecondary': '#2A3B3E',
            'TextFillTertiary': '#5E7472', 'TextFillDisabled': '#8AA0A0',
            'HyperlinkFillPrimary': '#1F8FA8', 'HyperlinkFillSecondary': '#2BA0BB',
            'HyperlinkFillTertiary': '#2BA0BBE6',
            'SystemFillAttention': '#1F8FA8', 'SystemFillCaution': '#B8841E',
            'SystemFillCautionBackground': '#FAF0DC', 'SystemFillCritical': '#CC4B4B',
            'SystemFillCriticalBackground': '#FBE6E6', 'SystemFillSuccess': '#1E9E78',
            'SystemFillSuccessBackground': '#DDF2EA',
        }),
        'ShellInternal': (SHELL_INTERNAL, {
            'EnvironmentBackground': '#E6EFED', 'EnvironmentBody': '#E6EFED',
            'EnvironmentBodyText': '#1A2B2E', 'EnvironmentHeader': '#E6EFED',
            'EnvironmentHeaderInactive': '#E6EFED', 'EnvironmentTab': '#EAF2F0',
            'EnvironmentTabInactive': '#EAF2F0', 'EnvironmentBorder': '#0E8C7A',
            'EnvironmentBorderInactive': '#C2D6D2', 'EnvironmentLogo': '#0E8C7A',
            'EnvironmentIndicator': '#0E8C7A80',
            'StatusBarBackgroundFillBuilding': '#7C5CD4',
            'StatusBarBackgroundFillDebugging': '#3DA697',
            'StatusBarBackgroundFillSolutionLoading': '#2476B8',
        }),
        'Roslyn Text Editor MEF Items': (ROSLYN, {
            'local name': FG + '#2A3B3E', 'parameter name': FG + '#3A4D50',
            'extension method name': FG + '#7C5CD4', 'operator - overloaded': FG + '#5E7472',
            'punctuation': FG + '#5E7472',
        }),
        'Text Editor Text Manager Items': (TEXT_MANAGER, {'Indicator Margin': '#F2F7F6'}),
        'Environment': (ENVIRONMENT, {'ToolTip': FG + '#2A3B3E', 'ToolTipHintText': '#5E7472'}),
        'Editor Tooltip': (EDITOR_TOOLTIP, {'Plain Text': FG + '#2A3B3E'}),
    },
}


def vs_ide():
    if os.environ.get('VS_IDE'):
        return os.environ['VS_IDE']
    found = sorted(glob.glob('C:/Program Files/Microsoft Visual Studio/*/*/Common7/IDE'))
    if not found:
        raise SystemExit('Visual Studio not found; set VS_IDE to <install>/Common7/IDE')
    return found[-1]


def stock_colors(theme_id):
    """(category guid, color name) -> entry, from every pkgdef of the stock theme."""
    colors = {}
    for path in glob.glob(os.path.join(vs_ide(), '**', '*.pkgdef'), recursive=True):
        try:
            sections = read_pkgdef(path)
            for key, values in sections:
                if theme_id in key.lower() and '"Data"' in values:
                    for guid, entries in decode(values['"Data"'])[1]:
                        for name, entry in entries.items():
                            colors[(guid, name)] = entry
        except (UnicodeDecodeError, OSError, AssertionError, IndexError, struct.error):
            continue  # not a theme pkgdef we can read
    return colors


def fill_halves(sections, stock):
    for _, values in sections:
        if '"Data"' not in values:
            continue
        version, cats = decode(values['"Data"'])
        for guid, entries in cats:
            for name, entry in entries.items():
                base = stock.get((guid, name))
                for i in (0, 2):  # background, foreground
                    if base and entry[i] == 0 and base[i] != 0:
                        entry[i], entry[i + 1] = base[i], base[i + 1]
        values['"Data"'] = encode(version, cats)


def patch(path, overrides, stock):
    sections = read_pkgdef(path)
    fill_halves(sections, stock)
    theme_key = sections[0][0]
    for category, (guid, colors) in overrides.items():
        key = f'{theme_key}\\{category}'
        found = next((vals for k, vals in sections if k == key), None)
        if found is None:
            found = {'"Data"': encode(11, [(guid, {})])}
            sections.append((key, found))
        version, cats = decode(found['"Data"'])
        entries = cats[0][1]
        for name, value in colors.items():
            bt, bv, ft, fv = entries.get(name, [0, None, 0, None])
            if value.startswith(FG):
                ft, fv = CT_RAW, rgba(value[len(FG):])
            else:
                bt, bv = CT_RAW, rgba(value)
            entries[name] = [bt, bv, ft, fv]
        found['"Data"'] = encode(version, cats)
    write_pkgdef(path, sections)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    for variant, overrides in OVERRIDES.items():
        patch(os.path.join(here, f'lagoon-{variant}.pkgdef'), overrides, stock_colors(STOCK_THEMES[variant]))
        print(f'patched lagoon-{variant}.pkgdef')
