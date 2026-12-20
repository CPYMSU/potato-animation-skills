"""Offline 24 fps reframing. A plan never decodes a movie."""
import argparse
import json
import math
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

FPS = 24


def require(ok, why):
    if not ok:
        raise ValueError(why)


def probe(path):
    data = json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,duration,sample_aspect_ratio:stream_side_data=rotation",
        "-of", "json", str(path.resolve())]))
    s = data["streams"][0]
    require(s.get("sample_aspect_ratio") in (None, "1:1", "N/A") and
            not any(d.get("rotation") for d in s.get("side_data_list", [])),
            "Normalize rotated or anamorphic source first")
    return s["width"], s["height"], round(float(s["duration"]) * FPS)


def row(values, n):
    require(isinstance(values, list) and len(values) == n and
            all(type(v) in (int, float) and math.isfinite(v) for v in values), "Invalid key")


def index(i):
    return type(i) is int and i >= 1


def mask_path(folder, frame):
    return folder / f"{frame:06d}.png"


def follow(keys, folder, w, h):
    """Use the chosen subject's existing matte at anchors only."""
    from PIL import Image
    result = []
    for out, src, x, y, z in keys:
        with Image.open(mask_path(folder, src)) as image:
            require(image.size == (w,h), "Mask resolution mismatch")
            box = image.convert("L").point(lambda p: 255 if p >= 128 else 0).getbbox()
        require(box, f"Missing tracking target at {src}")
        l, top, r, bottom = box
        result.append([out, src, (l+r)/(2*w) + x-.5, (top+bottom)/(2*h) + y-.5, z])
    return result


def plan(config, w, h, available, masks=None):
    require(set(config) <= {"id", "shots"} and config["shots"], "Empty or unknown plan")
    import re
    require(re.fullmatch(r"[A-Za-z0-9_-]+", config["id"]), "Invalid id")
    require(w % 2 == h % 2 == 0, "Even source dimensions required")
    frames = []
    for shot in config["shots"]:
        require(set(shot) <= {"keys", "impulses", "protect", "safe", "follow"}, "Unknown camera option")
        keys = shot["keys"]
        require(len(keys) >= 2, "Need two keys per continuous take")
        for key in keys:
            row(key, 5)
            out, src, x, y, z = key
            require(index(out) and index(src) and src <= available and
                    0 <= x <= 1 and 0 <= y <= 1 and 1 <= z <= 4, "Bad frame, center or zoom")
        require(keys[0][0] == 1, "Each shot begins at output frame 1")
        if shot.get("follow"):
            require(masks, "Follow requires --masks")
            keys = follow(keys, masks, w, h)
        pulses = shot.get("impulses", [])
        for p in pulses:
            row(p, 4)
            t, n, dx, dy = p
            require(index(t) and index(n) and t+n-1 <= keys[-1][0] and
                    max(abs(dx), abs(dy)) <= .05, "Impulse exceeds shot or 5%")
        boxes = shot.get("safe", [])
        for b in boxes:
            row(b, 6)
            a, end, l, top, r, bottom = b
            require(index(a) and index(end) and a <= end <= keys[-1][0] and
                    0 <= l < r <= 1 and 0 <= top < bottom <= 1, "Bad safe area")
        protected = shot.get("protect", [])
        require(all(index(v) for v in protected), "Invalid protected source frames")
        seen = set()
        for i, (start, stop) in enumerate(zip(keys, keys[1:])):
            a, s, x, y, z = start
            b, e, u, v, q = stop
            require(b > a and e >= s, "Use separate shots for cuts or reverse jumps")
            for t in range(a + int(i > 0), b+1):
                f = (t-a)/(b-a)
                src = s + math.floor((e-s)*f + .5)
                seen.add(src)
                smooth = f*f*(3-2*f)
                cx, cy = x+(u-x)*smooth, y+(v-y)*smooth
                half = .5/(z+(q-z)*smooth)
                for at, length, dx, dy in pulses:
                    dt = t-at
                    if 0 <= dt < length:
                        gain = (-1)**dt * (1-dt/length)**2
                        cx += dx*gain
                        cy += dy*gain
                cx = min(1-half, max(half, cx))
                cy = min(1-half, max(half, cy))
                rect = [max(0, cx-half), max(0, cy-half), min(1, cx+half), min(1, cy+half)]
                for first, last, l, top, r, bottom in boxes:
                    if first <= t <= last:
                        require(rect[0] <= l and rect[1] <= top and r <= rect[2] and bottom <= rect[3],
                                f"Protected area cropped at output {len(frames)+1}")
                require(not frames or src >= frames[-1][0], "Render reordered clips separately")
                frames.append((src, rect))
        require(set(protected) <= seen, "Speed ramp skipped a protected source frame")
    return frames


