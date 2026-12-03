#!/usr/bin/env python3
"""Event highlight editor (majlis rasmi) - one spec, two formats.

usage: build_event.py <spec.json> [--only L|P] [--skip-shots]

Spec (see event/SRITI_ANUGERAH.json):
  media        folder with the source files
  duration     exact length in seconds (frames = duration*fps)
  shots        visual track, back to back: src, in, dur, z:[z0,z1] (slow push), and per format
               framing: lx,ly (landscape crop centre, source px of the 1080x1920 frame),
               lmode "crop" | "fit" (vertical frame over blurred fill), px,py,pz (portrait).
  audio        placed clips: src, in, out, at (timeline s), gain (dB), kind speech|nat, fi/fo fades
  music        bed: src, gain (dB), duck under speech, fade_in, fade_out_end
  subs         [{t0,t1,text}] timeline seconds (built by tools/event_subs.py)
  texts        overlays: title / name / label cards
Output: exports/<name>_Landskap_4M.mp4 and _Potret_4M.mp4 (H.264 + AAC, 30 fps).
"""
import json, os, subprocess, sys, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
GRADE = "eq=contrast=1.05:saturation=1.07:gamma=1.02,colorbalance=rs=0.015:bs=-0.02:rm=0.02:bm=-0.02,vignette=angle=0.35"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:]); raise SystemExit("ffmpeg failed: " + " ".join(cmd[:8]))


def zexpr(z0, z1, dur):
    return f"({z0}+({z1}-{z0})*min(t/{dur},1))"


def shot_filter(s, fmt):
    dur = s["dur"]; z0, z1 = s.get("z", [1.0, 1.05])
    if fmt == "P":
        pz = s.get("pz", 1.0); Z = zexpr(z0 * pz, z1 * pz, dur)
        px, py = s.get("px", 540), s.get("py", 960)
        return (f"scale=w='trunc(1080*{Z}/2)*2+2':h=-2:eval=frame:flags=bicubic,"
                f"crop=1080:1920:x='min(max({px}*iw/1080-540,0),iw-1080)':y='min(max({py}*iw/1080-960,0),ih-1920)',"
                f"setsar=1,{GRADE}")
    lmode = s.get("lmode", "crop")
    if lmode == "crop":
        lz = s.get("lz", 1.0); Z = zexpr(z0 * lz, z1 * lz, dur)
        lx, ly = s.get("lx", 540), s.get("ly", 960)
        return (f"scale=w='trunc(1920*{Z}/2)*2+2':h=-2:eval=frame:flags=bicubic,"
                f"crop=1920:1080:x='min(max({lx}*iw/1080-960,0),iw-1920)':y='min(max({ly}*iw/1080-540,0),ih-1080)',"
                f"setsar=1,{GRADE}")
    # fit: the whole vertical frame centred over a blurred, darkened fill of itself
    Z = zexpr(z0, z1, dur); by = s.get("ly", 960)
    return (f"split[a][b];[a]scale=1920:-2,crop=1920:1080:0:'min(max({by}*1920/1080-540,0),ih-1080)',"
            f"gblur=sigma=40,eq=brightness=-0.12:saturation=0.8[bg];"
            f"[b]scale=w='trunc(608*{Z}/2)*2':h=-2:eval=frame,crop=608:1080:'(iw-608)/2':'(ih-1080)/2',setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:0,setsar=1,{GRADE}")


def render_shot(spec, i, s, fmt, work):
    out = f"{work}/{fmt}_{i:03d}.mp4"
    nfr = s["_frames"]
    src = os.path.join(spec["media"], s["src"])
    still = src.lower().endswith((".jpg", ".jpeg", ".png"))
    inp = (["-loop", "1", "-framerate", str(FPS), "-i", src] if still
           else ["-ss", f"{s['in']:.3f}", "-i", src])
    vf = shot_filter(s, fmt)
    if still:  # MVIMG stills carry EXIF rotation that -loop ignores: they are stored upright here
        vf = "format=yuv420p," + vf
    fc = f"[0:v]fps={FPS},{vf},format=yuv420p[v]"
    tmp = out[:-4] + ".part.mp4"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", fc, "-map", "[v]",
           "-frames:v", str(nfr), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-threads", "2", tmp]
    run(cmd)
    os.replace(tmp, out)  # atomic: a restart never leaves a half-written shot behind
    return out


