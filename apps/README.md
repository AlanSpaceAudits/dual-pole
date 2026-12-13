# Apps

Two programs made the measurements in this repository. Each one has its own public repository. This folder holds both as git submodules, so a clone of this repository can fetch the exact source.

```
git clone --recurse-submodules https://github.com/AlanSpaceAudits/dual-pole
# or, in an existing clone:
git submodule update --init
```

| App | Source | Download | Submodule | Pinned commit |
|---|---|---|---|---|
| Star Trails | https://github.com/AlanSpaceAudits/star-trails | [Releases](https://github.com/AlanSpaceAudits/star-trails/releases) (v0.2.7) | [`apps/star-trails`](star-trails) | `74fd680` (v0.2.7 and later commits) |
| Doppler Kit | https://github.com/AlanSpaceAudits/doppler-kit | [Releases](https://github.com/AlanSpaceAudits/doppler-kit/releases) (v0.2.1) | [`apps/doppler-kit`](doppler-kit) | `35a7e06` (v0.2.1 and later commits) |

## Star Trails

Star Trails measures star-trail footage from a camera fixed to the ground. It finds the stars, fits the lens and the pole from the motion of the stars alone, lays the same pixels out again in a 360 frame and in a declination layout, and measures the tilt of every trail. Two simulated skies with a known answer (a fixed sky and a drifting sky) go through the same steps. From the pole alone it also measures the latitude of the camera.

It reads fisheye or fulldome video (a folder of frames or a video file), 360 equirectangular video or photos, and one stacked trail photo. It runs on Windows, Linux and macOS, as a window or from the terminal.

Used by:
- [Star Trails before-and-after gallery](https://alanspaceaudits.github.io/dual-pole/gallery/Star_Trails_Before_After_Gallery.html): every footage card.
- Review, claim 5 (star trails), and follow-up, claims 1 and 2: [papers/](../papers/).

Download and run: get the program for your system from the [latest release](https://github.com/AlanSpaceAudits/star-trails/releases/latest), start it, drop footage on the window and press Run. From the terminal:

```
star-trails analyze my_frames/ --out results/
```

Build from source (Rust):

```
cd apps/star-trails
cargo build --release
```

## Doppler Kit

Doppler Kit measures the speed and the closest distance of a passing source from a recording, with the received frequency shift only. No station position, no orbit and no map are needed. It also reads satellite laser ranging files, where the distances themselves are measured.

It reads a radio IQ recording, the audio output of a receiver, a plain sound recording of a passing source, and a laser-ranging file or an EDC page. From one recording it gives the speed along the path, the closest distance, the time of closest approach, the transmitted frequency, whether the path was straight, and plots of the waterfall and the S-curve.

Used by:
- Review, claim 1 (GPS Doppler, range change, S-curve, waterfall) and amendments A7 and A8 (laser ranging): [papers/](../papers/).
- [Pacific pair explorer](https://alanspaceaudits.github.io/dual-pole/pair-explorer/Pacific_Pair_Evidence_Explorer.html): Doppler Kit values for single passes.

Download and run: get the program for your system from the [Releases page](https://github.com/AlanSpaceAudits/doppler-kit/releases). On Linux and macOS, make the file executable first (`chmod +x doppler-kit-*`).

Build from source (Rust):

```
cd apps/doppler-kit
cargo build --release
```

## Versions used for the analyses

The submodules point at the commits used for the analyses:

- Star Trails `74fd680`: v0.2.7 with declination labels on the layouts, the off-screen sky-sphere render, and the hemisphere-split test.
- Doppler Kit `35a7e06`: v0.2.1 with RINEX input, click-to-isolate on the waterfall, and the Range change tab.

Release builds on the Releases pages may be older than these commits. Build from source for the exact versions.
