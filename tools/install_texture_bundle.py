#!/usr/bin/env python3
"""Install or reverse a large source-bound DDS/PNG bundle, without starting PCSX2."""
import argparse
import json
from pathlib import Path

from _bootstrap import ROOT
from mysticnights.texture_bundle import install, rollback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--rollback', action='store_true')
    args = parser.parse_args()
    if args.rollback:
        if args.package or args.data_dir:
            parser.error('Rollback takes only --receipt')
        report = rollback(args.receipt); verb = 'ROLLBACK'
    else:
        if not args.package or not args.data_dir:
            parser.error('Install requires --package and --data-dir')
        report = install(args.package, args.data_dir, args.receipt); verb = 'INSTALL'
    print(f"TEXTURE_BUNDLE {verb} PASS files={len(report['files'])} serial={report['serial']} "
          f"state={report['state']} emulator=not-launched")
    print(json.dumps({k: report[k] for k in ('profile', 'textures_directory')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
