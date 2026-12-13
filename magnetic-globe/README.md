**Launch:** [Magnetic Field Globe](https://alanspaceaudits.github.io/dual-pole/magnetic-globe/Magnetic_Field_Globe.html)  

# Magnetic field globe

An interactive globe of the measured magnetic field at 22 INTERMAGNET observatories (one day of one-minute X, Y, Z values each), with the IGRF-14 model field lines and conjugate points, and the same needles drawn on the presenter's sheet. A check panel sets the measured dip against IGRF-14 and the dipole formula. `#obs-RES` (any IAGA code) scrolls to that observatory's row and turns the globe to it.

## How it was built

`scripts/01_model_data.py` (IGRF-14 values and field lines), `02_sheet_data.py` (presenter's sheet positions), `04_sources.py` (source pages and screenshots in `data/src_img/`), `03_build_page.py` with `page_extra.py` and `globe.js` (the page). `magnetic_field_globe_data.json` is the data download offered in the page.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `data/`: model, sheet and source records; `data/raw/`: raw observatory files; `data/src_img/`: screenshots of the cited source pages.

## Data sources

- INTERMAGNET. (2026). *One-minute geomagnetic data, 22 observatories* [Data set], via the British Geological Survey GIN web service. https://imag-data.bgs.ac.uk/GIN_V1/
- IAGA Division V, Working Group V-MOD. (2024). *IGRF-14 Schmidt semi-normalised spherical harmonic coefficients, degree 1 to 13* [Data file igrf14coeffs.txt]. Retrieved 13 December 2026, from https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt
- INTERMAGNET. (2026). *Technical reference manual* (Version 6.0.0), Appendix: Data formats, IAGA-2002. https://tech-man.intermagnet.org/stable/appendices/dataformats.html
- Natural Earth. (n.d.). *Land, 1:110m physical vectors* [Data set]. Retrieved 13 December 2026, from https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/

The page's own Sources section gives the full list.

## Credits

Observatory data: INTERMAGNET and the operating institutes named in the page. Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/magnetic-globe/Magnetic_Field_Globe.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/magnetic-globe

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
