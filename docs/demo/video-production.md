# Video production

The product film is [`demo/video/mizan-demo.mp4`](../../demo/video/mizan-demo.mp4).

## What the film shows

The film uses the real Northstar demonstration:

- synthetic orders, payments, and settlement lines
- real CLI output from `mizan ingest`, `canonicalize`, `matching`, `evidence`, and `analyze`
- real Web UI screens for Overview, Results, evidence packets, Exceptions, and Analytics
- the same persisted run used by the CLI and UI

Displayed counts from that run:

| Measure | Value |
| :--- | :--- |
| Valid / invalid ingestion records | 18 / 1 |
| Canonical records | 18 |
| Confirmed matches | 6 |
| Ambiguous candidates | 1 |
| Unmatched records | 3 |
| Engine-evaluated outcomes | 10 |
| Evidence packets | 10 |
| Amount difference | `50.00` EGP |

## Tools

- Python, Pillow, and NumPy for scene composition
- FFmpeg `libopenh264` and AAC for the MP4
- Real captures under `demo/capture/`

Remotion and external AI video services were not used.

## Reproduce

1. Run the demonstration in [README.md](./README.md) if new captures are required.
2. Render:

```bash
python3 demo/video/render.py
```

3. Verify:

```bash
ffprobe -hide_banner demo/video/mizan-demo.mp4
```

Expected: 90 seconds, 1920x1080, 30 fps, H.264, AAC audio.

## Audio license

The soundtrack is original synthesized audio created by `demo/video/render.py`. No commercial music track is included.

## Source files

See [`demo/video/README.md`](../../demo/video/README.md) for the storyboard, shot list, style guide, audio timeline, and QA report.
