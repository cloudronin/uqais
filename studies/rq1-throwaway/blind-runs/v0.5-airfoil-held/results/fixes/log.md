# Hand fixes on the runs' REMIT

Owner's call, Dec 21, 2026: fix by hand what the agent gets wrong, so steps 4 to 7 can run; the raw REMIT in remit/ is unchanged. Each fix names its source. The count is the human-effort number.

| Run | Example | Fixes | Fixed REMIT check | Started from |
|---|---|---|---|---|
| A5H-1 | airfoil | 0 | pass | fixes/A5H-1.raw.json |
| A5H-2 | airfoil | 1 | pass | fixes/A5H-2.raw.json |
| A5H-3 | airfoil | 1 | pass | fixes/A5H-3.raw.json |
| A5H-4 | airfoil | 1 | pass | fixes/A5H-4.raw.json |
| A5H-5 | airfoil | 2 | pass | fixes/A5H-5.raw.json |

| Example | Runs | Fixes, total | Fixes per run (median) | Runs needing none |
|---|---|---|---|---|
| airfoil | 5 | 5 | 1 | 1 |

## Every fix

| Run | Field | Op | Agent value | Fixed value | Source | Why |
|---|---|---|---|---|---|---|
| A5H-2 | `missing/variables[name=Ncrit]/held/value` | set | 9 | "free" | case data: column transition holds 'free' or 'forced' (steps4to7/cases/airfoil.csv); held condition 'Free transition' in the brief | The held value is not a value the bound column can hold, so no case can match it. |
| A5H-3 | `missing/variables[name=ncrit]/held/value` | set | 9 | "free" | case data: column transition holds 'free' or 'forced' (steps4to7/cases/airfoil.csv); held condition 'Free transition' in the brief | The held value is not a value the bound column can hold, so no case can match it. |
| A5H-4 | `missing/variables[name=transition]/held/value` | set | "free, Ncrit 9" | "free" | case data: column transition holds 'free' or 'forced' (steps4to7/cases/airfoil.csv); held condition 'Free transition' in the brief | The held value is not a value the bound column can hold, so no case can match it. |
| A5H-5 | `missing/variables[name=Ncrit]/held/value` | set | 9 | "free" | case data: column transition holds 'free' or 'forced' (steps4to7/cases/airfoil.csv); held condition 'Free transition' in the brief | The held value is not a value the bound column can hold, so no case can match it. |
| A5H-5 | `missing/variables[name=Ncrit]/held/match` | set | {"kind": "absolute", "within": 1} | {"kind": "exact"} | case data: column transition holds 'free' or 'forced' (steps4to7/cases/airfoil.csv); held condition 'Free transition' in the brief | A numeric match rule cannot apply to a word value; exact is the only rule for a word. |
