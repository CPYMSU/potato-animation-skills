"""Copy this collection into a project's skills folder without replacing any skill."""
import argparse
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / 'skills'
NAMES = tuple('potato-' + s for s in (
    'frame-registration',
    'temporal-analysis',
    'sprite-decomposition',
    'motion-separation',
    'background-recovery',
    'alpha-extraction',
    'occlusion-recovery',
    'blender-2d',
    'design-lock',
    'layout-engine',
    'cel-animation',
    'exposure-sheet',
    'registration',
    'color-script',
    'animation-supervisor',
    '3d-previs',
    'cinematic-master',
    'living-environment',
    'motion-field',
    'cinematography',
    'selective-motion',
    'art-preservation',
    'shot-routing',
    'cinematic-editing',
    'scene-sheet',
    'film-orchestrator',
    'production-bible',
    'asset-library',
    'task-graph',
    'parallel-production',
    'scene-assembler',
    'film-timeline',
    'compute-scheduler',
    'production-recovery',
    'production-dashboard',
    'storage-manager',
    'production-economics',
    'film', 'screenwriter', 'story-causality', 'character-arc', 'dialogue',
    'dramatic-tension', 'story-continuity', 'foreshadowing', 'script-doctor',
    'storyboard', 'kling-direction', 'voice-direction', 'human-review', 'character-model-sheet', 'animation-previs', 'action-sheet', 'generation-lab', 'cg-acting',
    'ai-layered-scene', 'gpu-animation', 'animation-continuity', 'render-cache', 'cutscene',
    'art-director', 'scene-director', 'interactive-scene', 'scene-quality-audit',
    'audio-production', 'persistent',
))


def install(target, dry_run=False, minimal=False):
    selected = ('potato-film-orchestrator',) if minimal else NAMES
    target = target.resolve()
    if target.is_relative_to(SKILLS):
        raise ValueError('Choose a destination outside the source skills folder.')
    conflicts = [n for n in selected if (target / n).exists() or (target / n).is_symlink()]
    if conflicts:
        raise FileExistsError('No files copied. Existing skills: ' + ', '.join(conflicts))
    planned = []
    for name in selected:
        src = SKILLS / name
        if src.is_symlink() or not (src / 'SKILL.md').is_file():
            raise ValueError(f'Invalid or incomplete skill: {name}')
        for item in sorted(src.rglob('*')):
            if item.is_symlink():
                raise ValueError(f'Unexpected link: {item}')
            subpath = item.relative_to(src)
            if '__pycache__' in subpath.parts or item.suffix in {'.pyc', '.pyo'}:
                continue
            if item.is_file():
                if item.suffix not in {'.md', '.py', '.html', '.js', '.yaml', '.json'}:
                    raise ValueError(f'Unexpected file: {item}')
                planned.append((item, target / name / subpath))
        planned.append((ROOT / 'LICENSE', target / name / 'LICENSE'))
    if not (ROOT / 'LICENSE').is_file():
        raise ValueError('Missing license.')
    print(f'{len(selected)} skills, {len(planned)} files -> {target}')
    if dry_run:
        return
    target.mkdir(parents=True, exist_ok=True)
    for name in selected:
        (target / name).mkdir()
    for src, dest in planned:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with src.open('rb') as source, dest.open('xb') as out:
            shutil.copyfileobj(source, out)
    print('Installed. Keep the folders together. Start with $potato-film-orchestrator.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='explicit destination, e.g. ../short/.agents/skills')
    parser.add_argument('--dry-run', action='store_true', help='check names and paths without copying')
    parser.add_argument('--minimal', action='store_true', help='Install only the recommended film entry point')
    args = parser.parse_args()
    try:
        install(args.target, args.dry_run, args.minimal)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
