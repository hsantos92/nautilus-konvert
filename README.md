# Nautilus Konvert

A native **Konvert** submenu in GNOME Files. Right-click a supported file and
choose **Konvert → Convert to WebP**, **Compress Video**, or another action.

This independent extension integrates [Konvert](https://github.com/enesehs/konvert)
with Nautilus through its Python extension API. It replaces the extra trip through
**Scripts → Konvert** with a direct context-menu entry.

## Features

- Actions for images, video, audio, PDF, DOCX, and UDF files.
- Batch conversions for selections in the same category; Merge to PDF for multiple images.
- Reads enabled actions from Konvert's `config.toml` whenever the menu opens.
- Settings shortcut, asynchronous conversion, and error notifications.
- Passes filenames directly to Konvert without a shell.
- Hides the menu for directories, remote URIs, unsupported files, and mixed categories.

The action registry follows Konvert 0.5.2. Additional conversion tools such as
FFmpeg, ImageMagick, Ghostscript, or LibreOffice depend on the selected action.
Run `konvert --doctor` to check them. Conversion behavior, output location,
quality, and overwrite policy are controlled by Konvert and its settings.

## Requirements

- Nautilus 43 or newer with the Nautilus 4.0 or 4.1 extension API
- Python 3.11 or newer, PyGObject, and nautilus-python
- Konvert 0.5.2

On Arch Linux, install `nautilus-python` and `python-gobject` with pacman and
`konvert` or `konvert-bin` from the AUR. On Debian/Ubuntu the extension bindings
are called `python3-nautilus` and `python3-gi`; install Konvert separately.

## Install

From this repository, as your normal user:

```sh
python3 install.py --hide-scripts
nautilus -q
```

Reopen Files, select a supported local file, and right-click **Konvert**.
`nautilus -q` closes Files windows; finish any file operations first.

The installer copies one module into
`~/.local/share/nautilus-python/extensions/`. `--hide-scripts` moves the old
`nautilus/scripts/Konvert` folder into `nautilus-konvert/backup/Konvert` beneath
the same data directory. Omit that flag to keep both menus. `XDG_DATA_HOME` and
`XDG_CONFIG_HOME` are respected.

Konvert may recreate its Scripts menu when synchronizing integrations or saving
settings. The native menu continues working. The installer never overwrites an
existing script backup; inspect that backup before moving newly generated scripts.

## Update and uninstall

After pulling an update, run `python3 install.py` and restart Files.

```sh
python3 install.py --uninstall
nautilus -q
```

Uninstall restores the script backup if no new Scripts/Konvert directory exists.
Otherwise it preserves both directories and prints the backup location.
Konvert itself and its settings are not removed.

## Development and troubleshooting

```sh
python3 -m unittest discover -s tests -v
```

Tests use the actual Nautilus GI menu objects, without opening Files. They cover
category filtering, batch actions, settings reloads, unsafe filename characters,
and asynchronous process launch. Desktop menu visibility still requires a check
in a running Nautilus session.

If the menu is missing, check `konvert --version`, installed extension bindings,
and `journalctl --user -b` for Python import errors. Restart the process with
`nautilus -q`; closing a window may leave the process running. For unsupported
formats and remote files, use the Konvert CLI on a local copy.

## License and attribution

GPL-3.0-or-later. Action metadata is adapted from Konvert 0.5.2 by enesehs and
contributors. See [NOTICE](NOTICE) and [LICENSE](LICENSE). This project is an
independent integration, not an official Konvert release.
