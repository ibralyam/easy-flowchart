#!/usr/bin/env python3
"""Build dist/easy-flowchart.skill and dist/easy-flowchart.zip (same zip, skill folder at its top level).

The same file works for Claude.ai upload and as a plain zip for other tools.
Usage: python3 scripts/build_release.py
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = 'easy-flowchart'
SRC = os.path.join(ROOT, 'skills', SKILL)
OUT = os.path.join(ROOT, 'dist')


def main():
    os.makedirs(OUT, exist_ok=True)
    targets = [os.path.join(OUT, SKILL + '.skill'), os.path.join(OUT, SKILL + '.zip')]
    files = []
    for base, dirs, names in os.walk(SRC):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__')
        for n in sorted(names):
            if n.endswith('.pyc'):
                continue
            files.append(os.path.join(base, n))
    for target in targets:
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in files:
                arc = os.path.join(SKILL, os.path.relpath(f, SRC))
                info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if f.endswith('.py') else 0o644) << 16
                with open(f, 'rb') as fh:
                    z.writestr(info, fh.read())
        print('built', target, '(%d files)' % len(files))
    return 0


if __name__ == '__main__':
    sys.exit(main())
