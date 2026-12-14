# Data provenance and quality checks

This private project uses the twelve original monthly CSVs and `IEC61853_1-2.xlsx` supplied for the course. The SHA-256 manifest records exactly which versions were used. Run `python verify_inputs.py` from the project directory to check them. The file names contain no module serial number. We assume the supplied laboratory workbook belongs with this series as specified in the workflow.

## Sources

SUPSI PVLab, [IEA PVPS Task 13 module validation dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/), hosted by Sandia National Laboratories, PV Performance Modeling Collaborative, accessed 14 December 2026. The catalog describes the characterization workbook and the five-minute outdoor data associated with Annex 1 of *Climatic Rating of Photovoltaic Modules*. The catalog marks September 2018 as updated on 12 July 2021.

Use the catalog links below if reconstructing the inputs without the private archive. These are the download routes listed by Sandia with the temporary timestamp query omitted. The analysis uses the supplied copies. Current server responses were not compared byte for byte with those copies. Use the main catalog if a direct link changes. Put the files in `data/raw/` with the names shown.

| Supplied file | Role | Catalog link |
|---|---|---|
| IEC61853_1-2.xlsx | Characterization | [Workbook](https://pvpmc.sandia.gov/download/3973/) |
| 2018_07.csv | Training | [July 2018](https://pvpmc.sandia.gov/download/3976/) |
| 2018_08.csv | Validation | [August 2018](https://pvpmc.sandia.gov/download/3978/) |
| 2018_09.csv | Exploration | [September 2018](https://pvpmc.sandia.gov/download/3980/) |
| 2018_10.csv | Training | [October 2018](https://pvpmc.sandia.gov/download/3983/) |
| 2018_11.csv | Exploration | [November 2018](https://pvpmc.sandia.gov/download/4014/) |
| 2018_12.csv | Exploration | [December 2018](https://pvpmc.sandia.gov/download/4018/) |
| 2019_01.csv | Training | [January 2019](https://pvpmc.sandia.gov/download/4022/) |
| 2019_02.csv | Validation | [February 2019](https://pvpmc.sandia.gov/download/4025/) |
| 2019_03.csv | Exploration | [March 2019](https://pvpmc.sandia.gov/download/4029/) |
| 2019_04.csv | Training | [April 2019](https://pvpmc.sandia.gov/download/4033/) |
| 2019_05.csv | Validation | [May 2019](https://pvpmc.sandia.gov/download/4037/) |
| 2019_06.csv | Exploration | [June 2019](https://pvpmc.sandia.gov/download/4039/) |

**Reuse.** The catalog does not identify a separate redistribution license in its dataset description. Credit SUPSI PVLab, IEA PVPS Task 13 and Sandia PVPMC. Verify terms with the provider before redistributing measurements or the embedded records in the demo publicly.

**Method.** The course project workflow supplied by the team defines the three model equations in section 2.2, the parameter units in section 2.1, the fitting and validation plan in phases 1–4, and the demonstration exercises in section 6. The lab values benchmark the identified field model.

## Signal dictionary

Each observation contains scalar readings. Source timestamps retain the supplied clock without a time-zone assumption. Parse dates as day.month.year and time as hour, minute and second. The source CSV delimiter is a semicolon. Generated tables use commas.

| Column | Meaning | Unit |
|---|---|---|
| Pm | Maximum DC power from an I–V curve | W |
| Voc | Open-circuit voltage | V |
| Isc | Short-circuit current | A |
| Tbom | Back-surface module temperature | °C |
| Gpoa | In-plane irradiance | W/m² |
| AIR_TEMP | Ambient air temperature | °C |
| WIND_SPEED | Local wind speed | m/s |
| Gglob_hor, Gdiff_hor | Global and diffuse horizontal irradiance, retained for context | W/m² |
| RH_AIR | Relative humidity, retained for context | % |

## Eligibility

All 36,449 timestamps were unique, ordered, in the expected file month and aligned to the five-minute grid. The records contain gaps. The pipeline neither interpolates gaps nor invents nighttime zeros. Apply one exclusion per row in this order.

| Status | Rule | Rows |
|---|---|---:|
| missing | Nonfinite Pm, Tbom, Gpoa, AIR_TEMP or WIND_SPEED | 2,826 |
| daylight | Gpoa ≤ 100 W/m², Pm ≤ 0 W or wind < 0 m/s | 5,083 |
| electrical | Pm > Voc × Isc where both checks are available | 6 |
| valid | All applicable checks passed | 28,534 |

This common mask allows like-for-like evaluation. It omits times with a missing back-surface reading even for models that could run without it. The model predicts instantaneous power at the recorded conditions. Gaps and the daylight mask prevent direct full-year energy estimates from these scores.

## IEC workbook coordinates

The worksheet is `61853-1 & 2`. Cell coordinates refer to the unmodified workbook. Grid blanks stay blank.

| Cells | Quantity | Interpretation |
|---|---|---|
| A8 through E15 | Pmax grid | Irradiance rows and 15, 25, 50 and 75 °C columns |
| A10, C8 and C10 | Standard reference | 1,000 W/m², 25 °C and 285.685917 W |
| K9 | Relative temperature coefficient | −0.405 %/°C becomes −0.00405 per °C |
| U9 | Baseline heat loss | 29.84 W/(m² K) |
| V9 | Wind coefficient | 3.44 W s/(m³ K) |

The laboratory baseline applies those four values to the workflow equations. It does not interpolate the entire IEC matrix. See `results/tables/IEC_power_grid.csv` for the separate grid export.
