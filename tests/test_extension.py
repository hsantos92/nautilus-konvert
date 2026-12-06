import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gi.repository import Gio
import nautilus_konvert as extension


class File:
    def __init__(self, path='/tmp/photo.png', mime='image/png', directory=False, uri=None):
        self.uri = uri or Gio.File.new_for_path(path).get_uri()
        self.mime = mime
        self.directory = directory

    def get_uri(self): return self.uri
    def get_uri_scheme(self): return self.uri.split(':')[0]
    def get_mime_type(self): return self.mime
    def is_directory(self): return self.directory


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.provider = extension.NautilusKonvert()
        self.binary = patch.object(extension.shutil, 'which', return_value='/usr/bin/konvert')
        self.binary.start()
        self.addCleanup(self.binary.stop)
        self.config = tempfile.TemporaryDirectory()
        self.addCleanup(self.config.cleanup)
        env = patch.dict(os.environ, {'XDG_CONFIG_HOME': self.config.name})
        env.start()
        self.addCleanup(env.stop)

    def items(self, files):
        roots = self.provider.get_file_items(files)
        self.assertEqual(roots[0].props.label, 'Konvert')
        return roots[0].props.menu.get_items()

    def test_image_menu_and_single_file_merge_hidden(self):
        labels = [i.props.label for i in self.items([File()])]
        self.assertIn('Convert to WebP', labels)
        self.assertNotIn('Convert to MP3', labels)
        self.assertNotIn('Merge to PDF', labels)

    def test_batch_merge(self):
        labels = [i.props.label for i in self.items([File(), File('/tmp/other.jpg')])]
        self.assertIn('Merge to PDF', labels)

    def test_all_supported_categories(self):
        for suffix, expected in [('mp4', 'Convert to WebM'), ('mp3', 'Convert to FLAC'),
                                 ('pdf', 'Compress PDF'), ('docx', 'Convert DOCX to PDF'),
                                 ('udf', 'Convert UDF to Text')]:
            with self.subTest(suffix=suffix):
                labels = [i.props.label for i in self.items([File('/tmp/test.' + suffix)])]
                self.assertIn(expected, labels)

    def test_reject_unsupported_remote_mixed_and_directories(self):
        for files in [[], [File(directory=True)], [File(uri='smb://server/test.png')],
                      [File('/tmp/foo.exe', 'application/octet-stream')],
                      [File(), File('/tmp/movie.mp4')]]:
            self.assertEqual(self.provider.get_file_items(files), [])

    def test_missing_binary(self):
        with patch.object(extension.shutil, 'which', return_value=None):
            self.assertEqual(self.provider.get_file_items([File()]), [])

    def test_config_is_reloaded(self):
        path = Path(self.config.name) / 'konvert/config.toml'
        path.parent.mkdir()
        path.write_text('[context_menu]\nenabled_actions = ["to_png"]\n')
        self.assertEqual([i.props.label for i in self.items([File()])],
                         ['Convert to PNG', 'Konvert Settings…'])
        path.write_text('[context_menu]\nenabled_actions = []\n')
        self.assertEqual([i.props.label for i in self.items([File()])], ['Konvert Settings…'])
        path.write_text('malformed = [')
        with self.assertLogs(extension.LOG, level='WARNING'):
            self.assertIn('Convert to WebP', [i.props.label for i in self.items([File()])])

    def test_activation_preserves_paths_and_uses_no_shell(self):
        path = '/tmp/-photo $(touch nope);\n100% 日本語.png'
        with patch.object(extension.Gio.Subprocess, 'new') as spawn:
            item = next(i for i in self.items([File(path)]) if i.props.label == 'Convert to WebP')
            item.emit('activate')
            spawn.assert_called_once_with(['/usr/bin/konvert', '-t', 'webp', '--', path],
                                          Gio.SubprocessFlags.NONE)
            spawn.return_value.wait_check_async.assert_called_once()

    def test_failure_is_reported(self):
        with patch.object(extension.Gio.Subprocess, 'new', side_effect=extension.GLib.Error('missing')):
            with patch.object(self.provider, '_report_error') as report:
                self.provider._activate(None, ['missing'])
                report.assert_called_once()


if __name__ == '__main__':
    unittest.main()
