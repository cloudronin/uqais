# Steps 4 to 7: results

Written by `run.py`. Coverage target 90% at 95% confidence, 29 bound cases a route. "Full calc" is the share of cases sent to the full calculation (the cost). "Over tol, accepted" counts cases the surrogate kept whose true error is over the tolerance. The audit pool is fresh cases the method never saw.

## airfoil (tolerance 0.1, abs error)

Router may read: alpha (input, cuts -4, 8, 10); Re (input, cuts 200000, 500000, 3e+06).
Router may not read: Ncrit / transition: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on alpha, Re | 335 | 0.0518 | accepted | 94% | 0.0518 + solver error (not declared) |

Step 5 sent 2 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 1 | 45% | 1 of 350 | 43% | 2 of 1000 | 95% |
| one_entry | 1 | 45% | 1 of 350 | 43% | 2 of 1000 | 94% |
| cart | 3 | 40% | 0 of 350 | 38% | 0 of 1000 | 98%, 97%, 92% |

Oracle (accept every audit case under tolerance, nothing else): 26% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on alpha, Re | 35 |  | unbounded (35 bound cases support 90% coverage at 97.5% confidence) | n/a |  |

Step 5 sent 2 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 35 | 100% | 0 of 1000 | none |
| one_entry | 1 | 54% | 1 of 35 | 43% | 2 of 1000 | 99% |
| cart | 1 | 60% | 0 of 35 | 45% | 0 of 1000 | 98% |

Oracle (accept every audit case under tolerance, nothing else): 26% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 128 of 500 | 100% | 0.1% | 1 of 128 |
| one_entry | 481 of 500 | 43% | 0.2% | 3 of 481 |
| cart | 80 of 500 | 100% | 0.0% | 2 of 80 |

## pipe-wall-known (tolerance 0.15, rel error)

Router may read: Re (input, cuts 200, 2300, 10000, 50000); Pr (input, cuts 0.7, 7); wall_condition (guard, held uniform_heat_flux).
Router may not read: entry_length: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re 2300 to 10000, Pr 0.7 to 7, wall_condition not at held; or Re 10000 to 50000, Pr 0.7 to 7, wall_condition any, inside the table's range | 164 | 0.118 | accepted | 99% | 0.118 |
| Re -inf to 2300, Pr 0.7 to inf, wall_condition at held, inside the table's range | 90 | 0.118 | accepted | 98% | 0.118 |
| Re -inf to 2300, Pr 0.7 to inf, wall_condition at held, outside the table's range | 72 | 0.371 | bound over tolerance | n/a |  |
| Re 2300 to 10000, Pr 0.7 to inf, wall_condition at held, inside the table's range | 46 |  | unbounded (46 bound cases support 89% coverage at 99.5% confidence) | n/a |  |
| Re 2300 to 10000, Pr 0.7 to inf, wall_condition at held, outside the table's range | 24 |  | unbounded (24 bound cases support 80% coverage at 99.5% confidence) | n/a |  |

Step 5 sent 4 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 2 | 61% | 2 of 350 | 57% | 23 of 3000 | 98%, 96% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 1 | 67% | 0 of 350 | 67% | 0 of 3000 | 94% |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on Re, Pr | 38 | 0.371 | bound over tolerance | n/a |  |
| Re -inf to 2300, Pr 7 to inf, wall_condition at held; or Re 2300 to 50000, Pr 0.7 to inf, wall_condition any, outside the table's range | 12 |  | unbounded (12 bound cases support 69% coverage at 98.75% confidence) | n/a |  |

Step 5 sent 4 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| one_entry | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 0 of 500 | 100% | 0.0% | 0 of 0 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 4 of 500 | 100% | 0.0% | 0 of 4 |

## pipe-wall-unknown (tolerance 0.15, rel error)

