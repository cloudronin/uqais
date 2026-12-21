# Steps 4 to 7: results

Written by `run.py`. Coverage target 90% at 95% confidence, 29 bound cases a route. "Full calc" is the share of cases sent to the full calculation (the cost). "Over tol, accepted" counts cases the surrogate kept whose true error is over the tolerance. The audit pool is fresh cases the method never saw.

## airfoil (tolerance 0.1, abs error)

Router may read: alpha (input, cuts -4, 8, 10); Re (input, cuts 200000, 500000, 3e+06).
Router may not read: Ncrit / transition: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| alpha -4 to 8, Re 500000 to 3e+06 | 186 | 0.0383 | accepted | 93% | 0.0383 + solver error (not declared) |
| alpha -4 to 8, Re 200000 to 500000 | 98 | 0.0835 | accepted | 96% | 0.0835 + solver error (not declared) |
| alpha 8 to 10, Re 200000 to 3e+06 | 51 | 0.0212 | accepted | 97% | 0.0212 + solver error (not declared) |

Step 5 sent 2 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 3 | 45% | 1 of 350 | 43% | 2 of 1000 | 96%, 95%, 93% |
| one_entry | 1 | 45% | 1 of 350 | 43% | 2 of 1000 | 94% |
| cart | 3 | 40% | 0 of 350 | 38% | 0 of 1000 | 98%, 97%, 92% |

Oracle (accept every audit case under tolerance, nothing else): 26% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| alpha -4 to 10, Re 200000 to 3e+06 | 35 | 0.0902 | accepted | 94% | 0.0902 + solver error (not declared) |

Step 5 sent 2 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 1 | 54% | 1 of 35 | 43% | 2 of 1000 | 99% |
| one_entry | 1 | 54% | 1 of 35 | 43% | 2 of 1000 | 99% |
| cart | 1 | 60% | 0 of 35 | 45% | 0 of 1000 | 98% |

Oracle (accept every audit case under tolerance, nothing else): 26% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 434 of 500 | 43% | 0.2% | 4 of 434 |
| one_entry | 481 of 500 | 43% | 0.2% | 3 of 481 |
| cart | 80 of 500 | 100% | 0.0% | 2 of 80 |

## pipe-wall-known (tolerance 0.15, rel error)

Router may read: Re (input, cuts 200, 2300, 10000, 50000); Pr (input, cuts 0.7, 7); wall_condition (guard, held uniform_heat_flux).
Router may not read: entry_length: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re -inf to 200, Pr 0.7 to inf, wall_condition at held; or Re 200 to 2300, Pr 0.7 to 7, wall_condition at held | 115 | 0.115 | accepted | 95% | 0.115 |
| Re 2300 to 10000, Pr 0.7 to inf, wall_condition at held | 70 | 0.164 | bound over tolerance | n/a |  |
| Re 10000 to 50000, Pr 0.7 to 7, wall_condition at held | 64 | 0.0172 | accepted | 100% | 0.0172 |
| Re 2300 to 10000, Pr 0.7 to 7, wall_condition not at held | 55 | 0.371 | bound over tolerance | n/a |  |
| Re 200 to 2300, Pr 7 to inf, wall_condition at held | 47 | 0.371 | bound over tolerance | n/a |  |
| Re 10000 to 50000, Pr 0.7 to 7, wall_condition not at held | 45 | 0.0177 | accepted | 100% | 0.0177 |

Step 5 sent 4 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 3 | 64% | 3 of 350 | 62% | 20 of 3000 | 93%, 99%, 100% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 1 | 67% | 0 of 350 | 67% | 0 of 3000 | 94% |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re -inf to 2300, Pr 7 to inf, wall_condition at held; or Re 2300 to 50000, Pr 0.7 to inf, wall_condition any | 33 | 0.371 | bound over tolerance | n/a |  |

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
| derived | 62 of 500 | 100% | 0.3% | 0 of 62 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 4 of 500 | 100% | 0.0% | 0 of 4 |