def backend(device, encoder, w, h):
    gpu = None
    if device != "cpu":
        try:
            import torch
            if torch.cuda.is_available():
                gpu = torch
        except (ImportError, OSError):
            pass
        require(device != "cuda" or gpu, "CUDA PyTorch unavailable")
    if encoder == "auto":
        encoder = "cpu"
        if gpu or device == "auto":
            result = sp.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                             "color=s=256x256", "-frames:v", "1", "-c:v",
                             "h264_nvenc", "-f", "null", "-"], stderr=sp.DEVNULL)
            if not result.returncode:
                encoder = "nvenc"
    if gpu:
        xs = (gpu.arange(w, device="cuda")+.5)/w
        ys = (gpu.arange(h, device="cuda")+.5)/h

        def crop(raw, rect):
            l, t, r, b = rect
            image = gpu.frombuffer(bytearray(raw), dtype=gpu.uint8).view(h, w, 3)
            image = image.to("cuda", dtype=gpu.float32).permute(2, 0, 1)[None]
            yy, xx = gpu.meshgrid(2*(t+(b-t)*ys)-1, 2*(l+(r-l)*xs)-1, indexing="ij")
            grid = gpu.stack((xx, yy), dim=-1)[None]
            out = gpu.nn.functional.grid_sample(image, grid, mode="bicubic",
                                                 padding_mode="border", align_corners=False)
            return out[0].permute(1, 2, 0).round().clamp(0, 255).byte().cpu().numpy().tobytes()
    else:
        from PIL import Image

        def crop(raw, rect):
            l, t, r, b = rect
            image = Image.frombytes("RGB", (w, h), raw)
            return image.resize((w, h), Image.Resampling.BICUBIC, (l*w, t*h, r*w, b*h)).tobytes()
    return crop, encoder, gpu.cuda.get_device_name() if gpu else "CPU"


def focus(raw, path, w, h, radius, device):
    from PIL import Image, ImageFilter
    with Image.open(path) as file:
        require(file.size == (w,h), "Wrong matte dimensions")
        matte = file.convert("L")
    require(matte.getbbox(), "Empty focus mask")
    if device == "CPU":
        im = Image.frombytes("RGB", (w,h), raw)
        return Image.composite(im, im.filter(ImageFilter.GaussianBlur(radius)), matte).tobytes()
    import torch
    from torch.nn.functional import avg_pool2d
    rgb = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(h,w,3).to("cuda", dtype=torch.float32)
    alpha = torch.frombuffer(bytearray(matte.tobytes()), dtype=torch.uint8).view(h,w,1).to("cuda") / 255
    blur = rgb.permute(2,0,1)[None]
    for kernel, pad in [((1, 2*radius+1), (0, radius)), ((2*radius+1, 1), (radius, 0))]:
        blur = avg_pool2d(blur, kernel, stride=1, padding=pad, count_include_pad=False)
    return torch.lerp(blur[0].permute(1,2,0), rgb, alpha).round().byte().cpu().numpy().tobytes()


