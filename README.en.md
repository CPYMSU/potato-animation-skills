# Potato Animation Skills

## Kling 4.5 Preview

The minimal installation includes the [offline browser handoff](skills/potato-film-orchestrator/KLING45.md) and a [10-second example](skills/potato-film-orchestrator/kling45.json). Prepare timed prompts, then import a downloaded clip with an optional external mix. No API calls.

## Recommended single entry point

Run `python tools/install.py ../my-film/.agents/skills --minimal`. Use $potato-film-orchestrator. The full catalog is optional. Reuse approved assets and select one method per missing capability. See [automatic masks](skills/potato-film-orchestrator/MASKS.md) only for shots that need them.


[繁體中文 and skill index](README.md) · [Download](https://github.com/CPYMSU/potato-animation-skills/releases/latest) · [MIT](LICENSE)

Sixty-six Codex skills for 2D animation, with Python tools for checking an approved background, reviewing individual frames, preserving key drawings and scheduling selective inbetweens. The production guides and review UI are in Traditional Chinese. The Python tools work independently of Codex.

## Reverse compositing

[Fixed-shot extraction](skills/potato-film-orchestrator/DECOMPOSITION.md) uses NumPy and Pillow for translation alignment, robust background estimation, difference layers and timed reassembly. Optional object masks give separate tracks. Blender VSE export is optional.

## Layout and exposure tracks

Read the [production guide](skills/potato-film-orchestrator/PREPRODUCTION.md). The [dialogue manifest](skills/potato-film-orchestrator/dialogue.json) drives an SVG layout, optional Blender proxies, registered drawings, timed exposures and palette fills. Existing manifests remain compatible.

## A+B

Default to a locked full painting and protected atmosphere. Use camera and dedicated motion only when motivated. See [workflow](skills/potato-film-orchestrator/SKILL.md), [failure cases](skills/potato-film-orchestrator/FAILURES.md) and [manifest](skills/potato-film-orchestrator/example.json). Grid playback is opt-in.

## Parallel production

Start with [$potato-film-orchestrator](skills/potato-film-orchestrator/SKILL.md) from [main](https://github.com/CPYMSU/potato-animation-skills/archive/refs/heads/main.zip). Plan assets, render independent shots concurrently with Pillow and FFmpeg, resume from cached segments and deliver a cut for human review. Inspect unique source art once. Detailed diagnostic and research workflows below are opt-in.

## AI motion trials

Use [the generation lab](skills/potato-generation-lab/SKILL.md) to propose cross-subject pilots and compare sheets, short strips and locked-reference edits. Check [sources, changes and third-party licenses](skills/potato-generation-lab/SOURCES.md) for the pinned research and the separately licensed code.

## Legacy layers and game sprites

Use [one action sheet](skills/potato-action-sheet/SKILL.md) per action and view. One artist owns the whole cycle. Slice complete poses and review the unassisted loop before optional interpolation. See [agent responsibilities](skills/potato-film/references/ROLES.md) and the [offline task plan](skills/potato-action-sheet/team.json). The installer preserves project AGENTS.md.

## Story to screen

Check textual story continuity before production.

Use [screenwriting](skills/potato-screenwriter/SKILL.md) to review motivation, transitions, dialogue and reveal timing. Keep proposed edits separate from locked text. Try the [offline story checks](skills/potato-screenwriter/CHECK.md) before boarding. Check chapter menus and captions at the time viewers can first see them.

Start with the [panel reading copy](skills/potato-storyboard/references/COMIC.md) and [camera and dialogue pages](skills/potato-storyboard/references/CHECK.md). Try `python skills/potato-storyboard/scripts/check_board.py skills/potato-storyboard/example.json --comic ferry.html`. The example is a text layout. Add local images for an illustrated copy and pass `--require-images` to reject missing panels. [Direct voices](skills/potato-voice-direction/SKILL.md) to the acting in each shot, time the animatic, then check [foot contact](skills/potato-cg-acting/WALK.md), [faces](skills/potato-cg-acting/FACE.md) and the [interpolation schedule](skills/potato-gpu-animation/REEL.md).

## Time a shot and separate its layers

The [offline Kling directing draft](skills/potato-kling-direction/SKILL.md) formats a text or first-frame prompt and checks it against a 24 fps timeline. Try the paper boat example. Frame 6 marks water contact and frames 6–9 stay protected. The command makes no network requests.

~~~sh
python skills/potato-kling-direction/scripts/direction.py skills/potato-kling-direction/example.json --timeline skills/potato-gpu-animation/example.json
~~~

Plan [independent layers](skills/potato-ai-layered-scene/SKILL.md) before generating assets. For a locked camera, the compositor checks an approved manifest, each layer's alpha limits and the untouched plate pixels. Run the plate guard separately for contact details inside the motion region.

## Run the offline example

Use Python 3.10 or newer in a virtual environment. Run these commands from the root of the extracted archive or checkout.

~~~sh
python -m pip install -r requirements.txt
python tools/demo.py demo-out
~~~

Open `demo-out/review/index.html` in a browser. Two intentional defects appear in a synthetic 12-frame strip. At frame 7 a single background pixel changes by one blue level. At frame 9 a protected detail inside the motion mask changes one frame before the block touches the light. The correct light change at frame 10 passes. Compare `demo-out/clean-review/index.html`. Keep the image directories beside the reports. Use arrow keys to step and Space to play. Choose a new output directory on subsequent runs.

The example needs no game, GPU, account, API or model. It generates test patterns and reports locally. A zero-difference check applies to static regions before camera movement, effects and encoding. A reader still needs to check acting, timing, occlusion and the decoded film.

## Human review

A person judges each frame. The assistant prepares the comparison, investigates reports and returns fixes at the same frame. Open `demo-out/clean-review/index.html#frame=7&check=&zoom=2` and use 看修前 to toggle the earlier image. Click a detail or press `M`, type what looks wrong and save. Mark multiple ranges such as `4–6,9–10` without including the gap. Notes stay local. Copy the text back into the conversation or export JSON, which the same version can import. Playback, test results and manually recorded viewing progress never issue artistic approval. See the [human review guide](skills/potato-human-review/SKILL.md).

## Install the collection

Choose a project without conflicting skill names. The installer checks the destination before writing and never overwrites an existing skill. It uses only Python's standard library.

~~~sh
python tools/install.py ../my-short/.agents/skills --dry-run
python tools/install.py ../my-short/.agents/skills
~~~

Start a new Codex session in the target project. Try “Use $potato-film to plan a 30-second shot list from my script. Identify contact poses and frames to protect before commissioning artwork.”

Keep all 66 directories together. The [GPU pipeline](skills/potato-gpu-animation/SKILL.md) imports the sibling [acting skill](skills/potato-cg-acting/SKILL.md). Paths starting with `skills/` in the guides refer to the checkout. After project installation, use `.agents/skills/`. The installer leaves the top-level example and test runner in the checkout.

## Production and verification

- Prepare a 24 fps [timeline](skills/potato-gpu-animation/example.json) per shot. The first local frame is 1. Keep cuts, blinks and contact changes out of interpolation.
- Verify the clean plate, approved per-frame masks and reference details through [plate_guard.py](skills/potato-cg-acting/scripts/plate_guard.py). Bind its receipt to the timeline as shown in [PLATE_LOCK.md](skills/potato-cg-acting/PLATE_LOCK.md).
- Compare the held baseline with an optional local RIFE candidate. Review the final decoded movie separately. See the [Windows guide](skills/potato-gpu-animation/WINDOWS.md) for GPU setup and encoding checks.
- Run `python tools/verify.py` for a temporary installation, link checks, regression tests and the synthetic example. Browser tests are optional. To run them, set `NODE_PATH` to the directory containing the Playwright package, install the matching browser and add `--browser chromium` or `--browser webkit`. GPU inference tests use a test double.
- Only use trusted local inputs, tools and caches. No private project files, game code, original artwork, voice recordings, model weights or external binaries are included. Check the applicable terms for your own models and assets.
