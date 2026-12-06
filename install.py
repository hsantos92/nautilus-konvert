#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Install/uninstall for the current user, with reversible script-menu backup."""
import argparse
import os
from pathlib import Path
import shutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uninstall', action='store_true')
    parser.add_argument('--hide-scripts', action='store_true',
                        help='Move the old Scripts/Konvert menu to a backup')
    args = parser.parse_args()
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    target = data / 'nautilus-python/extensions/nautilus_konvert.py'
    scripts = data / 'nautilus/scripts/Konvert'
    backup = data / 'nautilus-konvert/backup/Konvert'
    if args.uninstall:
        target.unlink(missing_ok=True)
        if backup.exists() and not scripts.exists():
            scripts.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(backup), str(scripts))
            print('Restored the original Scripts/Konvert menu.')
        elif backup.exists():
            print(f'Scripts already exist; preserved backup at {backup}')
        print(f'Removed {target}')
    else:
        import gi
        try:
            gi.require_version('Nautilus', '4.1')
        except ValueError:
            gi.require_version('Nautilus', '4.0')
        from gi.repository import Nautilus  # noqa: F401
        if not shutil.which('konvert'):
            parser.error('Install Konvert before installing this extension.')
        source = Path(__file__).resolve().parent / 'nautilus_konvert.py'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        print(f'Installed {target}')
        if args.hide_scripts and scripts.exists():
            if backup.exists():
                print(f'Backup already exists at {backup}; left Scripts menu unchanged.')
            else:
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(scripts), str(backup))
                print(f'Backed up old Scripts menu to {backup}')
    print('Run nautilus -q, then reopen Files to reload extensions.')


if __name__ == '__main__':
    main()
