**Launch:** [A Measurement Review of the Dual-Pole Flat Earth Model's Key Claims (HTML)](https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.html) · [PDF](https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf)

**Launch:** [Dual-Pole Model: Follow-up Claim Tests (HTML)](https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.html) · [PDF](https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.pdf)

# Papers

Two review papers. Each one tests claims made for the dual-pole map against measured data.

| Paper | Pages | Claims |
|---|---|---|
| `Dual_Pole_Claims_Review.pdf` / `.html` | 94 | 1. Satellites on a 90-minute circuit at one latitude, 62 miles up. 2. The Sun's declination changes 1° a day, then 2° to 5° a day; the crossings are on March 21 and September 21. 3. A compass works only level, would point at the feet on a ball, and points only north. 4. 1° N and 1° S are very far apart near the 180° line. 5. Northern and southern star trails converge and diverge as two separate rotations (with SDSS Stripe 82 drift scans). Amendments A1 to A8. |
| `Dual_Pole_Claims_Followup.pdf` / `.html` | 30 | 1. No star trails past 90° east or west. 2. No southern stars seen from Hawaii. 3. No flight crosses the Pacific north to south across the equator and the 180° line. 4. No north-to-south flight around both poles. 5. GPS does not line up in the south. |

## Test framework

Each claim is set out in the classical Popperian form:

1. **Hypotheses.** H₁: the dual-pole claim is true, in the claim's own terms. H₀: the dual-pole claim is false. H₁ is printed first and H₀ second.
2. **Conditions for falsifiability of H₀.** A numbered list of measurement results that would falsify H₀, that is, what the data would have to show for the claim to be true, each with its threshold.
3. **Test** and **Analysis of data.**
4. **Outcome.** "H₀ falsified" if the data show one of the conditions; "Failed to falsify H₀" if they do not, with the condition numbers checked. When the tests fail to falsify H₀, H₁ cannot be true.

Each sub-claim the presenter states has its own H₁ and H₀, in the sub-claim's own terms, and its own outcome, in the table at the end of each section.

## Links

Every mention of a page, tool, station, observatory, DORIS beacon, SDSS run or gallery footage card that exists in this repository is a link to its page and anchor, for example `pair-explorer/Pacific_Pair_Evidence_Explorer.html#station-KIRI`, `magnetic-globe/Magnetic_Field_Globe.html#obs-RES` or `gallery/Star_Trails_Before_After_Gallery.html#card-<id>`. Every quote from a stream links to its moment in the video.

## Folders

- `review/`: LaTeX source of the review: `Dual_Pole_Claims_Review.tex`, `sections/`, `figs/`, and the build scripts.
- `followup/`: LaTeX source of the follow-up, its analysis scripts in `followup/scripts/` and their derived data in `followup/data/` (raw inputs: release asset `followup-raw.tar.zst`, see [../data/README.md](../data/README.md)).
- `scripts/`: `tex2html.py` and `build_html.sh`, which write the HTML versions from the LaTeX.
- `katex/`: KaTeX 0.19.1 (MIT licence), used to render the equations in the HTML versions.

## Build

PDF (XeLaTeX with the STIX Two and TeX Gyre Heros fonts):

```
cd papers/review && SKIP_PREP=1 ./build.sh
cd papers/followup && SKIP_PREP=1 ./build.sh
```

`build.sh` runs three checks before XeLaTeX and stops on a failure:

- `check_quotes.py`: every quote from a stream speaker carries a timestamp link. In the follow-up, each link must match the caption cue where the quoted words start (caption files in `sources/transcripts/`).
- `check_links.py`: every link to a page or anchor of this repository points at a file and an id that exist.
- `prep_figs.py` (skipped with `SKIP_PREP=1`): copies and crops the figures from the working tree. The prepared figures are already in `figs/`.

HTML (pandoc 3 and node):

```
papers/scripts/build_html.sh
```

## Sources

The references of each paper list every data set, paper, web page and video with APA citations. Primary sources are in [../sources/](../sources/), data in [../data/](../data/), and the two apps in [../apps/](../apps/).

## How to cite

- Aether Cosmology Research Group. (2026). *A measurement review of the dual-pole flat Earth model's key claims* [Review]. https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf
- Aether Cosmology Research Group. (2026). *Dual-pole model: Follow-up claim tests* [Review]. https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.pdf
