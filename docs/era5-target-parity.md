# ERA5-Land target equivalence — diagnostic only

Earlier historical work requested coordinates 3.8801,-77.0312 via CDS time-series; the later forecast request is 3.9015815,-77.03824. Both round to candidate 3.9,-77.0 on the documented 0.1° grid. This is a candidate, not proof of original target cell.

Official Copernicus ARCO guide https://confluence.ecmwf.int/pages/viewpage.action?pageId=737567208 documents deaccumulated total precipitation in meters, nearest 0.1° grid, geo-chunked point access using CDS API key. The diagnostic requests only the candidate point, the historical A calendar 2024-06-11 to 2025-06-11, and compares 4,197 sums and labels against frozen release/development_A.csv. Two explicit hourly interval conventions tested; no grid search, C/D or live labels. Tolerance 0.01 mm and exact labels. A unique match is only a candidate pending review of original spatial/temporal source contract and rights.

If anonymous metadata access fails, configure a free Copernicus CDS account, accept the dataset license and add the API key as repository Actions secret CDS_API_KEY; never paste key in chat, commit it, or print it. No paid service. If exact agreement is impossible, document BLOCKED_SOURCE_CONTRACT; do not substitute another proxy.
