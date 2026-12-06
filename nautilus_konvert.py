# SPDX-License-Identifier: GPL-3.0-or-later
"""A native Nautilus context menu for the Konvert CLI."""
import logging
import os
from pathlib import Path
import shutil
import tomllib

import gi

try:
    gi.require_version("Nautilus", "4.1")
except ValueError:
    gi.require_version("Nautilus", "4.0")
from gi.repository import Gio, GLib, GObject, Nautilus

# Metadata adapted from enesehs/konvert v0.5.2 src/desktop/dolphin.rs.
# Copyright Konvert contributors; GPL-3.0-or-later. See NOTICE.
# (id, category, label, CLI arguments, enabled by default)
ACTIONS = (('compress_photo', 'photos', 'Compress Image', ('-t', 'compress'), True),
 ('web_opt', 'photos', 'Optimize for Web', ('-t', 'web_opt'), True),
 ('strip_metadata', 'photos', 'Strip Metadata', ('-t', 'strip-metadata'), True),
 ('resize_1080p', 'photos', 'Resize to 1080p', ('-t', 'resize_1080p'), True),
 ('merge_to_pdf', 'photos', 'Merge to PDF', ('--merge-pdf',), True),
 ('to_webp', 'photos', 'Convert to WebP', ('-t', 'webp'), True),
 ('to_jpg', 'photos', 'Convert to JPG', ('-t', 'jpg'), True),
 ('to_png', 'photos', 'Convert to PNG', ('-t', 'png'), True),
 ('to_avif', 'photos', 'Convert to AVIF', ('-t', 'avif'), True),
 ('to_jxl', 'photos', 'Convert to JXL', ('-t', 'jxl'), True),
 ('to_svg', 'photos', 'Trace to SVG', ('-t', 'svg'), False),
 ('to_ico', 'photos', 'Convert to ICO', ('-t', 'ico'), False),
 ('to_heic', 'photos', 'Convert to HEIC', ('-t', 'heic'), False),
 ('to_bmp', 'photos', 'Convert to BMP', ('-t', 'bmp'), False),
 ('to_jxl_lossless', 'photos', 'Convert to Lossless JXL', ('-t', 'jxl', '--lossless'), False),
 ('resize_50', 'photos', 'Resize 50%', ('-t', 'resize_50'), False),
 ('discord_20mb_photo', 'photos', 'Compress for Discord (20 MB)', ('-t', 'discord_20mb'), False),
 ('email_25mb_photo', 'photos', 'Compress for Email (25 MB)', ('-t', 'email_25mb'), False),
 ('compress_video', 'videos', 'Compress Video', ('-t', 'compress'), True),
 ('discord_20mb_video', 'videos', 'Compress for Discord (20 MB)', ('-t', 'discord_20mb'), True),
 ('email_25mb_video', 'videos', 'Compress for Email (25 MB)', ('-t', 'email_25mb'), True),
 ('strip_metadata_video', 'videos', 'Strip Metadata', ('-t', 'strip-metadata'), True),
 ('extract_audio', 'videos', 'Extract Audio', ('-t', 'extract-audio'), True),
 ('to_mp4', 'videos', 'Convert to MP4', ('-t', 'mp4'), True),
 ('to_av1', 'videos', 'Convert to AV1', ('-t', 'av1'), True),
 ('to_webm', 'videos', 'Convert to WebM', ('-t', 'webm'), True),
 ('to_mkv', 'videos', 'Convert to MKV', ('-t', 'mkv'), True),
 ('to_gif', 'videos', 'Convert to GIF', ('-t', 'gif'), True),
 ('extract_frames', 'videos', 'Export Frames', ('--extract-frames',), False),
 ('to_mp3', 'music', 'Convert to MP3', ('-t', 'mp3'), True),
 ('to_opus', 'music', 'Convert to Opus', ('-t', 'opus'), True),
 ('to_flac', 'music', 'Convert to FLAC', ('-t', 'flac'), True),
 ('to_wav', 'music', 'Convert to WAV', ('-t', 'wav'), True),
 ('to_ogg', 'music', 'Convert to OGG', ('-t', 'ogg'), False),
 ('to_aac', 'music', 'Convert to AAC', ('-t', 'aac'), False),
 ('to_m4a', 'music', 'Convert to M4A', ('-t', 'm4a'), False),
 ('audio_to_video', 'music', 'Convert to Video', ('-t', 'audio-to-video'), True),
 ('compress_doc', 'pdf', 'Compress PDF', ('-t', 'compress'), True),
 ('pdf_to_images', 'pdf', 'Extract Pages to PNG', ('-t', 'png'), True),
 ('udf_to_pdf', 'udf', 'Convert UDF to PDF', ('-t', 'pdf'), True),
 ('udf_to_txt', 'udf', 'Convert UDF to Text', ('-t', 'txt'), True),
 ('docx_to_pdf', 'word', 'Convert DOCX to PDF', ('-t', 'pdf'), True),
 ('docx_to_txt', 'word', 'Convert DOCX to Text', ('-t', 'txt'), True))

