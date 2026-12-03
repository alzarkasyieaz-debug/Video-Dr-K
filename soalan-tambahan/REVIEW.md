# REVIEW: Soalan Tambahan Parit (MyBrain) + Menteri Pendidikan Tinggi

## Creative calls
- Scope set by the person: only the Parit supplementary question and the minister's reply to it, **both in full** (4:05). This overrides the style's 60–90 s target. The opening pantun / main question (0:00–4:15) is not used.
- The broadcast cuts to Dewan Rakyat crest cards and split screens while each speaker begins. The original audio runs over a held frame of the same speaker (`freeze_at`), so no crest is shown and no words are lost.
- The minister moves across the frame, so his segments use a recentred crop and lower scales (1.06 wide / 1.2 medium / 1.3 close). This keeps him in frame and is also sharper on 720p.
- No WebGL grade (`"grade": null`). The Dewan Rakyat footage is well lit, and a 4-minute graded render would take about 1.5 h here.
- The minister's lower third uses the short name ("Dr. Zambry bin Abd Kadir"); the full nameplate text doesn't fit one Anton line. Both names need confirming.

## Measured vs. looked at
- `check`: 0 errors. Warnings kept: `outside_safe_zone` on band cards (the series' standard band at y 196/x 72; it appears here because a long film gets more samples) and `timeline_track_too_dense` (10 cards in the 145 s answer scene).
- Snapshots read at every card and at both held-frame seams. The minister stays in frame after the crop fix.
- Second large-v3 passes settled "sekitar pada tahun 2024… 427" and "Timbalan Menteri Pendidikan". "IPTS" and "mod kursus" (whisper: "khususnya") remain flagged.
- Audio: the source sits around −21 LUFS and the two microphones differ by ~5 dB, so the clips were cut with per-segment gain (YB +4 dB, minister +9 dB) through a limiter. The delivered file measures −15.7 LUFS integrated, −1.1 dBTP, no clipping (the first render was −21.5 LUFS and was redone). Measured, not heard.
- Delivered MP4: the delivery render (193 MB) re-encoded to H.264 CRF 21 (79 MB) so it fits in git; the audio stream is copied untouched.

## Weakest shot
720p source upscaled about 2.1× for the 3:4 plate: soft, especially the YB punch-ins (1.5–1.58). The held frames (13.6 s and 10 s) are static apart from the push. A source at 1080p or higher from the broadcaster would fix both.
