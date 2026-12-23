#!/usr/bin/env python3
"""MP4 tests: finished files, random power cuts, torn tails, sound in step.
usage: test_mp4.py MP4TOOL WORKDIR   (needs ffmpeg with libx264 and libx265)"""
import json, os, random, shutil, subprocess, sys

tool, work = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(work, exist_ok=True)
os.chdir(work)
W, H, FPS, SECONDS = 320, 180, 30, 20
fails = 0

def check(ok, what):
    global fails
    if not ok:
        fails += 1
        print("FAIL:", what)

def run(*cmd):
    return subprocess.run(cmd, capture_output=True)

def ffmpeg(*args):
    r = run("ffmpeg", "-v", "error", "-y", *args)
    if r.returncode:
        sys.exit(r.stderr.decode())

def probe(path):
    r = run("ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", path)
    j = json.loads(r.stdout or b"{}")
    s = {x["codec_type"]: x for x in j.get("streams", [])}
    return s, float(j.get("format", {}).get("duration", 0)), r.stderr.decode()

def decodes(path):
    r = run("ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "null", "-")
    return r.returncode == 0 and not r.stderr, r.stderr.decode()[:300]

def boxes(data):
    i, out = 0, []
    while i + 8 <= len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        if n < 8 or i + n > len(data):
            break
        out.append((data[i + 4:i + 8], i, n))
        i += n
    return out

def flash_and_beep(path):
    """Times of the white frames and of the beep starts, as a player sees them."""
    v = run("ffmpeg", "-v", "error", "-i", path, "-an", "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "-").stdout
    flashes = [i / FPS for i, x in enumerate(v) if x > 128 and (i == 0 or v[i - 1] <= 128)]
    a = run("ffmpeg", "-v", "error", "-i", path, "-vn", "-af", "aresample=async=1:first_pts=0",
            "-ac", "1", "-ar", "48000", "-f", "s16le", "-").stdout
    s = memoryview(a).cast("h")
    beeps, quiet = [], 4800
    for i, x in enumerate(s):
        if abs(x) > 3000:
            if quiet >= 4800:
                beeps.append(i / 48000)
            quiet = 0
        else:
            quiet += 1
    return flashes, beeps

ffmpeg("-f", "lavfi", "-i", f"aevalsrc='if(between(mod(t,1),0.5,0.6),0.7*sin(2*PI*1000*t),0)':s=48000:d={SECONDS}",
       "-ac", "2", "-c:a", "aac", "-b:a", "128k", "-f", "adts", "a.aac")
video = f"testsrc2=s={W}x{H}:r={FPS}:d={SECONDS},eq=brightness=-0.3,drawbox=c=white:t=fill:enable='between(mod(n,{FPS}),15,17)'"
random.seed(5)

for codec, enc in (("h264", ["-c:v", "libx264", "-x264-params", "aud=1:keyint=30:min-keyint=30:scenecut=0:bframes=0:repeat-headers=1"]),
                   ("h265", ["-c:v", "libx265", "-x265-params", "aud=1:keyint=30:min-keyint=30:scenecut=0:bframes=0:repeat-headers=1:log-level=none"])):
    es = "v." + codec
    ffmpeg("-f", "lavfi", "-i", video, "-pix_fmt", "yuv420p", "-preset", "ultrafast", *enc,
           "-f", "h264" if codec == "h264" else "hevc", es)
    mux = [tool, "mux", None, es, "a.aac", str(W), str(H), str(FPS)]

    done = f"done_{codec}.mp4"
    mux[2] = done
    check(run(*mux).returncode == 0, codec + " mux")
    s, dur, err = probe(done)
    check(not err and set(s) == {"video", "audio"}, f"{codec} streams {err}")
    check(s["video"]["codec_tag_string"] == ("avc1" if codec == "h264" else "hvc1"), codec + " tag")
    check(int(s["video"]["nb_read_frames"]) == FPS * SECONDS, f"{codec} frames {s['video']['nb_read_frames']}")
    check(abs(dur - SECONDS) < 0.05, f"{codec} length {dur}")
    check(abs(float(s["audio"]["duration"]) - SECONDS) < 0.1, f"{codec} audio length {s['audio']['duration']}")
    ok, e = decodes(done)
    check(ok, f"{codec} decode {e}")
    data = open(done, "rb").read()
    check([b[0] for b in boxes(data)] == [b"ftyp", b"mdat", b"moov"], codec + " is not a plain MP4")
    f, b = flash_and_beep(done)
    off = [y - x for x, y in zip(f, b)]
    check(len(f) == SECONDS and len(b) == SECONDS and max(map(abs, off)) < 0.03,
          f"{codec} sync flashes={len(f)} beeps={len(b)} {off[:3]}")
    print(f"{codec}: finished file {dur:.3f} s, {s['video']['nb_read_frames']} frames, sound offset "
          f"{min(off)*1000:.1f} to {max(off)*1000:.1f} ms")
    check(run(tool, "repair", done).returncode == 0 and open(done, "rb").read() == data, codec + " repair changed a good file")

    rough = f"rough_{codec}.mp4"
    mux[2] = rough
    check(run(*mux, "--rough").returncode == 0, codec + " rough mux")
    ok, e = decodes(rough)
    check(ok, f"{codec} rough decode {e}")
    f, b = flash_and_beep(rough)
    off = [y - x for x, y in zip(f, b)]
    check(len(b) == SECONDS and max(abs(x - 0.1) for x in off) < 0.03, f"{codec} late sound and lost frames: {len(b)} {min(off)} {max(off)}")

    live = f"live_{codec}.mp4"
    mux[2] = live
    check(run(*mux, "--cut").returncode == 0, codec + " unclosed mux")
    live_data = open(live, "rb").read()
    # ends of the complete fragments and the frames held up to each, found independently of the C code
    ends, frames = [], 0
    for t, pos, n in boxes(live_data):
        if t == b"moof":
            k = live_data.index(b"trun", pos)
            count = int.from_bytes(live_data[k + 8:k + 12], "big")
        elif t == b"mdat":
            frames += count
            ends.append((pos + n, frames))
    first = ends[0][0]
    cuts = [("cut", live_data[:random.randrange(first, len(live_data))]) for _ in range(30)]
    cuts += [("cut-finished", data[:random.randrange(len(data) // 10, len(data))]) for _ in range(10)]
    for _ in range(5):                       # size grew but the data never reached the card
        n = random.randrange(first + 2000, len(live_data))
        z = random.randrange(100, 1500)
        cuts.append(("torn", live_data[:n - z] + bytes(z)))
    worst = 0.0
    for i, (kind, d) in enumerate(cuts):
        p = f"cut_{codec}.mp4"
        open(p, "wb").write(d)
        r = run(tool, "repair", p)
        if r.returncode:
            check(False, f"{codec} {kind} {i} len {len(d)} repair rc {r.returncode} {r.stderr[:200]}")
            continue
        s, dur, err = probe(p)
        ok, e = decodes(p)
        got = int(s.get("video", {}).get("nb_read_frames", 0))
        check(ok and not err, f"{codec} {kind} {i} len {len(d)} decode {e} {err}")
        if kind == "cut":
            want = [f for end, f in ends if end <= len(d)][-1]
            check(got == want and abs(dur - want / FPS) < 0.05, f"{codec} cut {i}: {got} frames {dur} s, want {want}")
            # the frames newer than the last full fragment are what is lost
            at = next((f for end, f in ends if end > len(d)), want)
            worst = max(worst, (at - want) / FPS)
    empty = live_data[:random.randrange(0, first - 1)]
    open("empty.mp4", "wb").write(empty)
    check(run(tool, "repair", "empty.mp4").returncode != 0, codec + " a file without a full fragment must be reported")
    print(f"{codec}: {len(cuts)} cut files tried, worst loss {worst:.2f} s of video")

print("FAILED:" if fails else "all tests passed", fails or "")
sys.exit(1 if fails else 0)
