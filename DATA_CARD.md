# Data card — LoadLens Pro

Two real, heterogeneous public research series. Neither is a grid forecast or a representative cross-household sample. No private meter data or other identities have been added.

## Source A: Belgium appliance load

Candanedo, L. (2017). *Appliances Energy Prediction* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5VC8G

- Official page: https://archive.ics.uci.edu/dataset/374/appliances-energy-prediction
- Original license: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
- Pinned official download: https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip
- Original ZIP SHA-256: `2fccf354445d886e7917620b0195db1f3e3e34d5a067a93b844694a4c561255a`.
- 19,735 ten-minute appliance energy Wh observations, Jan 11–May 27, 2016. Six valid completed readings sum to hourly Wh. 3,290 clock hours, 3,289 valid (one partial final hour), no invalid raw readings. Exclude all other original columns.
- Derivative `data/appliance_be.csv.gz` SHA-256: `cb91d43c853a7fe0df4fe82fb9f00bfbb2fb20bdbf5cfc3a1174a1ced464af26`.
- Previously examined by original LoadLens v1; Pro evaluation is **retrospective**, not independent fresh confirmation.

## Source B: France whole-home active load

Hebrail, G. & Berard, A. (2006). *Individual Household Electric Power Consumption* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C58K54

- Official page: https://archive.ics.uci.edu/dataset/235/individual%2Bhousehold%2Belectric%2Bpower%2Bconsumption
- Original license: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
- Pinned official archive: https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip
- Original ZIP SHA-256: `9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff`; member household_power_consumption.txt, 132,960,755 bytes.
- 2,075,259 minute measurements, Dec 16, 2006–Nov 26, 2010, one house in Sceaux, France. Global_active_power is mean active power in kW for a minute, so energy increment = kW × 1000 / 60 Wh. Sum 60 valid minute increments (equivalently mean kW × 1000 Wh when every minute is observed). Do not combine submetering labels, divide/multiply units twice or mistake whole-home energy for appliance-only energy.
- 25,979 invalid/missing readings; 34,589 clock slots, 34,085 valid complete hours, 504 incomplete/invalid/partial hours. Timezone-naive original timestamps. Incomplete hours remain missing; no interpolation, future imputation or clock compaction.
- Derivative `data/whole_home_fr.csv.gz` SHA-256: `b64bd78d8d2a80c3fc2f3e302d8cb2507382a21827cbe40e4eaa8d7c7b08b2ec`.

## Changes, use and limitations

Each derivative is a two-column time/Wh hourly CSV compressed with gzip. Original raw archives are not included. Both derivative data releases remain under original CC BY 4.0 licenses with explicit attribution; no affiliation or endorsement is implied. `data/provenance.json` records source hashes and counts. This project does not select any blanket software license.

Differences in periods, geography, devices, scope and load scales mean results cannot be pooled or transferred directly. Forecasting assumes immediately available past hourly meter values; timestamp labels lack timezone/DST metadata and are preserved as provided. Only strict complete hourly labels are evaluated, which may select more reliable periods; missing-label counts are reported, not filled. Forecasts may be generated for missing targets but cannot be scored without truth. Model training and thresholding are separate per series. Public energy series may still reveal behavior patterns: avoid attaching identities, raw private readings or unauthorized new meter access.

No evidence of current operational deployment, energy savings, tariff optimization, household generalization, billing accuracy or grid-scale reliability. Fault/drift challenge data are synthetic perturbations of observed public series and do not measure actual sensor failure prevalence.