def ass_time(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(spec, fmt, path):
    W, H = (1920, 1080) if fmt == "L" else (1080, 1920)
    if fmt == "L":
        sub = "Montserrat ExtraBold,52,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0.5,0,1,4,1.5,2,160,160,62,1"
    else:  # above the app UI zone (bottom ~ 420 px) and below faces
        sub = "Montserrat ExtraBold,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0.5,0,1,5,2,2,90,90,470,1"
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{sub}
Style: Kicker,Montserrat SemiBold,{34 if fmt=='L' else 40},&H006AB3D5,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,8,0,1,0,0,5,0,0,0,1
Style: Title,Montserrat Black,{104 if fmt=='L' else 112},&H00FFFFFF,&H00FFFFFF,&H00261708,&H80000000,0,0,0,0,100,100,3,0,1,0,4,5,0,0,0,1
Style: Gold,Montserrat Black,{88 if fmt=='L' else 92},&H006AB3D5,&H00FFFFFF,&H00261708,&H80000000,0,0,0,0,100,100,3,0,1,0,4,5,0,0,0,1
Style: Name,Montserrat ExtraBold,{50 if fmt=='L' else 54},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,7,0,0,0,1
Style: Role,Montserrat SemiBold,{30 if fmt=='L' else 32},&H006BE1FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,0,0,7,0,0,0,1
Style: Box,Montserrat SemiBold,10,&H00261708,&H00261708,&H00261708,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Label,Montserrat ExtraBold,{40 if fmt=='L' else 44},&H006AB3D5,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,6,0,1,0,3,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    def add(layer, t0, t1, style, text):
        ev.append(f"Dialogue: {layer},{ass_time(t0)},{ass_time(t1)},{style},,0,0,0,,{text}")
    def rect(x, y, w, h, col, alpha="00"):
        return f"{{\\an7\\pos({x},{y})\\bord0\\shad0\\1c&H{col}&\\1a&H{alpha}&\\p1}}m 0 0 l {w} 0 l {w} {h} l 0 {h}{{\\p0}}"
    for tx in spec.get("texts", []):
        t0, t1 = tx["t0"], tx["t1"]
        if tx["kind"] == "title":
            cy = H // 2 if fmt == "L" else 820
            fad = "{\\fad(700,600)}"
            add(1, t0, t1, "Box", "{\\fad(700,600)}" + rect(0, 0, W, H, "261708", "70"))
            # double gold frame
            m1, m2 = (70, 86) if fmt == "L" else (60, 76)
            for m, a in ((m1, "30"), (m2, "70")):
                th = 3
                for (x, y, w, h) in ((m, m, W - 2 * m, th), (m, H - m - th, W - 2 * m, th), (m, m, th, H - 2 * m), (W - m - th, m, th, H - 2 * m)):
                    add(2, t0, t1, "Box", "{\\fad(700,600)}" + rect(x, y, w, h, "6AB3D5", a))
            lines = tx["lines"]; gap = 128 if fmt == "L" else 136
            k = tx.get("kicker")
            y0 = cy - gap * (len(lines) - 1) / 2
            if k:
                add(3, t0, t1, "Kicker", f"{fad}{{\\pos({W//2},{int(y0 - (120 if fmt=='L' else 140))})}}{k}")
            for j, ln in enumerate(lines):
                st = "Gold" if j == len(lines) - 1 else "Title"
                d = 250 * j
                add(3, t0, t1, st, f"{{\\fad({700+d},600)\\pos({W//2},{int(y0 + gap*j)})\\t(0,{1200+d},\\fscx100\\fscy100)\\fscx92\\fscy92}}{ln}")
            ly = int(y0 + gap * (len(lines) - 1) + (95 if fmt == 'L' else 105))
            add(3, t0, t1, "Box", "{\\fad(900,600)}" + rect(W // 2 - 160, ly, 320, 4, "6AB3D5"))
            if tx.get("sub"):
                add(3, t0, t1, "Kicker", f"{fad}{{\\pos({W//2},{ly + 50})}}{tx['sub']}")
        elif tx["kind"] == "end":
            fd = "{\\fad(900,0)}"
            add(1, t0, t1, "Box", fd + rect(0, 0, W, H, "261708", "88"))
            cy = H // 2 if fmt == "L" else 900
            fs = 74 if fmt == "L" else 80; gap = 92 if fmt == "L" else 100
            y0 = cy - gap
            for j, ln in enumerate(tx["lines"]):
                st = "Gold" if j == len(tx["lines"]) - 1 else "Title"
                add(3, t0, t1, st, f"{{\\fad({900+200*j},0)\\fs{fs}\\pos({W//2},{int(y0 + gap*j)})}}{ln}")
            add(3, t0, t1, "Box", "{\\fad(1200,0)}" + rect(W // 2 - 140, int(y0 + gap * 2 + 70), 280, 4, "6AB3D5"))
        elif tx["kind"] == "name":
            if fmt == "L":
                x, y, w = 110, 820, 700
            else:
                x, y, w = 70, 1150, 760
            fd = "{\\fad(400,400)}"
            add(4, t0, t1, "Box", fd + rect(x, y, 10, 118, "6AB3D5"))
            add(4, t0, t1, "Box", fd + rect(x + 10, y, w, 118, "261708", "28"))
            add(5, t0, t1, "Name", fd + f"{{\\pos({x+38},{y+14})}}{tx['name']}")
            add(5, t0, t1, "Role", fd + f"{{\\pos({x+40},{y+74})}}{tx['role']}")
        elif tx["kind"] == "label":
            y = 150 if fmt == "L" else 330
            fd = "{\\fad(500,500)}"
            add(4, t0, t1, "Label", fd + f"{{\\pos({W//2},{y})}}{tx['text']}")
            add(4, t0, t1, "Box", fd + rect(W // 2 - 70, y + 38, 140, 3, "6AB3D5"))
    for s in spec.get("subs", []):
        add(0, s["t0"], s["t1"], "Sub", s["text"].replace("\n", "\\N"))
    open(path, "w").write(hdr + "\n".join(ev) + "\n")


def build_audio(spec, work):
    """Speech + natural sound placed on the timeline, music bed ducked under speech."""
    D = spec["duration"]; ins = []; f_sp = []; f_nat = []
    for k, a in enumerate(spec["audio"]):
        ins += ["-i", os.path.join(spec["media"], a["src"])]
        dur = a["out"] - a["in"]; fi, fo = a.get("fi", 0.08), a.get("fo", 0.12)
        chain = (f"[{k}:a]atrim={a['in']}:{a['out']},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,")
        if a["kind"] == "speech":
            chain += "highpass=f=85,afftdn=nr=10:nf=-40,acompressor=threshold=-22dB:ratio=3:attack=8:release=200:makeup=2,"
        chain += (f"volume={a.get('gain',0)}dB,afade=t=in:d={fi},afade=t=out:st={max(0,dur-fo)}:d={fo},"
                  f"adelay={int(a['at']*1000)}|{int(a['at']*1000)},apad=whole_dur={D}[a{k}]")
        (f_sp if a["kind"] == "speech" else f_nat).append((chain, f"[a{k}]"))
    m = spec["music"]; mk = len(spec["audio"])
    ins += ["-stream_loop", "-1", "-i", os.path.join(spec["media"], m["src"])]
    env = m.get("env", [])  # [[t, dB], ...] piecewise volume of the bed
    vol = "0"
    for (t0, g0), (t1, g1) in reversed(list(zip(env, env[1:]))):
        vol = f"if(between(t,{t0},{t1}),{g0}+({g1}-{g0})*(t-{t0})/{max(1e-3,t1-t0)},{vol})"
    fc = [c for c, _ in f_sp + f_nat]
    sp = "".join(l for _, l in f_sp); nat = "".join(l for _, l in f_nat)
    fc.append(f"{sp}amix=inputs={len(f_sp)}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9,asplit=2[sp][key]")
    fc.append(f"{nat}amix=inputs={len(f_nat)}:normalize=0[nat]")
    fc.append(f"[{mk}:a]atrim=0:{D},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
              f"volume='pow(10,({vol})/20)':eval=frame,volume={m.get('gain',-18)}dB,"
              f"afade=t=in:d={m.get('fade_in',2)},afade=t=out:st={D-m.get('fade_out',4)}:d={m.get('fade_out',4)}[mus]")
    fc.append("[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=600[musd]")
    fc.append(f"[sp][nat][musd]amix=inputs=3:normalize=0,alimiter=limit=0.89,atrim=0:{D}[out]")
    out = f"{work}/mix.wav"
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]",
         "-ar", "48000", "-ac", "2", out])
    return out


def main():
    spec_path = sys.argv[1]; only = None; skip = "--skip-shots" in sys.argv
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    spec = json.load(open(spec_path))
    spec["media"] = os.path.expanduser(spec["media"])
    name = spec["name"]; D = spec["duration"]
    work = os.path.join(spec["media"], "work_" + name); os.makedirs(work, exist_ok=True)
    # frame-exact shot lengths summing to the whole duration
    total = round(D * FPS); acc = 0.0; used = 0
    for s in spec["shots"]:
        acc += s["dur"]; end = round(acc * FPS); s["_frames"] = end - used; used = end
    if used != total:
        raise SystemExit(f"shots sum to {used/FPS:.3f}s, need {D}s")
    mix = f"{work}/mix.wav"
    if not (skip and os.path.exists(mix)) or "--remix" in sys.argv:
        mix = build_audio(spec, work)
    print("audio ok", flush=True)
    os.makedirs(os.path.join(ROOT, "exports"), exist_ok=True)
    for fmt, label in (("L", "Landskap"), ("P", "Potret")):
        if only and fmt != only:
            continue
        from concurrent.futures import ThreadPoolExecutor
        lst = [f"{work}/{fmt}_{i:03d}.mp4" for i in range(len(spec["shots"]))]
        todo = [(i, s) for i, s in enumerate(spec["shots"]) if not (skip and os.path.exists(lst[i]))]
        with ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as ex:
            for f in [ex.submit(render_shot, spec, i, s, fmt, work) for i, s in todo]:
                f.result()
        print(fmt, "shots ok", flush=True)
        open(f"{work}/{fmt}.txt", "w").write("".join(f"file '{p}'\n" for p in lst))
        ass = f"{work}/{fmt}.ass"; build_ass(spec, fmt, ass)
        out = os.path.join(ROOT, "exports", f"{name}_{label}_4M.mp4")
        vf = f"ass={ass}:fontsdir=/root/.fonts,fade=t=in:d=1.0,fade=t=out:st={D-1.6}:d=1.6,format=yuv420p"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{work}/{fmt}.txt",
             "-i", mix, "-vf", vf, "-map", "0:v", "-map", "1:a", "-r", str(FPS), "-frames:v", str(total),
             "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-t", str(D), "-movflags", "+faststart", out])
        print("wrote", out, flush=True)


if __name__ == "__main__":
    main()
