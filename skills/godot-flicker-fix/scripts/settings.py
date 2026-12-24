#!/usr/bin/env python3
"""settings.py <project folder> [--write]   Check (or set) the project.godot settings that stop edge flicker in Movie Maker renders.

Without --write it only reports. With --write it saves project.godot.bak-flicker (once) and sets TAA on and 3D scale 2.0.
It never touches MSAA: 2x MSAA alone made two of our scenes blink more, so an existing value is reported, not changed.
A script that sets the same properties on the viewport at run time wins over these; scripts are searched for that."""
import pathlib, re, shutil, sys

WANT = {'anti_aliasing/quality/use_taa': 'true', 'scaling_3d/scale': '2.0'}      # [rendering] section, Godot 4.x names
DEFAULT = {'anti_aliasing/quality/use_taa': 'false', 'scaling_3d/scale': '1.0', 'anti_aliasing/quality/msaa_3d': '0'}


def section(lines, name):
    """(first line after the header, line after the section's last) or None."""
    start = next((i for i, l in enumerate(lines) if l.strip() == f'[{name}]'), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r'\[[^\]]+\]\s*$', lines[i])), len(lines))
    return start + 1, end


def read(lines, key):
    s = section(lines, 'rendering')
    if s:
        for i in range(*s):
            m = re.match(re.escape(key) + r'\s*=\s*(.+?)\s*$', lines[i])
            if m:
                return i, m.group(1)
    return None, None


def main():
    args = [a for a in sys.argv[1:] if a != '--write']
    if len(args) != 1:
        sys.exit(__doc__)
    root = pathlib.Path(args[0]).expanduser()
    f = root / 'project.godot' if root.is_dir() else root
    if not f.is_file():
        sys.exit(f'no project.godot in {root}')
    write = '--write' in sys.argv
    lines = f.read_text(encoding='utf-8').split('\n')
    _, method = read(lines, 'renderer/rendering_method')
    if method and method.strip('"') != 'forward_plus':
        print(f'NOTE   renderer is {method}: TAA works only in Forward+, so use_taa will do nothing here')
    todo = []
    for key, want in WANT.items():
        i, have = read(lines, key)
        ok = have is not None and (float(have) >= float(want) if key.endswith('scale') else have == want)
        print(('OK    ' if ok else 'CHANGE'), f'rendering/{key} = {have or DEFAULT[key] + " (default)"}' + ('' if ok else f' -> {want}'))
        if not ok:
            todo.append((key, want))
    _, msaa = read(lines, 'anti_aliasing/quality/msaa_3d')
    print('INFO  ', f'rendering/anti_aliasing/quality/msaa_3d = {msaa or "0 (default, off)"}; not changed, measure it if it is on')
    for g in sorted(f.parent.rglob('*.gd')):
        for n, l in enumerate(g.read_text(encoding='utf-8', errors='ignore').split('\n'), 1):
            if re.search(r'\b(use_taa|scaling_3d_scale|msaa_3d)\s*=[^=]', l) and not l.lstrip().startswith('#') and g.name != 'flicker_guard.gd':
                print('SCRIPT', f'{g.relative_to(f.parent)}:{n} sets it at run time and wins: {l.strip()[:90]}')
    if not write or not todo:
        return
    bak = f.with_name('project.godot.bak-flicker')
    if not bak.exists():
        shutil.copy2(f, bak)
    for key, want in todo:
        i, _ = read(lines, key)
        if i is not None:
            lines[i] = f'{key}={want}'
            continue
        s = section(lines, 'rendering')
        if s is None:
            lines = '\n'.join(lines).rstrip('\n').split('\n') + ['', '[rendering]', '', f'{key}={want}', '']
        else:
            at = s[1]
            while at > s[0] and not lines[at - 1].strip():
                at -= 1
            lines.insert(at, f'{key}={want}')
    f.write_text('\n'.join(lines), encoding='utf-8')
    print(f'saved {f} (the first version is in {bak.name})')


main()