def render(src, dst, frames, w, h, crop, enc, masks, radius, device):
    base = ["ffmpeg", "-nostdin", "-v", "error"]
    dec = base + ["-i", str(src), "-map", "0:v:0", "-vf",
                  f"fps=24,trim=start_frame={frames[0][0]-1}:end_frame={frames[-1][0]},setpts=PTS-STARTPTS",
                  "-an", "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    codec = (["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "15", "-b:v", "0"]
             if enc == "nvenc" else ["-c:v", "libx264", "-crf", "15"])
    cmd = base + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                  "-r", "24", "-i", "pipe:0", "-an"] + codec + ["-pix_fmt", "yuv420p", str(dst)]
    with sp.Popen(dec, stdout=sp.PIPE) as reader, sp.Popen(cmd, stdin=sp.PIPE) as writer:
        current = frames[0][0]-1
        try:
            for frame, rect in frames:
                while current < frame:
                    raw = reader.stdout.read(w*h*3)
                    require(len(raw) == w*h*3, f"Short source at {current+1}")
                    current += 1
                    if radius and frame == current:
                        raw = focus(raw, mask_path(masks, frame), w, h, radius, device)
                writer.stdin.write(raw if rect == [0, 0, 1, 1] else crop(raw, rect))
            require(reader.stdout.read(1) == b"" and reader.wait() == 0, "Unexpected decoder output")
            writer.stdin.close()
            require(writer.wait() == 0, "Encode failed")
        finally:
            if reader.poll() is None:
                reader.terminate()
            reader.stdout.close()
    require(probe(dst) == (w, h, len(frames)), "Output length mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clip", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--render", action="store_true")
    p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    p.add_argument("--encoder", choices=["auto", "cpu", "nvenc"], default="auto")
    p.add_argument("--masks", type=Path)
    p.add_argument("--blur", type=int, default=0)
    p.add_argument("--mix", type=Path, help="External final mix on the edited timebase")
    args = p.parse_args()
    require(0 <= args.blur <= 24 and (not args.blur or args.masks), "Blur needs masks and radius 1–24")
    src = args.clip.resolve()
    config = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    w, h, count = probe(src)
    frames = plan(config, w, h, count, args.masks)
    if args.mix:
        duration = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=duration", "-of", "csv=p=0", str(args.mix.resolve())])
        require(abs(float(duration)-len(frames)/FPS) < .5/FPS, "Align mix to edited duration first")
    if args.blur:
        require(all(mask_path(args.masks, i).is_file() for i in {i for i,_ in frames}),
                "Missing synchronized masks for background blur")
    report = dict(blur=args.blur, masks=str(args.masks.resolve()) if args.masks else None, source=str(src), fps=FPS, frames=len(frames), seconds=len(frames)/FPS,
                  min_crop_pixels=[round(min(b[2]-b[0] for _, b in frames)*n) for n in (w,h)],
                  time_changed=count != len(frames) or any(t != i for i,(t,_) in enumerate(frames,1)),
                  audio=str(args.mix.resolve()) if args.mix else "silent; mix against output timeline", rendered=False)
    require(not args.out.exists(), "Choose a new output folder")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        job = Path(tmp)/"take"
        job.mkdir()
        shutil.copyfile(args.plan, job/"camera.json")
        if args.render:
            crop, encoder, device = backend(args.device, args.encoder, w, h)
            render(src, job/"camera.mp4", frames, w, h, crop, encoder, args.masks, args.blur, device)
            report.update(rendered=True, device=device, encoder=encoder)
            film = dict(fps=FPS, size=[w,h], assets={"take":dict(kind="clip", path="camera.mp4")},
                        shots=[dict(id=config["id"], clip="take", frames=len(frames))])
            if args.mix:
                audio = "mix" + args.mix.suffix.lower()
                shutil.copyfile(args.mix, job/audio)
                film["audio"] = "mix"
                film["assets"]["mix"] = dict(kind="audio", path=audio)
            (job/"film.json").write_text(json.dumps(film, indent=2), encoding="utf8")
        (job/"timing.json").write_text(json.dumps(dict(report, source_frames=[s for s,_ in frames])),
                                      encoding="utf8")
        job.rename(args.out)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
