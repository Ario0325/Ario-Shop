"""Subset the self-hosted woff2 fonts to the glyphs the storefront needs.

Run from the project root (dev-only; needs ``fonttools`` + ``brotli``)::

    python -m pip install fonttools brotli
    python tools/subset_fonts.py

Keeps the full Arabic/Persian + Latin + punctuation ranges, all OpenType
layout features for the Vazir text faces (Arabic joining: init/medi/fina,
rlig, liga, kern, mark, mkmk) and the shaping/tabular features used by the
display face (Estedad variable).  Hinting is dropped: browsers on every
modern platform render unhinted outlines cleanly and the hinting tables were
~40% of each file.  Originals stay available in git history.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / 'static' / 'assets' / 'fonts'

UNICODES = (
    'U+0020-007E,'      # Basic Latin
    'U+00A0-00FF,'      # Latin-1 punctuation (×, », «, …)
    'U+0600-06FF,'      # Arabic block (Persian letters, digits, ZWNJ)
    'U+200C-200F,'      # ZWNJ/ZWJ/LRM/RLM
    'U+2010-2027,'      # dashes, quotes, ellipsis
    'U+2030-205E,'      # per-mille, guillemets, etc.
    'U+2190-2193,'      # arrows
    'U+FB50-FDFF,'      # Arabic presentation forms A
    'U+FE70-FEFF'       # Arabic presentation forms B
)

TARGETS = [
    ('vazir-font-v16.1.0/Vazir.woff2', '*'),
    ('vazir-font-v16.1.0/Vazir-Bold.woff2', '*'),
    ('vazir-font-v16.1.0/Vazir-Medium.woff2', '*'),
    ('vazir-font-v16.1.0/Vazir-Light.woff2', '*'),
    ('estedad/Estedad-Variable.woff2',
     'ccmp,fina,init,isol,locl,medi,rlig,rvrn,kern,mark,mkmk,tnum'),
]


def main() -> None:
    for rel, features in TARGETS:
        target = FONT_DIR / rel
        tmp = target.with_suffix('.subset.woff2')
        subprocess.run(
            [sys.executable, '-m', 'fontTools.subset', str(target),
             f'--unicodes={UNICODES}', f'--layout-features={features}',
             '--no-hinting', '--flavor=woff2', f'--output-file={tmp}'],
            check=True,
        )
        before = target.stat().st_size
        tmp.replace(target)
        print(f'{rel}: {before:,} -> {target.stat().st_size:,} bytes')


if __name__ == '__main__':
    main()
