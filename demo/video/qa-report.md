# QA report

Inspected file: `demo/video/mizan-demo.mp4`

## Technical

| Check | Result |
| :--- | :--- |
| File exists | Yes |
| Duration | 90.000 s |
| Resolution | 1920x1080 |
| Frame rate | 30 fps, 2700 frames |
| Video codec | H.264 Baseline, yuv420p, `libopenh264` |
| Audio | AAC LC, stereo, 48 kHz |
| Decode | Full decode completed with no errors |
| Blank frames | None in 2-second samples across the film |
| Peak audio | max `-0.9 dB` |

`libx264` is unavailable in this FFmpeg build, so the delivery uses `libopenh264`.

## Playback inspection

Frames were inspected across the opening, architecture, CLI chapters, data-flow scene, Web UI, montage, and final reveal.

- Hook titles and Northstar amounts are readable.
- Architecture labels are readable; connector lines sit behind the cards.
- CLI scenes show real captured commands and results: 18 valid / 1 invalid, canonicalization 18/18, 6 confirmed matches, 10 evidence packets, `50.00` EGP difference.
- Results UI shows 6 confirmed matches and 10 engine-evaluated outcomes.
- Analytics shows 2 matching runs, 6 confirmed engine matches, 1 ambiguous candidate, 3 unmatched outcomes, 4 financial conditions, and 1 exception.
- Evidence packet footage cites `NS-REF-1004`, `400.00` EGP and `350.00` EGP.
- Final reveal shows MIZAN and the closing line.

## Limitations

- CLI scenes composite real captured terminal text into a branded terminal frame. They are not a camera recording of a physical monitor.
- The evidence-packet screenshot is letterboxed because the browser capture was smaller than 1920x1080.
- Matching inspection in the film scrolls through real outcome lines; the summary counts remain on the callout chips.
- This QA does not claim production readiness.
