#!/usr/bin/env python3
"""Writes episode.json for the MyBrain supplementary question (Parit) + the minister's full reply.
Segment text comes from the whisper tokens with the fixes below, so word counts always match.
Re-run after editing, then: python3 ../.claude/skills/video-mp/engine/vmp.py build ."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(f, off):
    return [{**w, "start": w["start"] + off, "end": w["end"] + off} for w in json.load(open(os.path.join(ROOT, "assets/source", f)))]
YB, MIN = load("yb.json", 258), load("menteri.json", 332)

FIX = {"kekandai": "kekanda", "berhubungan": "Berhormat", "dipertua": "Yang|di-Pertua,", "mood": "mod", "Mood": "mod",
       "moodnya": "modnya", "Rigid": "rigid", "memperolehi": "memperoleh", "Penyelidikan": "penyelidikan",
       "IPTS": "IPTS", "KPT": "KPT", "PhD": "PhD", "Masters": "Masters"}
# position-specific fixes (source time of the whisper word → replacement)
AT = {458.10: "…",            # heard as "2020"; 2nd pass: "sekitar pada tahun 2024 kita hanya dapat 427"
      438.20: "Pendidikan",    # 2nd pass: "Timbalan Menteri Pendidikan … ada di sini"
      370.89: "kursus"}        # "mod … kursus" (whisper: "khususnya"); with "kombinasinya" that follows
KEEP_CASE = {"IPTS", "KPT", "PhD", "Masters", "Yang|di-Pertua,", "Berhormat", "Pendidikan"}

def text(src, a, b):
    ws = [w for w in src if w["start"] >= a - 0.03 and w["end"] <= b + 0.05]
    out = []
    for w in ws:
        t = AT.get(round(w["start"], 2), FIX.get(w["text"], w["text"]))
        if t not in KEEP_CASE:
            t = t.lower()
        out.append(t)
    s = " ".join(out)
    for x, y in (("yang Berhormat", "Yang Berhormat"), ("tuan Yang", "Tuan Yang"), ("Berhormat menteri", "Berhormat Menteri"),
                 ("timbalan menteri Pendidikan", "Timbalan Menteri Pendidikan")):
        s = s.replace(x, y)
    return s[0].upper() + s[1:]

YB_CROP, YB_FACE = [516, 688, 409, 0], [540, 488]
MIN_CROP, MIN_FACE = [516, 688, 422, 0], [540, 209]   # he moves between x≈550–800: keep the whole crop width on screen
W, M = 1.36, 1.5
def cam(*shots, wide=None, med=None):
    out = []
    W_, M_ = wide or W, med or M
    for at, s in shots:
        if s == "W":
            out.append({"at": at, "scale": W_, "fy": 760, "to": round(W_ + 0.05, 2)})
        elif s == "M":
            out.append({"at": at, "scale": M_, "fy": 740, "to": round(M_ + 0.04, 2)})
        else:
            out.append({"at": at, "scale": s, "fy": 740, "to": round(s + 0.05, 2)})
    return out

def card(start, end, kicker, rows, pill=None):
    c = {"start": start, "end": end, "kicker": kicker, "rows": rows}
    if pill:
        c["pill"] = pill
    return c
def big(*lines, size=100):
    return {"kind": "big", "size": size, "lines": [list(l) for l in lines]}
def w(t, at=None, c=None):
    d = {"t": t}
    if at is not None: d["at"] = at
    if c: d["c"] = c
    return d
def small(*words, size=34, **kw):
    return {"kind": "small", "size": size, "words": list(words), **kw}

segments = [
  {"id": "a", "role": "hook", "src": [324.50, 333.22], "energy": "high", "crop": YB_CROP, "face": YB_FACE,
   "camera": cam((324.50, "W"), (330.22, 1.55)),
   "sfx": [{"file": "impact-bass-1", "at": 330.22, "volume": 0.2}],
   "cards": [
     card(324.50, 329.95, "Soalan tambahan  |  Dewan Rakyat", [big([w("Program MyBrain")], [w("naikkan bilangan", c="yel")], size=96)]),
     card(329.95, 333.22, "Gesaan YB Parit", [{"kind": "num", "num": "500", "at": 330.22, "size": 170, "c": "yel",
          "lead": {"t": "Daripada", "at": 329.97}, "side": [w("kepada jumlah", 331.41), w("yang lebih lagi", 332.01)]}]),
   ]},
  {"id": "b1", "role": "issue", "src": [258.77, 272.42], "crop": YB_CROP, "face": YB_FACE, "freeze_at": 273.0,
   "camera": [{"at": 258.77, "scale": W, "fy": 760, "to": 1.48}],
   "cards": [
     {"type": "lowerthird", "start": 258.95, "end": 264.0},
     card(264.1, 272.40, "Soalan tambahan", [big([w("Soalan saya", 265.74)], [w("ada", 266.49), w("dua", 266.74, "yel")])]),
   ]},
  {"id": "b2", "role": "issue", "src": [272.42, 333.66], "continue": True, "crop": YB_CROP, "face": YB_FACE,
   "camera": cam((272.42, "W"), (285.40, "M"), (297.12, "W"), (305.18, "M"), (317.21, "W"), (324.58, 1.58)),
   "cards": [
     card(272.5, 285.3, "Soalan 1  ·  syarat", [big([w("Longgarkan", 272.72), w("syarat", 273.44, "yel")]),
          small(w("Kini:", 275.02, "gold"), w("mod penyelidikan", 277.61)),
          small(w("orang awam ·", 281.66), w("pensyarah IPTS", 282.76))], pill="Petikan ucapan"),
     card(285.4, 297.0, "Cadangan YB Parit", [big([w("Mod kursus", 290.23, "yel")], [w("& penyelidikan", 291.53)], size=96)]),
     card(297.1, 305.1, "Buka kepada pihak lain", [big([w("Anak muda", 297.97), w("ekonomi gig", 300.76, "yel")], size=84),
          small(w("& pekerja sektor swasta", 302.12))]),
     card(305.2, 317.15, "Soalan 2  ·  bilangan", [small(w("“Inisiatif yang sangat baik”", 309.16), italic=True),
          big([w("Tambah", 313.44), w("bilangan", 313.88, "yel")]),
          small(w("tidak terhad kepada", 314.52), w("500", 315.73, "yel"), w("sahaja", 316.38))]),
     card(317.25, 324.45, "Belanjawan 2027", [small(w("Sudah dimasukkan dalam", 318.32), w("belanjawan 2027?", 319.46, "yel")),
          {"kind": "stats", "items": [{"num": "19.1 bilion", "at": 323.02, "unit": "peruntukan KPT (disebut YB)", "unit_at": 321.5}]}],
          pill="Petikan ucapan"),
     card(324.55, 333.62, "Gesaan YB Parit", [small(w("Wajar naikkan bilangan", 326.84)),
          {"kind": "num", "num": "500", "at": 330.22, "size": 160, "lead": {"t": "Daripada", "at": 329.77},
           "side": [w("kepada jumlah", 331.41), w("yang lebih lagi", 332.01)]}]),
   ]},
  {"id": "c1", "role": "answer", "src": [334.95, 345.00], "crop": MIN_CROP, "face": MIN_FACE, "freeze_at": 346.0,
   "camera": [{"at": 334.95, "scale": 1.06, "fy": 760, "to": 1.16}],
   "cards": [
     {"type": "lowerthird", "start": 335.1, "end": 344.9, "name": "Dr. Zambry bin Abd Kadir", "seat": "Menteri Pendidikan Tinggi",
      "loc": "Jawapan menteri  |  Dewan Rakyat"},
   ]},
  {"id": "c2", "role": "answer", "src": [345.00, 490.25], "continue": True, "crop": MIN_CROP, "face": MIN_FACE,
   "camera": cam((345.00, "W"), (359.30, "M"), (371.72, "W"), (384.62, "M"), (397.54, "W"), (410.58, "M"), (416.18, "W"),
                 (427.74, "M"), (440.80, "W"), (453.60, "M"), (465.36, 1.3), (478.46, "W"), wide=1.06, med=1.2),
   "cards": [
     card(345.1, 359.2, "Jawapan  ·  soalan 1", [big([w("Tidak terlalu", 347.76)], [w("rigid", 348.68, "yel")]),
          small(w("Sains:", 355.06, "gold"), w("perlu mod penyelidikan", 357.76))]),
     card(359.3, 371.6, "Sains sosial", [big([w("Kelonggaran", 365.88, "yel")]),
          small(w("Mod penyelidikan", 367.10), w("+ mod kursus", 370.54))]),
     card(371.75, 384.5, "Masters & PhD", [big([w("Penyelidikan", 381.14)], [w("kena ada", 383.56, "gold")])]),
     card(384.6, 397.4, "Jawapan  ·  soalan 1", [small(w("Tidak sama dengan", 385.12), w("penyelidikan sains", 386.32)),
          big([w("Kita", 389.72), w("bukakan", 390.20, "yel")])]),
     card(397.5, 416.05, "Orang awam termasuk", [big([w("Tidak bekerja", 406.32)], [w("& pekerja gig", 409.50, "yel")], size=92),
          small(w("Tidak berpendapatan tetap", 414.78))]),
     card(416.15, 427.65, "Jawapan  ·  soalan 2", [{"kind": "num", "num": "500", "at": 421.89, "size": 170, "c": "yel",
          "lead": {"t": "Kuota", "at": 421.40}, "side": [w("untuk peringkat ini", 423.05)]}]),
     card(427.75, 447.4, "Sejarah program", [big([w("Program 2.0", 433.72)]),
          small(w("Mula 2011 ·", 435.94), w("diberhentikan ·", 444.14), w("semula 2024", 446.46, "yel"))]),
     card(447.5, 465.25, "Pelaksanaan", [{"kind": "stats", "items": [
          {"num": "500", "at": 453.13, "unit": "kuota", "unit_at": 453.6},
          {"num": "427", "at": 464.28, "unit": "tahun 2024", "unit_at": 462.45}]}], pill="Petikan jawapan"),
     card(465.35, 478.35, "Pencapaian", [{"kind": "stats", "items": [
          {"num": "471", "at": 467.12, "unit": "tahun 2025", "unit_at": 466.05},
          {"num": "94%", "at": 477.50, "unit": "disebut menteri", "unit_at": 477.6}]}], pill="Petikan jawapan"),
     card(478.45, 490.20, "Masa depan", [big([w("Bukakan lagi", 485.31), w("ruang", 486.20, "yel")], size=92),
          small(w("Sekiranya ada", 486.75), w("peruntukan", 487.66, "yel"))]),
   ]},
]
for s in segments:
    s["gain_db"] = 4 if s["id"].startswith(("a", "b")) else 9   # YB mic is hotter than the minister's
    src = YB if s["id"].startswith(("a", "b")) else MIN
    s["text"] = text(src, *s["src"])
    if s.get("continue"):   # mid-sentence carry-on from the previous segment
        s["text"] = s["text"][0].lower() + s["text"][1:]

ep = {
  "id": "soalan-tambahan-mybrain",
  "title": "Soalan Tambahan Parit: Program MyBrain (jawapan Menteri Pendidikan Tinggi)",
  "source": "assets/source/soalan.mp4",
  "crop": YB_CROP, "face": YB_FACE, "gain_db": 6, "speech_volume": 1,   # source sits around −21 LUFS "grade": None,
  "location": "Dewan Rakyat  |  Parlimen Malaysia", "location_lt": "Soalan tambahan  |  Dewan Rakyat",
  "mp": {"name": "Hj. Muhammad Ismi bin Mat Taib", "name_lines": ["Hj. Muhammad Ismi", "bin Mat Taib"], "seat": "Ahli Parlimen Parit, Perak"},
  "transcripts": [{"file": "assets/source/yb.json", "offset": 258}, {"file": "assets/source/menteri.json", "offset": 332}],
  "keywords": ["500", "syarat", "longgarkan", "kursus", "penyelidikan", "gig", "swasta", "bilangan", "2027", "19.1", "bilion",
               "rigid", "kelonggaran", "bukakan", "kuota", "427", "471", "94%", "peruntukan", "naikkan", "IPTS"],
  "segments": segments,
  "end": {"duration": 6.5, "box_title": "Ringkasan jawapan Menteri Pendidikan Tinggi",
          "bullets": ["Kuota <b>500</b> untuk peringkat ini: <b>427</b> (2024), <b>471</b> (2025)",
                      "Mod penyelidikan + kursus diberi <b>kelonggaran</b> bagi sains sosial",
                      "Ruang dibuka lagi <b>sekiranya ada peruntukan</b>"],
          "credit": "Petikan ucapan & jawapan asal  ·  Dewan Rakyat"},
}
json.dump(ep, open(os.path.join(ROOT, "episode.json"), "w"), indent=1, ensure_ascii=False)
for s in segments:
    print(s["id"], s["src"], len(s["text"].split()), "words")