EXTENSIONS = {
    'photos': 'png jpg jpeg webp avif jxl svg bmp ico tif tiff qoi heic heif gif',
    'videos': 'mp4 mkv webm avi mov flv ts wmv m4v',
    'music': 'mp3 wav flac ogg opus aac m4a wma aiff aif',
    'pdf': 'pdf', 'word': 'docx', 'udf': 'udf',
}
MIMES = {
    'application/pdf': 'pdf',
    'application/x-udf': 'udf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'word',
}
DEFAULT_ACTIONS = frozenset(a[0] for a in ACTIONS if a[4])
LOG = logging.getLogger(__name__)


def category(path, mime):
    suffix = Path(path).suffix.lower().lstrip('.')
    # Use the supported extension list, not every image/video MIME type.
    for name, extensions in EXTENSIONS.items():
        if suffix in extensions.split():
            return name
    return MIMES.get(mime)


def enabled_actions():
    config_dir = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    try:
        with (config_dir / 'konvert/config.toml').open('rb') as stream:
            config = tomllib.load(stream)
        value = config.get('context_menu', {}).get('enabled_actions')
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            return frozenset(value)
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError, AttributeError) as error:
        LOG.warning('Could not read Konvert settings: %s', error)
    return DEFAULT_ACTIONS


def selection(files):
    paths, categories = [], set()
    for file in files:
        if file.is_directory() or file.get_uri_scheme() != 'file':
            return None
        path = Gio.File.new_for_uri(file.get_uri()).get_path()
        if not path:
            return None
        kind = category(path, file.get_mime_type())
        if kind is None:
            return None
        paths.append(path)
        categories.add(kind)
    if not paths or len(categories) != 1:
        return None
    return paths, categories.pop()


def command(binary, arguments, paths):
    # Never invoke a shell. '--' also protects filenames beginning with '-'.
    return [binary, *arguments, '--', *paths]


class NautilusKonvert(GObject.GObject, Nautilus.MenuProvider):
    __gtype_name__ = 'NautilusKonvert'

    def get_file_items(self, files):
        binary = shutil.which('konvert')
        selected = selection(files)
        if not binary or selected is None:
            return []
        paths, kind = selected
        active = enabled_actions()
        root = Nautilus.MenuItem(name='NautilusKonvert::root', label='Konvert',
                                 tip='Convert selected files with Konvert',
                                 icon='konvert-symbolic')
        menu = Nautilus.Menu()
        root.set_submenu(menu)
        for action_id, group, label, arguments, _default in ACTIONS:
            if group != kind or action_id not in active:
                continue
            if action_id == 'merge_to_pdf' and len(paths) < 2:
                continue
            item = Nautilus.MenuItem(name='NautilusKonvert::' + action_id,
                                     label=label, tip=label)
            item.connect('activate', self._activate, command(binary, arguments, paths))
            menu.append_item(item)
        settings = Nautilus.MenuItem(name='NautilusKonvert::settings',
                                     label='Konvert Settings…', tip='Configure Konvert')
        settings.connect('activate', self._activate, [binary, '--settings'])
        menu.append_item(settings)
        return [root]

    def _activate(self, _item, argv):
        try:
            # Reap asynchronously; conversion must never block the Files UI.
            process = Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
            process.wait_check_async(None, self._finished, None)
        except GLib.Error as error:
            self._report_error(str(error))

    def _finished(self, process, result, _data):
        try:
            process.wait_check_finish(result)
        except GLib.Error as error:
            self._report_error(str(error))

    @staticmethod
    def _report_error(message):
        LOG.error('Konvert failed: %s', message)
        # Konvert handles its own progress notifications. Cover launch/exit errors too.
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            bus.call('org.freedesktop.Notifications', '/org/freedesktop/Notifications',
                     'org.freedesktop.Notifications', 'Notify',
                     GLib.Variant('(susssasa{sv}i)', (
                         'Nautilus Konvert', 0, 'dialog-error', 'Konvert failed',
                         'Check Konvert dependencies and the user journal for details.',
                         [], {}, -1)), None, Gio.DBusCallFlags.NONE, 3000, None)
        except GLib.Error:
            LOG.exception('Could not display Konvert error notification')
