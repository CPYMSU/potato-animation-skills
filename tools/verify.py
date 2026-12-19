"""Validate the distribution, exercise a clean install and run its offline tests."""
import argparse
from pathlib import Path
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from install import ROOT, SKILLS, NAMES, install


def check(value, message):
    if not value:
        raise RuntimeError(message)


def check_skills(folder, names=NAMES):
    actual = {d.name for d in folder.iterdir() if d.is_dir() and d.name.startswith('potato-')}
    check(actual == set(names), f'Unexpected or missing skills: {actual ^ set(names)}')
    for name in names:
        home = folder / name
        entry = (home / 'SKILL.md').read_text(encoding='utf-8')
        header = entry.partition('---\n')[2].partition('\n---\n')[0]
        check(f'name: {name}' in header.splitlines() and 'description: ' in header, name)
        check('$' + name in (home / 'agents/openai.yaml').read_text(encoding='utf-8'), name)
        for path in home.rglob('*.md'):
            for link in re.findall(r'\]\(([^)\s]+)\)', path.read_text(encoding='utf-8')):
                if link.startswith(('https://', '#')):
                    continue
                dest = (path.parent / link.partition('#')[0]).resolve()
                check(dest.is_relative_to(folder.resolve()) and dest.is_file(), f'{path}: {link}')


def run(browser):
    check_skills(SKILLS)
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    if browser:
        env['POTATO_REVIEW_BROWSER'] = browser
    else:
        env.pop('POTATO_REVIEW_BROWSER', None)
    with TemporaryDirectory() as temp:
        target = Path(temp) / 'test project' / '.agents' / 'skills'
        minimal = Path(temp) / "minimal"
        install(minimal, minimal=True)
        check_skills(minimal, ("potato-film-orchestrator",))
        check(len(list(minimal.rglob("SKILL.md")))==1,"Unexpected skill in minimal install")
        install(target, dry_run=True)
        check(not target.exists(), 'dry run wrote a file')
        install(target)
        check_skills(target)
        for src in SKILLS.rglob('*'):
            if not src.is_file() or '__pycache__' in src.parts:
                continue
            check((target / src.relative_to(SKILLS)).read_bytes() == src.read_bytes(), str(src))
        try:
            install(target)
        except FileExistsError:
            pass
        else:
            raise RuntimeError('installer accepted an occupied destination')
        py = [sys.executable, '-X', 'utf8', '-B']
        subprocess.run([*py, str(target / 'potato-persistent/scripts/ledger.py'),
                        'sheet-plan', 'check', str(target / 'potato-action-sheet/team.json')],
                       cwd=temp, env=env, check=True)
        for part in ('potato-film-orchestrator/scripts', 'potato-generation-lab/scripts', 'potato-action-sheet/scripts', 'potato-screenwriter/scripts', 'potato-storyboard/scripts', 'potato-kling-direction/scripts',
                     'potato-ai-layered-scene/scripts', 'potato-cg-acting/scripts', 'potato-gpu-animation/scripts',
                     'potato-persistent/tests'):
            subprocess.run([*py, '-m', 'unittest', 'discover', '-s', str(target / part)],
                           cwd=temp, env=env, check=True)
        subprocess.run([*py, str(ROOT / 'tools/demo.py'), str(Path(temp) / 'pixel checks')],
                       cwd=temp, env=env, check=True)
    print('Verified installation and test fixtures. Temporary demo output discarded.')
    print('To keep the review pages, run python tools/demo.py demo-out')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--browser', choices=('chromium', 'webkit'),
                   help='also run the offline review page test with Node Playwright via NODE_PATH')
    run(p.parse_args().browser)
