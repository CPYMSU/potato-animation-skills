"""Publishing must preserve the output parent's access rules and adjacent work."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from interpolate import publish, staging_directory


class Staging(unittest.TestCase):
    def test_normal_inheritance_and_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve() / 'shared output'
            parent.mkdir()
            with staging_directory(parent) as temp:
                self.assertEqual(temp.parent, parent)
                stage = temp / 'frames'
                stage.mkdir()
                (stage / 'sample').write_bytes(b'fixture')
                publish(stage, parent / 'candidate')
            self.assertFalse(temp.exists())
            self.assertEqual((parent / 'candidate/sample').read_bytes(), b'fixture')
            if sys.platform == 'win32' and shutil.which('powershell.exe'):
                # A Windows move retains ACLs inherited from a protected temp root.
                # Compare with a sibling created normally in the same parent.
                reference = parent / 'normal'
                reference.mkdir()
                (reference / 'sample').write_bytes(b'fixture')
                query = """
                $ErrorActionPreference='Stop'
                foreach ($suffix in @('', '/sample')) {
                    $a = Get-Acl -LiteralPath ($env:CHECK_ROOT + '/normal' + $suffix)
                    $b = Get-Acl -LiteralPath ($env:CHECK_ROOT + '/candidate' + $suffix)
                    if ($a.AreAccessRulesProtected -ne $b.AreAccessRulesProtected -or
                        $a.AccessToString -ne $b.AccessToString) {exit 1}
                }
                """
                subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query],
                               env=dict(os.environ, CHECK_ROOT=str(parent)), check=True, timeout=20)

    def test_cleanup_on_error_preserves_siblings(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            keep = parent / 'existing'
            keep.write_bytes(b'keep')
            with self.assertRaisesRegex(ValueError, 'fresh output'):
                with staging_directory(parent) as temp:
                    (temp / 'frames').mkdir()
                    (temp / 'frames/chunk').write_bytes(b'partial')
                    publish(temp / 'frames', keep)
            self.assertEqual(list(parent.iterdir()), [keep])
            self.assertEqual(keep.read_bytes(), b'keep')


if __name__ == '__main__':
    unittest.main()