## pipe-wall-unknown (tolerance 0.15, rel error)

Router may read: Re (input, cuts 200, 2300, 10000, 50000); Pr (input, cuts 0.7, 7).
Router may not read: wall_condition: not known at use: no route can split on it; entry_length: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re 2300 to 10000, Pr 0.7 to inf | 125 | 0.164 | bound over tolerance | n/a |  |
| Re 10000 to 50000, Pr 0.7 to 7 | 109 | 0.017 | accepted | 98% | 0.017 |
| Re -inf to 200, Pr 0.7 to inf; or Re 200 to 2300, Pr 7 to inf | 72 | 0.361 | bound over tolerance | n/a |  |

Step 5 sent 4 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 1 | 83% | 0 of 350 | 81% | 0 of 3000 | 98% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 1 | 67% | 0 of 350 | 67% | 0 of 3000 | 94% |

Oracle (accept every audit case under tolerance, nothing else): 30% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| Re -inf to 2300, Pr 7 to inf; or Re 2300 to 50000, Pr 0.7 to inf | 33 | 0.371 | bound over tolerance | n/a |  |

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
| derived | 17 of 500 | 100% | 0.1% | 0 of 17 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 4 of 500 | 100% | 0.0% | 0 of 4 |

## sphere-fluid-known (tolerance 0.1, rel error)

Router may read: D (input, cuts 0.01, 0.1); U (input, cuts 1, 25); nu (guard, held 1.516e-05); Re (group, cuts 660, 1000, 165000, 200000, 500000).
Router may not read: roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it).

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| D 0.01 to 0.1, U 1 to 25, nu at held, Re 660 to 165000; or D 0.01 to 0.1, U 25 to inf, nu at held, Re 1000 to 165000 | 219 | 0.000633 | accepted | 92% | 0.000633 |
| D 0.1 to inf, U 1 to 25, nu at held, Re 1000 to 200000 | 145 | 0.0239 | accepted | 87% | 0.0239 |

Step 5 sent 8 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 2 | 46% | 0 of 350 | 42% | 0 of 3000 | 92%, 91% |
| one_entry | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 350 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Budget: drivaerml

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| D 0.01 to 0.1, U 1 to inf, nu at held, Re 1000 to 165000; or D 0.1 to inf, U 1 to 25, nu at held, Re 1000 to 165000 | 35 | 0.0259 | accepted | 100% | 0.0259 |

Step 5 sent 5 leaves straight to the full calculation (build error over tolerance); routes with no bound or kept-back case are not listed.

| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |
|---|---|---|---|---|---|---|
| derived | 1 | 49% | 0 of 35 | 44% | 0 of 3000 | 98% |
| one_entry | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |
| cart | 0 | 100% | 0 of 35 | 100% | 0 of 3000 | none |

Oracle (accept every audit case under tolerance, nothing else): 20% to full calc.

### Spread over 500 DrivAerML-size draws

| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |
|---|---|---|---|---|
| derived | 465 of 500 | 44% | 0.0% | 32 of 465 |
| one_entry | 0 of 500 | 100% | 0.0% | 0 of 0 |
| cart | 0 of 500 | 100% | 0.0% | 0 of 0 |

## sphere-fluid-unknown (tolerance 0.1, rel error)

Router may read: D (input, cuts 0.01, 0.1); U (input, cuts 1, 25).
Router may not read: nu: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); Re: group needs nu, not known at use.

### Budget: plenty

| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |
|---|---|---|---|---|---|
| D 0.01 to 0.1, U 25 to inf | 19 |  | unbounded (19 bound cases support 85% coverage at 95% confidence) | n/a |  |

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
| D 0.01 to 0.1, U 25 to inf | 2 |  | unbounded (2 bound cases support 22% coverage at 95% confidence) | n/a |  |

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

