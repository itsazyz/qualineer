# Changelog

## 1.1.0 (December 2026)

Fixes for the defects found by black-box verification of version 1.0.0 (see the project report, Appendix B).
Regression tests: `python backend/tests/test_v110_fixes.py`.

- **D1 (high)** A single column of numbers written with an unquoted decimal comma (`9,96`) was split into two
  columns and read silently as wrong numbers. It is now read as one column of decimals, with a warning. One column
  of numbers with thousands separators (`1,200`) is read as thousands; a file that could be either is flagged.
- **D3** Fleet MTBF and MTTR are total operating time and total repair time divided by total failures (not averages
  of machine values). Fleet availability, performance and quality are time-weighted, so A × P × Q equals the OEE.
- **D4** Histogram, process capability and the one-sample t-test name the rows of values outside the Tukey fences.
- **D6** Values below 1e-4 keep six significant figures instead of being rounded to 0 (p-values, sums of squares).
- **D7** Generated text never shows an empty PPM value or `1e+07`; p-values are written as `= 0.012` or `< 0.001`.
- **D8** A mostly numeric column with one text cell is no longer reported as "text only"; the bad cell is named.
- **D9** The AOQL is the exact maximum of the AOQ curve, and the incoming quality at which it occurs is reported.
- **D2** The upload limit is stated as 3 MB, the real limit (the file travels base64-encoded inside a request
  capped at 4.5 MB), with a clear message.
- **D5** matplotlib is imported only when charts are exported, which shortens the cold start.

## 1.0.0 (November 2026)

First release, deployed at qualineer54.vercel.app. Source recovered on 11 December 2026 from the Vercel deployment
`dpl_86GCgz3p7TkweXjo6KuskqPwGWMm`; every file matched its SHA-1 in the deployment.
