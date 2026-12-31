# MIZAN product film

Primary deliverable: [`mizan-demo.mp4`](./mizan-demo.mp4)

This is a 90-second product film of the real MIZAN application. CLI values and Web UI screens come from the isolated Northstar demonstration. Motion graphics explain the same architecture and results. They do not invent matching outcomes.

## Reproduce the render

```bash
python3 demo/video/render.py
```

Requirements: Python 3, Pillow, NumPy, and FFmpeg with `libopenh264` and AAC. The renderer writes `demo/video/mizan-demo.mp4`. Intermediate audio is regenerated under `demo/video/work/` and is not part of the delivery.

## Source

| Item | Location |
| :--- | :--- |
| Renderer | `demo/video/render.py` |
| Brand fonts | `demo/video/fonts/` |
| Real CLI captures | `demo/capture/cli/` |
| Real UI captures | `demo/capture/ui/` |
| Stored identifiers | `demo/capture/results.json` |
| Final MP4 | `demo/video/mizan-demo.mp4` |

## Production notes

- [Storyboard](./storyboard.md)
- [Shot list](./shot-list.md)
- [Style guide](./style-guide.md)
- [Audio timeline](./audio-timeline.md)
- [AI and 3D notes](./ai-and-3d-notes.md)
- [QA report](./qa-report.md)
- [Video production guide](../../docs/demo/video-production.md)