Router may read: Re (input, cuts 200, 2300, 10000, 50000); Pr (input, cuts 0.7, 7).
Router may not read: wall_condition: not known at use: no route can split on it; entry_length: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re 10000 to 50000, Pr 0.7 to 7, inside the table's range | 109 | 0.0172 | accepted | 100% | 0.0172 |
| Re 2300 to 10000, Pr 0.7 to inf, inside the table's range | 101 | 0.283 | bound over tolerance | n/a |  |
| Re -inf to 200, Pr 0.7 to inf; or Re 200 to 2300, Pr 7 to inf, outside the table's range | 72 | 0.371 | bound over tolerance | n/a |  |
| Re 2300 to 10000, Pr 0.7 to inf, outside the table's range | 24 |  | unbounded (24 bound cases support 81% coverage at 99.375% confidence) | n/a |  |

Step 5 sent 4 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 1 | 83% | 0 of 350 | 81% | 0 of 3000 | 99% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 1 | 67% | 0 of 350 | 67% | 0 of 3000 | 94% |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on Re, Pr | 38 | 0.371 | bound over tolerance | n/a |  |
| Re -inf to 2300, Pr 7 to inf; or Re 2300 to 50000, Pr 0.7 to inf, outside the table's range | 12 |  | unbounded (12 bound cases support 69% coverage at 98.75% confidence) | n/a |  |

Step 5 sent 3 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| one_entry | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 0 of 500 | 100% | 0.0% | 0 of 0 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 4 of 500 | 100% | 0.0% | 0 of 4 |

## sphere-fluid-known (tolerance 0.1, rel error)

Router may read: D (input, cuts 0.01, 0.1); U (input, cuts 1, 25); nu (guard, held 1.516e-05); Re (group, cuts 660, 1000, 165000, 200000, 500000).
Router may not read: roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| D 0.01 to 0.1, U 1 to 25, nu at held, Re 660 to 165000; or D 0.01 to 0.1, U 25 to inf, nu at held, Re 1000 to 165000, inside the table's range | 200 | 0.000633 | accepted | 95% | 0.000633 |
| D 0.1 to inf, U 1 to 25, nu at held, Re 1000 to 200000, outside the table's range | 145 | 0.0259 | accepted | 88% | 0.0259 |
| D 0.01 to 0.1, U 1 to 25, nu at held, Re 660 to 165000; or D 0.01 to 0.1, U 25 to inf, nu at held, Re 1000 to 165000, outside the table's range | 19 |  | unbounded (19 bound cases support 78% coverage at 99.1667% confidence) | n/a |  |

Step 5 sent 8 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 2 | 49% | 0 of 350 | 44% | 0 of 3000 | 93%, 93% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on D, U | 37 | 3.39 | bound over tolerance | n/a |  |
| D 0.01 to 0.1, U 1 to inf, nu at held, Re 1000 to 165000; or D 0.1 to inf, U 1 to 25, nu at held, Re 1000 to 165000, outside the table's range | 15 |  | unbounded (15 bound cases support 75% coverage at 98.75% confidence) | n/a |  |

Step 5 sent 5 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| one_entry | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 0 of 500 | 100% | 0.0% | 0 of 0 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 0 of 500 | 100% | 0.0% | 0 of 0 |

## sphere-fluid-unknown (tolerance 0.1, rel error)

Router may read: D (input, cuts 0.01, 0.1); U (input, cuts 1, 25).
Router may not read: nu: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); Re: group needs nu, not known at use.

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on D, U | 394 | 0.835 | bound over tolerance | n/a |  |
| D 0.01 to 0.1, U 25 to inf, outside the table's range | 19 |  | unbounded (19 bound cases support 82% coverage at 97.5% confidence) | n/a |  |

Step 5 sent 3 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| the one-entry table: inside the training box on D, U | 37 | 3.39 | bound over tolerance | n/a |  |
| D 0.01 to 0.1, U 25 to inf, outside the table's range | 2 |  | unbounded (2 bound cases support 16% coverage at 97.5% confidence) | n/a |  |

Step 5 sent 3 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| one_entry | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 0 of 500 | 100% | 0.0% | 0 of 0 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 0 of 500 | 100% | 0.0% | 0 of 0 |

