#!/usr/bin/env python3
"""Writes event/SRITI_ANUGERAH.json: the edit of YB Ustaz Ismi at Hari Anugerah SRITI At-Taalim.

All source times are seconds in the original files (media folder ~/media_sriti, files from the
Drive folder). Speech segments are snapped to the quiet gaps of MAIN.mp4, subtitles are the
proof-read text mapped onto whisper word timings (tx/w_*.json), never invented timings.
"""
import json, os, re, difflib
import numpy as np

MEDIA = "/home/user/media_sriti"
TX = MEDIA + "/tx"
E = np.load(TX + "/energy.npy")  # 50 ms RMS dB of MAIN audio
HOP = 0.05
D = 240.0
MAIN = "MAIN.mp4"


def snap_in(t, look=0.8):
    i = int(t / HOP)
    for k in range(i, max(0, i - int(look / HOP)), -1):
        if E[k] < -24:
            return round(k * HOP + HOP, 2)
    return t


def snap_out(t, look=0.8):
    i = int(t / HOP)
    for k in range(i, i + int(look / HOP)):
        if E[k] < -24:
            return round(k * HOP, 2)
    return t


# --- speech: (whisper window, approx in, approx out, proof-read text, timeline start) ---
SEG = [
    ("S1", 78, 80.0, 108.7,
     "Alhamdulillah, kita bertemu pada hari ini. Firman Allah Taala: A'uzubillahi minasy syaitanir rajim. "
     "Yarfa'illahullazina amanu minkum, wallazina utul 'ilma darajat. Diangkat, Allah mengangkat darjat "
     "bagi orang-orang yang beriman di kalangan kamu, dan orang-orang yang memiliki ilmu, dengan darjat-darjat "
     "ketinggian yang banyak. Sadaqallahul 'azim.", 32.0),
    ("S2", 78, 112.0, 136.65,
     "Pertama-tamanya, saya mengucapkan setinggi-tinggi penghargaan kepada pihak sekolah, guru-guru yang telah "
     "menjayakan majlis Hari Anugerah Kecemerlangan SRITI At-Taalim pada malam ini, beserta anak-anak murid, "
     "juga kerjasama daripada ibu bapa.", None),
    ("S3", 78, 137.8, 167.4,
     "Pesan saya kepada anak-anak: pertama, belajarlah bersungguh-sungguh. Belajar sampai jadi pakar dalam "
     "bidang yang kita ceburi. Budayakan kecemerlangan, budayakan suka membaca, budayakan kebiasaan untuk "
     "bertanya guru.", None),
    ("S4", 340, 345.0, 375.4,
     "Bagi ibu bapa, pesan saya untuk kita: ambil berat anak-anak kita, berikan belaian kasih sayang untuk "
     "mereka. Mendidik dan mengajar anak-anak bukan hanya tanggungjawab ibu. Mendidik anak-anak juga adalah "
     "tanggungjawab bapa. Dan mendidik anak-anak ini bukan ikut mood kita: ada mood kita ajar, tak ada mood "
     "kita tak ajar. Mendidik anak-anak ini tanggungjawab bersama ibu dan bapa.", None),
    ("S7", 1000, 1002.25, 1030.25,
     "Jadi, secara keseluruhan saya sangat berpuas hati dengan pencapaian. Namun kita kena usahakan lagi "
     "kecemerlangan yang berganda, mencontohi contoh-contoh yang ada di sekeliling kita, supaya kita dapat "
     "kecemerlangan tahap yang semaksimal mungkin, untuk kebaikan kita dan keluarga kita, insyaAllah.", None),
    ("PANTUN", 1045, 1047.0, 1060.3,
     "Anak merpati terbang ke hulu, hinggap sebentar di pohon ara. Wahai murid, tuntutlah ilmu, "
     "pelihara adab, santuni saudara.", 177.0),
    ("LAFAZ", 1045, 1086.9, 1099.75,
     "Jadi, saya dengan lafaz Bismillahirrahmanirrahim merasmikan Hari Anugerah Kecemerlangan bagi SRITI "
     "At-Taalim Seri Iskandar. Siru 'ala barakatillah. Assalamualaikum warahmatullahi wabarakatuh.", 191.0),
]
GAP = 0.6


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def words(win, a, b):
    out = []
    for s in json.load(open(f"{TX}/w_{win}.json"))["transcription"]:
        t = s["text"].strip()
        if not t:
            continue
        st = win + s["offsets"]["from"] / 1000; en = win + s["offsets"]["to"] / 1000
        if en > a - 0.3 and st < b + 0.3:
            out.append({"text": t, "start": max(st, a), "end": min(en, b)})
    return out


