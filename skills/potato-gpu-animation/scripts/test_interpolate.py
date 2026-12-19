import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from interpolate import compare, plan, publish, run


class TestShot(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.path = self.root / 'shot.json'
        self.out = self.root / 'out'
        self.base = self.root / '基準 版'
        self.exe = self.root / 'mock backend.exe'
        self.exe.write_bytes(b'no GPU')
        self.model = self.root / 'rife-v4.6'
        (self.model / 'data').mkdir(parents=True)
        self.weight = self.model / 'data' / '權重.bin'
        self.weight.write_bytes(b'weight')
        (self.model / 'net.param').write_bytes(b'param')
        self.spec = json.loads((Path(__file__).resolve().parents[1] / 'example.json').read_text())
        for i, name, _ in self.spec['keys']:
            Image.new('RGB', (32, 24), (i, 10, 20)).save(self.root / name)
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.spec))

    def execute(self):
        run(self.path, self.out, self.exe, self.model, 2)

    def mock(self, args, **opts):
        p, q, dst = map(Path, args[2:7:2])
        self.assertEqual(args[7:], ['-m', str(self.model), '-g', '2', '-s', '0.5'])
        self.assertEqual(opts['cwd'], self.exe.parent)
        self.assertNotEqual(p.parent, self.root)
        mid = int(dst.stem)
        for src, pos in [(p, mid-1), (q, mid+1)]:
            self.assertEqual(src, dst.parent / f'{pos:06d}.png')
            self.assertEqual(src.read_bytes(), (self.root / f'{pos:03d}.png').read_bytes())
        Image.new('RGB', (32, 24), (mid, 10, 20)).save(dst)

    def pair(self):
        run(self.path, self.base, baseline=True)
        with patch('interpolate.subprocess.run', side_effect=self.mock):
            self.execute()

    def test_mock_backend(self):
        def mock(args, **opts):
            self.assertEqual(args[-2:], ['-s', '0.5'])
            shutil.copyfile(args[2], args[6])
        with patch('interpolate.subprocess.run', side_effect=mock) as proc:
            self.execute()
            self.assertEqual(proc.call_count, 3)
        self.assertEqual(len(list(self.out.glob('*.png'))), 12)
        for i, name, _ in self.spec['keys']:
            self.assertEqual((self.out / f'{i:06d}.png').read_bytes(), (self.root/name).read_bytes())
        run(self.path, self.base, baseline=True)
        audit = compare(self.path, self.base, self.out)
        self.assertEqual(audit['identical_to_endpoint'], [2, 4, 11])
        with self.assertRaisesRegex(ValueError, 'fresh'):
            self.execute()

    def test_hold_only(self):
        for row in self.spec['keys'][:-1]:
            row[2] = 'hold'
        self.save()
        run(self.path, self.out)
        self.assertEqual((self.out/'000002.png').read_bytes(), (self.root/'001.png').read_bytes())

    def test_protected(self):
        for f in (1, 2, 3, 4, 5, 10, 11, 12):
            self.spec['protected'] = [[f, f]]
            self.save()
            with self.subTest(f=f), self.assertRaisesRegex(ValueError, 'protected'):
                run(self.path, baseline=True)

    def test_gap(self):
        self.spec['keys'].pop(1)
        self.save()
        with self.assertRaisesRegex(ValueError, 'exactly'):
            run(self.path)

    def test_backend_failure(self):
        with patch('interpolate.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'rife')):
            with self.assertRaises(subprocess.CalledProcessError):
                self.execute()
        self.assertFalse(self.out.exists())

    def test_bad_asset(self):
        for mode, error in [('RGBA', 'opaque'), ('RGB', 'canvas')]:
            Image.new(mode, (4, 4)).save(self.root/'007.png')
            with self.assertRaisesRegex(ValueError, error):
                run(self.path)

    def test_missing_backend(self):
        with self.assertRaisesRegex(ValueError, 'RIFE'):
            run(self.path, self.out)

    def test_timeline_types_order_and_bounds(self):
        for field, values in [
            ('shot', ['', None]), ('fps', [24.0, 25]), ('frames', [True, 0, 12.0]),
            ('protected', [None, [[1]], [[False, 6]], [[0, 1]], [[5, 3]], [[1, 13]]]),
            ('keys', [[], [None], [[1, '001.png']], [[True, '001.png', 'hold'], self.spec['keys'][-1]],
                      [[1, '001.png', 'hold'], [1, '001.png', 'hold'], self.spec['keys'][-1]],
                      [[1, '001.png', 'end'], self.spec['keys'][-1]], self.spec['keys'][1:]])]:
            for value in values:
                self.path.write_text(json.dumps({**self.spec, field: value}))
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    run(self.path)
        self.path.write_text('{"protected":[[1,12]],' + json.dumps(self.spec)[1:])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            run(self.path)

    def test_repeated_keys_and_protected_holds(self):
        self.spec.update(frames=720, keys=[[1, '001.png', 'hold'], [720, '001.png', 'end']],
                         protected=[[1, 720]])
        self.save()
        self.assertEqual(run(self.path), dict(key=2, hold=718, mid=0))
        self.assertEqual([f for f, *_ in plan(self.path)[2]], list(range(1, 721)))
        self.assertFalse(self.out.exists())

    def test_cli_and_provenance(self):
        self.spec['shot'] = '放紙船'
        self.save()
        cmd = [sys.executable, '-B', Path(__file__).with_name('interpolate.py'), self.path, '--full-frame']
        original = self.path.read_bytes()
        text = subprocess.check_output([*cmd, '--baseline', '--out', self.base]).decode('utf-8')
        self.assertIn(self.spec['shot'], text)
        with patch('interpolate.subprocess.run', side_effect=self.mock):
            self.execute()
        audit = json.loads(subprocess.check_output([*cmd, '--compare', self.base, self.out]))
        self.assertEqual(audit, dict(status='REVIEW_REQUIRED', frames=12, mid=[2, 4, 11],
                                     unchanged_keys_holds=9, identical_to_endpoint=[]))
        self.assertEqual(original, self.path.read_bytes())
        report = json.loads((self.out / 'report.json').read_text())
        self.assertEqual(report['plan_sha256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(report['binary_hash'], hashlib.sha256(b'no GPU').hexdigest())
        weights = {'net.param': hashlib.sha256(b'param').hexdigest(),
                   'data/權重.bin': hashlib.sha256(b'weight').hexdigest()}
        encoded = json.dumps(weights, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        self.assertEqual(report['model_hash'], hashlib.sha256(encoded.encode()).hexdigest())
        self.assertEqual(report['weights'], weights)
        row = report['frames'][10]
        self.assertEqual(row['source_frames'], [10, 12])
        self.assertEqual(row['source_sha256'], [report['sources'][str(k)] for k in (10, 12)])

    def test_stale_or_tampered_comparison(self):
        self.spec['keys'].pop(4)  # Frame 7 is now a protected hold.
        self.save()
        self.pair()
        for p in [self.out / '000007.png', self.base / '000002.png', self.out / '000004.png',
                  self.root / '003.png', self.out / '000006.png']:
            old = p.read_bytes()
            shutil.copyfile(self.root / '012.png', p)
            with self.subTest(path=p), self.assertRaises(ValueError):
                compare(self.path, self.base, self.out)
            p.write_bytes(old)
        report = self.out / 'report.json'
        data = json.loads(report.read_text())
        report.write_text(json.dumps({**data, 'model_hash': '0'*64}))
        with self.assertRaisesRegex(ValueError, 'evidence'):
            compare(self.path, self.base, self.out)
        report.write_text(json.dumps(data))
        shutil.copyfile(self.root / '012.png', self.base / '000013.PNG')
        with self.assertRaisesRegex(ValueError, 'extra'):
            compare(self.path, self.base, self.out)

    def test_no_recursive_midpoint(self):
        self.pair()
        shutil.copyfile(self.out / '000002.png', self.out / 'renamed.png')
        for name in ('out/000002.png', 'out/renamed.png'):
            self.spec['keys'][0][1] = name
            self.save()
            with self.assertRaisesRegex(ValueError, 'generated midpoint'):
                run(self.path)

    def test_invalid_backend_output(self):
        good = (self.root / '001.png').read_bytes()
        corrupt = bytearray(good)
        corrupt[-13] ^= 1
        for payload in (None, b'', b'not PNG', good[:-1], corrupt):
            def bad(args, **opts):
                if payload is not None:
                    Path(args[6]).write_bytes(payload)
            with patch('interpolate.subprocess.run', side_effect=bad), self.assertRaises(ValueError):
                self.execute()
            self.assertFalse(self.out.exists())

    def test_no_publication_after_changes(self):
        for target in ('key', 'prior_mid', self.exe, self.weight, self.path, self.root / '007.png'):
            def change(args, **opts):
                self.mock(args, **opts)
                if Path(args[6]).stem == '000011':
                    p = {'key': Path(args[2]), 'prior_mid': Path(args[6]).with_name('000002.png')}
                    p.get(target, target).write_bytes((self.root / '009.png').read_bytes())
            old = target.read_bytes() if isinstance(target, Path) else None
            with self.subTest(target=target), patch('interpolate.subprocess.run', side_effect=change):
                with self.assertRaises(ValueError):
                    self.execute()
            self.assertFalse(self.out.exists())
            if old is not None:
                target.write_bytes(old)

    def test_windows_rename_retry_only_for_transient_locks(self):
        locked = PermissionError()
        locked.winerror = 5
        with patch.object(Path, 'rename', side_effect=[locked, None]) as rename, patch('time.sleep'):
            publish(self.root / 'stage', self.out)
            self.assertEqual(rename.call_count, 2)
        with patch.object(Path, 'rename', side_effect=PermissionError()) as rename:
            with self.assertRaises(PermissionError):
                publish(self.root / 'stage', self.out)
            self.assertEqual(rename.call_count, 1)


if __name__ == '__main__':
    unittest.main()
