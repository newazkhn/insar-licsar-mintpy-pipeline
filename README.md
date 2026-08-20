\# Automated LiCSAR to MintPy InSAR Pipeline



Open, reproducible pipeline that downloads Sentinel 1 LiCSAR interferograms from

the JASMIN archive, processes them into ground movement time series with MintPy,

applies an optional ERA5 tropospheric correction, and computes standardised

quality metrics. Includes the GNSS validation script and the figure scripts used

in the accompanying paper.



\## Main scripts

\- licsar\_pipeline.py : download from JASMIN and run the MintPy processing

\- load\_licsar.py, make\_incangle.py, check\_empty.py, patch\_timefunc.py : pipeline helpers

\- extract\_metrics.py, save\_outputs.py : quality metrics and outputs

\- validate\_gnss.py : GNSS validation against Nevada Geodetic Laboratory velocities

\- make\_fig1.py to make\_fig7.py : figure generation

\- smallbaselineApp.cfg : MintPy configuration



\## Data sources

Sentinel 1 LiCSAR products (COMET LiCS portal), ERA5 (Copernicus Climate Data

Store), and GNSS velocities (Nevada Geodetic Laboratory). No data is stored in

this repository.



\## Requirements

Python with MintPy, matplotlib, numpy, requests, beautifulsoup4, tqdm.