def align(raw, text):
    new = text.split(); A = [norm(w["text"]) for w in raw]; B = [norm(w) for w in new]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=A, b=B, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                out.append({"text": new[j1 + k], "start": raw[i1 + k]["start"], "end": raw[i1 + k]["end"]})
        elif tag in ("replace", "insert") and j2 > j1:
            if i2 > i1:
                a, b = raw[i1]["start"], raw[i2 - 1]["end"]
            else:
                a = out[-1]["end"] if out else raw[0]["start"]
                b = raw[i1]["start"] if i1 < len(raw) else a + 0.35 * (j2 - j1)
            wts = [max(1, len(new[j1 + k])) for k in range(j2 - j1)]; tot = sum(wts); t = a
            for k in range(j2 - j1):
                d = (b - a) * wts[k] / tot
                out.append({"text": new[j1 + k], "start": t, "end": t + d}); t += d
    return out


def cues(ws, maxc=42):
    """Cues at phrase boundaries (punctuation); long phrases split into balanced chunks, short ones merged."""
    for w in ws:  # whisper stretches a word over the following pause: don't let highlights linger
        w["end"] = min(w["end"], w["start"] + 1.0)
    phrases, cur = [], []
    for w in ws:
        cur.append(w)
        if re.search(r"[.,:;!?]$", w["text"]):
            phrases.append(cur); cur = []
    if cur:
        phrases.append(cur)
    L = lambda ph: len(" ".join(x["text"] for x in ph))
    merged = []
    for ph in phrases:
        if merged and (L(merged[-1]) < 8 or L(ph) < 12 or (L(merged[-1]) < 16 and L(merged[-1] + ph) <= maxc)):
            merged[-1] = merged[-1] + ph
        else:
            merged.append(ph)
    out = []
    for ph in merged:
        n = -(-L(ph) // maxc)
        target = L(ph) / n; chunk = []
        for i, w in enumerate(ph):
            chunk.append(w)
            left = len(ph) - i - 1
            if len(out) >= 0 and L(chunk) >= target - 4 and left >= 2 and n > 1:
                out.append(chunk); chunk = []; n -= 1; target = L(ph[i + 1:]) / n
        if chunk:
            out.append(chunk)
    return [{"t0": c[0]["start"], "t1": c[-1]["end"], "text": " ".join(x["text"] for x in c)} for c in out]


speech_audio, subs, placed = [], [], {}
t = None
for name, win, a, b, text, at in SEG:
    a2, b2 = snap_in(a), snap_out(b)
    if at is None:
        at = round(t + GAP, 2)
    raw = words(win, a2, b2)
    for c in cues(align(raw, text)):
        subs.append({"t0": round(at + c["t0"] - a2, 2), "t1": round(at + c["t1"] - a2 + 0.25, 2), "text": c["text"]})
    t = at + (b2 - a2)
    placed[name] = (a2, b2, at, t)
    speech_audio.append({"src": MAIN, "in": a2, "out": b2, "at": at, "kind": "speech", "gain": 0})

# lafaz is followed by the hall's applause: carry it under the reveal of the gimmick (L-cut)
la, lb, lat, lt = placed["LAFAZ"]
speech_audio.append({"src": MAIN, "in": lb, "out": lb + 4.5, "at": lt, "kind": "nat", "gain": -3, "fi": 0.05, "fo": 2.5})

# subtitles: no overlaps, readable minimum
subs.sort(key=lambda s: s["t0"])
for i, s in enumerate(subs):
    if i + 1 < len(subs):
        s["t1"] = min(s["t1"], subs[i + 1]["t0"] - 0.04)
    s["t1"] = round(max(s["t1"], s["t0"] + 0.9), 2)

for k, v in placed.items():
    print(f"{k:7s} src {v[0]:8.2f}-{v[1]:8.2f}  timeline {v[2]:7.2f}-{v[3]:7.2f}  ({v[1]-v[0]:.2f}s)")


def M(seg, start, end, **fr):
    """A-roll shot of YB speaking, in sync with its speech segment."""
    a2, b2, at, tt = placed[seg]
    assert at - 0.01 <= start and end <= tt + 0.01, (seg, start, end, at, tt)
    return {"src": MAIN, "in": round(a2 + start - at, 3), "dur": round(end - start, 3), **fr}


# framing presets (source px of the upright 1080x1920 frame)
YB_L = {"lx": 560, "ly": 700}                    # head + shoulders over the podium
YB_P = {"px": 560, "py": 760, "pz": 1.28}
CLOSE = {"lz": 1.12, "lx": 580, "ly": 640, "pz": 1.45, "px": 590, "py": 700}
AW = {"lx": 540, "ly": 1000, "pz": 1.45, "px": 560, "py": 1050}   # award handover on stage


def B(src, tin, dur, **fr):
    return {"src": src, "in": tin, "dur": dur, **fr}


V = "VID_20261203_"
S = []  # visual track, back to back
add = S.append
# 0:00-0:18 opening: the venue, the people
add(B(V + "211521.mp4", 180.0, 3.6, z=[1.0, 1.08], lx=420, ly=950, px=460, py=1000, pz=1.15))   # stage + banner
add(B(V + "202030.mp4", 10.0, 3.4, z=[1.0, 1.06], ly=1600))                             # hall full of students
add(B(V + "203028.mp4", 5.0, 3.4, z=[1.02, 1.08], ly=1050))                                     # students in prayer
add(B(V + "203125.mp4", 4.0, 3.2, z=[1.0, 1.06], ly=1150))                                      # parents
add(B(V + "203105.mp4", 3.0, 2.8, z=[1.0, 1.06], ly=1050))                                      # teachers
add(B(V + "201747.mp4", 1.0, 1.6, z=[1.0, 1.04], ly=1000))                                      # the door opens
# 0:18-0:32 arrival under the title
add(B(V + "201747.mp4", 7.0, 4.6, z=[1.0, 1.05], ly=640, lx=600))                              # red carpet
add(B("MVIMG_20261203_201807.jpg", 0, 3.2, z=[1.0, 1.07], lmode="fit"))                         # YB smiling
add(B(V + "201747.mp4", 22.0, 3.0, z=[1.0, 1.05], ly=620))                                      # greets a family
add(B(V + "202608.mp4", 0.5, 3.2, z=[1.0, 1.05], ly=700, lx=600))                             # seated, at ease
# S1 32.0- ayat
s1a, s1b, s1at, s1t = placed["S1"]
add(M("S1", 32.0, 40.0, z=[1.0, 1.05], **YB_L, **YB_P))
add(B(V + "203028.mp4", 12.0, 4.0, z=[1.0, 1.06], ly=1050))
add(M("S1", 44.0, 49.5, z=[1.02, 1.08], **CLOSE))
add(B(V + "202731.mp4", 4.0, 4.0, z=[1.0, 1.06], ly=1250, py=1100))
add(M("S1", 53.5, s1t, z=[1.0, 1.05], **YB_L, **YB_P))
# S2 penghargaan  (gap -> B-roll bridges it)
s2a, s2b, s2at, s2t = placed["S2"]
add(B(V + "202433.mp4", 3.0, round(s2at + 1.2 - s1t, 3), z=[1.0, 1.05], ly=1150))
add(M("S2", s2at + 1.2, s2at + 7.0, z=[1.02, 1.07], **YB_L, **YB_P))
add(B(V + "203105.mp4", 1.5, 4.2, z=[1.0, 1.07], ly=1050))                                      # guru-guru
add(B(V + "211015.mp4", 3.0, 3.2, z=[1.0, 1.05], lx=420, ly=950, px=460, py=1000, pz=1.15))  # majlis: the stage
add(M("S2", s2at + 14.4, s2at + 17.4, z=[1.03, 1.08], **CLOSE))
add(B(V + "203028.mp4", 16.0, 3.4, z=[1.0, 1.06], ly=1050))                                     # anak-anak murid
add(B(V + "203125.mp4", 12.0, round(s2t - (s2at + 20.8) + 0.6, 3), z=[1.0, 1.06], ly=1150))    # ibu bapa
# S3 pesan kepada anak-anak
s3a, s3b, s3at, s3t = placed["S3"]
add(M("S3", s3at, s3at + 7.0, z=[1.0, 1.05], **YB_L, **YB_P))
add(B(V + "203028.mp4", 22.0, 3.6, z=[1.02, 1.08], ly=1050))
add(M("S3", s3at + 10.6, s3at + 16.5, z=[1.02, 1.08], **CLOSE))
add(B(V + "201857.mp4", 10.2, 1.8, z=[1.0, 1.04], ly=1000))                                     # students standing
add(B(V + "202731.mp4", 8.0, 3.0, z=[1.0, 1.05], ly=1250, py=1100))
add(M("S3", s3at + 21.3, s3at + 25.0, z=[1.0, 1.05], **YB_L, **YB_P))
add(B(V + "203447.mp4", 3.0, round(s3t + 0.3 - (s3at + 25.0), 3), z=[1.0, 1.06], ly=900, px=520))  # boy on stage
# S4 ibu bapa
s4a, s4b, s4at, s4t = placed["S4"]
add(B(V + "203125.mp4", 6.0, round(s4at + 3.5 - (s3t + 0.3), 3), z=[1.0, 1.06], ly=1000))
add(M("S4", s4at + 3.5, s4at + 10.0, z=[1.0, 1.05], **YB_L, **YB_P))
add(B("MVIMG_20261203_201811.jpg", 0, 3.5, z=[1.0, 1.07], lmode="fit"))
add(M("S4", s4at + 13.5, s4at + 20.0, z=[1.02, 1.08], **CLOSE))
add(B(V + "203125.mp4", 20.0, 3.5, z=[1.0, 1.06], ly=1150))
add(M("S4", s4at + 23.5, s4t, z=[1.0, 1.05], **YB_L, **YB_P))
# S7 penutup ucapan
s7a, s7b, s7at, s7t = placed["S7"]
add(B(V + "202433.mp4", 10.0, round(s7at + 2.0 - s4t, 3), z=[1.0, 1.05], ly=1150))
add(M("S7", s7at + 2.0, s7at + 8.5, z=[1.0, 1.05], **YB_L, **YB_P))
add(B(V + "202030.mp4", 15.0, 3.5, z=[1.0, 1.06], ly=1150))
add(M("S7", s7at + 12.0, s7at + 17.0, z=[1.02, 1.08], **CLOSE))
add(B(V + "203028.mp4", 26.0, 3.5, z=[1.02, 1.08], ly=1050))
add(M("S7", s7at + 20.5, s7t, z=[1.0, 1.05], **YB_L, **YB_P))
# pantun + lafaz perasmian: on YB's face
pa, pb, pat, pt = placed["PANTUN"]
add(B(V + "202914.mp4", 3.0, round(pat - s7t, 3), z=[1.0, 1.05], ly=1100))                      # VIPs
add(M("PANTUN", pat, pat + 6.5, z=[1.0, 1.06], **YB_L, **YB_P))
add(B(V + "203028.mp4", 8.0, 3.6, z=[1.02, 1.08], ly=1050))                                     # "wahai murid"
add(M("PANTUN", pat + 10.1, pt - 1.0, z=[1.02, 1.07], **CLOSE))
la, lb, lat, lt = placed["LAFAZ"]
add(B(V + "202914.mp4", 6.0, round(lat + 1.2 - (pt - 1.0), 3), z=[1.0, 1.04], ly=1100))         # VIPs listen (J/L cut)
add(M("LAFAZ", lat + 1.2, lt, z=[1.06, 1.22], lx=580, ly=660, px=580, py=720, pz=1.3))                 # slow push-in
# reveal: YB sprays the board and the title appears
REV0 = round(lt, 3)
add(B(V + "210529.mp4", 72.0, 2.6, z=[1.0, 1.05], lx=540, ly=900, px=600, py=950, pz=1.2))
add(B(V + "210529.mp4", 161.0, round(209.0 - REV0 - 2.6, 3), z=[1.0, 1.07], lx=480, ly=900, px=520, py=950, pz=1.2))
# 3:28-3:54 awards
add(B(V + "211521.mp4", 182.5, 3.5, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 188.0, 4.2, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 261.5, 3.8, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 287.0, 3.6, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 303.5, 3.6, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 328.5, 3.4, z=[1.0, 1.06], **AW))
add(B(V + "211521.mp4", 202.8, 3.9, z=[1.0, 1.06], **AW))
# 3:54-4:00 closing
used = sum(s["dur"] for s in S)
add(B(V + "211521.mp4", 229.4, round(D - used, 3), z=[1.0, 1.08], **AW))

# natural sound: opening ambience and the award ceremony (applause, the hall)
nat = []
tl = 0.0
for s in S:
    if s["src"] != MAIN and not s["src"].endswith(".jpg") and (tl < 32 or tl >= REV0):
        g = -16 if tl < 32 else -9
        if s["src"].endswith("210529.mp4"):
            g = -30  # camera operator chatter in this clip
        nat.append({"src": s["src"], "in": s["in"], "out": s["in"] + s["dur"], "at": round(tl, 3), "kind": "nat",
                    "gain": g, "fi": 0.15, "fo": 0.2})
    tl += s["dur"]

texts = [
    {"kind": "title", "t0": 18.0, "t1": 31.4, "kicker": "MAJLIS", "lines": ["HARI ANUGERAH", "SRITI AT-TAALIM", "SERI ISKANDAR"],
     "sub": "3 DISEMBER 2026"},
    {"kind": "name", "t0": 33.0, "t1": 39.5, "name": "YB USTAZ ISMI", "role": "MERASMIKAN HARI ANUGERAH KECEMERLANGAN"},
    {"kind": "label", "t0": 49.6, "t1": 53.4, "text": "SURAH AL-MUJADILAH : 11"},
    {"kind": "label", "t0": 191.2, "t1": 196.0, "text": "LAFAZ PERASMIAN"},
    {"kind": "label", "t0": 209.4, "t1": 213.5, "text": "PENYAMPAIAN ANUGERAH"},
    {"kind": "end", "t0": 235.4, "t1": 240.0, "lines": ["HARI ANUGERAH", "SRITI AT-TAALIM", "SERI ISKANDAR"]},
]

spec = {
    "name": "YB_Ismi_Hari_Anugerah_SRITI_At_Taalim",
    "media": "/home/user/media_sriti",
    "duration": D,
    "shots": S,
    "audio": speech_audio + nat,
    "music": {"src": "bed.wav", "gain": 0, "fade_in": 2.5, "fade_out": 4.0,
              "env": [[0, -5], [30, -5], [33, -15], [201, -15], [205, -6], [233, -6], [240, -6]]},
    "subs": subs,
    "texts": texts,
}
json.dump(spec, open(os.path.join(os.path.dirname(__file__), "SRITI_ANUGERAH.json"), "w"), ensure_ascii=False, indent=1)
print("shots", len(S), "sum", round(sum(s["dur"] for s in S), 3), "subs", len(subs))
