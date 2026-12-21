# Hand fixes on the runs' REMIT

Owner's call, Dec 21, 2026: fix by hand what the agent gets wrong, so steps 4 to 7 can run; the raw REMIT in remit/ is unchanged. Each fix names its source. The count is the human-effort number.

| Run | Example | Fixes | Fixed REMIT check | Started from |
|---|---|---|---|---|
| P5H-1 | pipe | 0 | pass | fixes/P5H-1.raw.json |
| P5H-2 | pipe | 0 | pass | fixes/P5H-2.raw.json |
| P5H-3 | pipe | 0 | pass | fixes/P5H-3.raw.json |
| P5H-4 | pipe | 0 | pass | fixes/P5H-4.raw.json |
| P5H-5 | pipe | 1 | pass | fixes/P5H-5.raw.json |

| Example | Runs | Fixes, total | Fixes per run (median) | Runs needing none |
|---|---|---|---|---|
| pipe | 5 | 1 | 0 | 4 |

## Every fix

| Run | Field | Op | Agent value | Fixed value | Source | Why |
|---|---|---|---|---|---|---|
| P5H-5 | `missing/variables[name=wall_bc]/held/value` | set | "uniform heat flux" | "uniform_heat_flux" | case data: column wall holds 'uniform_heat_flux' or 'uniform_wall_temperature' (steps4to7/cases/pipe.csv) | Spelled with spaces; the column spells it with underscores, so no case matched. |
