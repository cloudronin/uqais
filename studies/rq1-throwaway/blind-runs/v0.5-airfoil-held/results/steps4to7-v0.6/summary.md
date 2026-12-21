# Steps 4 to 7 on each run's REMIT, raw and hand-fixed

Written by `run_rounds.py`. Raw is the REMIT exactly as the harness wrote it (the agent-path result). Fixed is the copy with the hand fixes logged in `fixes/log.md`. Each was checked by uofa_cli.remit and turned into the contract by uqais.remit.to_contract. Each number is the share of the fresh audit pool sent to the full calculation; lower is cheaper. Hand is the Dec 20 hand-typed contract.

| Run | Fixes | Raw, plenty | Fixed, plenty | Hand, plenty | Raw, 145 | Fixed, 145 | Hand, 145 | One-entry, 145 | Draws certifying a route at 145 (of 500) |
|---|---|---|---|---|---|---|---|---|---|
| A5H-1 | 0 | 43% | 43% | 43% | 100% | 100% | 100% | 43% | 128 |
| A5H-2 | 1 | 43% | 43% | 43% | 100% | 100% | 100% | 43% | 128 |
| A5H-3 | 1 | 43% | 43% | 43% | 100% | 100% | 100% | 43% | 128 |
| A5H-4 | 1 | 43% | 43% | 43% | 100% | 100% | 100% | 43% | 128 |
| A5H-5 | 2 | a step broke | 43% | 43% | a step broke | 100% | 100% | 43% | 128 |

## Per run

### A5H-1, raw

- **router reads:** alpha (input); Re (input); transition (guard); logRe (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518)
- **routes, 145:** 0 bounded; 1 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 5 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, transition=transition, Ncrit=None, Mach=None, roughness=None, geometry_error=None, flap_deflection=None, aspect_ratio=None, unsteadiness=None, ground_effect=None, xfoil_model_form=None, xfoil_numerics=None
- **3 and 8 known at use:** alpha: known, Re: known, transition: known, Ncrit: unknown, Mach: known, roughness: unknown, geometry_error: unknown, flap_deflection: known, aspect_ratio: known, unsteadiness: unknown, ground_effect: known, xfoil_model_form: unknown, xfoil_numerics: unknown
- **4 held match rule:** transition: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}, ground_effect: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Ncrit: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_error: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it); ground_effect: no case column: nothing to read (only the bound and the fallback cover it); xfoil_model_form: no case column: nothing to read (only the bound and the fallback cover it); xfoil_numerics: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-1, fixed

- **router reads:** alpha (input); Re (input); transition (guard); logRe (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518)
- **routes, 145:** 0 bounded; 1 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 5 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, transition=transition, Ncrit=None, Mach=None, roughness=None, geometry_error=None, flap_deflection=None, aspect_ratio=None, unsteadiness=None, ground_effect=None, xfoil_model_form=None, xfoil_numerics=None
- **3 and 8 known at use:** alpha: known, Re: known, transition: known, Ncrit: unknown, Mach: known, roughness: unknown, geometry_error: unknown, flap_deflection: known, aspect_ratio: known, unsteadiness: unknown, ground_effect: known, xfoil_model_form: unknown, xfoil_numerics: unknown
- **4 held match rule:** transition: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}, ground_effect: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Ncrit: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_error: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it); ground_effect: no case column: nothing to read (only the bound and the fallback cover it); xfoil_model_form: no case column: nothing to read (only the bound and the fallback cover it); xfoil_numerics: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-2, raw

- **router reads:** alpha (input); Re (input); logRe (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 1 named unbounded and sent to the full calculation (bound over tolerance)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 5 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, Ncrit=transition, roughness=None, geometry_deviation=None, Mach=None, flap_deflection=None, aspect_ratio=None, ground_effect=None, unsteadiness=None, solver_model_error=None
- **3 and 8 known at use:** alpha: known, Re: known, Ncrit: unknown, roughness: unknown, geometry_deviation: unknown, Mach: known, flap_deflection: known, aspect_ratio: known, ground_effect: known, unsteadiness: unknown, solver_model_error: unknown
- **4 held match rule:** Ncrit: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}, ground_effect: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Ncrit: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); ground_effect: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it); solver_model_error: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-2, fixed

- **router reads:** alpha (input); Re (input); logRe (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 1 named unbounded and sent to the full calculation (bound over tolerance)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 5 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, Ncrit=transition, roughness=None, geometry_deviation=None, Mach=None, flap_deflection=None, aspect_ratio=None, ground_effect=None, unsteadiness=None, solver_model_error=None
- **3 and 8 known at use:** alpha: known, Re: known, Ncrit: unknown, roughness: unknown, geometry_deviation: unknown, Mach: known, flap_deflection: known, aspect_ratio: known, ground_effect: known, unsteadiness: unknown, solver_model_error: unknown
- **4 held match rule:** Ncrit: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}, ground_effect: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Ncrit: not known at use: no route can split on it; roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); Mach: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); ground_effect: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it); solver_model_error: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-3, raw

- **router reads:** alpha (input); Re (input); log10_Re (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 3 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, Mach=None, ncrit=transition, surface_roughness=None, geometry_deviation=None, flap_deflection=None, xfoil_model_form=None, numerical_settings=None, unsteadiness=None
- **3 and 8 known at use:** alpha: known, Re: known, Mach: known, ncrit: unknown, surface_roughness: unknown, geometry_deviation: unknown, flap_deflection: known, xfoil_model_form: unknown, numerical_settings: unknown, unsteadiness: unknown
- **4 held match rule:** Mach: {'kind': 'absolute', 'within': 0.3}, ncrit: {'kind': 'exact'}, flap_deflection: {'kind': 'absolute', 'within': 0.5}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Mach: no case column: nothing to read (only the bound and the fallback cover it); ncrit: not known at use: no route can split on it; surface_roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); xfoil_model_form: no case column: nothing to read (only the bound and the fallback cover it); numerical_settings: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-3, fixed

- **router reads:** alpha (input); Re (input); log10_Re (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 3 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, Mach=None, ncrit=transition, surface_roughness=None, geometry_deviation=None, flap_deflection=None, xfoil_model_form=None, numerical_settings=None, unsteadiness=None
- **3 and 8 known at use:** alpha: known, Re: known, Mach: known, ncrit: unknown, surface_roughness: unknown, geometry_deviation: unknown, flap_deflection: known, xfoil_model_form: unknown, numerical_settings: unknown, unsteadiness: unknown
- **4 held match rule:** Mach: {'kind': 'absolute', 'within': 0.3}, ncrit: {'kind': 'exact'}, flap_deflection: {'kind': 'absolute', 'within': 0.5}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Mach: no case column: nothing to read (only the bound and the fallback cover it); ncrit: not known at use: no route can split on it; surface_roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); xfoil_model_form: no case column: nothing to read (only the bound and the fallback cover it); numerical_settings: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-4, raw

- **router reads:** alpha (input); Re (input); log10Re (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 4 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, transition=transition, Mach=None, flap_deflection=None, surface_roughness=None, geometry_deviation=None, model_form_xfoil=None, numerical_error=None, aspect_ratio=None, unsteadiness=None
- **3 and 8 known at use:** alpha: known, Re: known, transition: unknown, Mach: known, flap_deflection: known, surface_roughness: unknown, geometry_deviation: unknown, model_form_xfoil: unknown, numerical_error: unknown, aspect_ratio: known, unsteadiness: unknown
- **4 held match rule:** transition: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** transition: not known at use: no route can split on it; Mach: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); surface_roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); model_form_xfoil: no case column: nothing to read (only the bound and the fallback cover it); numerical_error: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-4, fixed

- **router reads:** alpha (input); Re (input); log10Re (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518); 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 4 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, transition=transition, Mach=None, flap_deflection=None, surface_roughness=None, geometry_deviation=None, model_form_xfoil=None, numerical_error=None, aspect_ratio=None, unsteadiness=None
- **3 and 8 known at use:** alpha: known, Re: known, transition: unknown, Mach: known, flap_deflection: known, surface_roughness: unknown, geometry_deviation: unknown, model_form_xfoil: unknown, numerical_error: unknown, aspect_ratio: known, unsteadiness: unknown
- **4 held match rule:** transition: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, flap_deflection: {'kind': 'absolute', 'within': 0.5}, aspect_ratio: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** transition: not known at use: no route can split on it; Mach: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); surface_roughness: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); model_form_xfoil: no case column: nothing to read (only the bound and the fallback cover it); numerical_error: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); unsteadiness: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

### A5H-5, raw

- REMIT passed, but a step broke: TypeError: unsupported operand type(s) for -: 'str' and 'int'

### A5H-5, fixed

- **router reads:** alpha (input); Re (input); Ncrit (guard); log10Re (group)
- **routes, plenty:** 1 bounded (90% bound 0.0518)
- **routes, 145:** 0 bounded; 1 named unbounded and sent to the full calculation (unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 3 with validity, 1 group formula(s), 4 held value(s)
- **2 names to data columns:** alpha=alpha, Re=Re, Ncrit=transition, Mach=None, aspect_ratio=None, flap_deflection=None, surface_roughness=None, freestream_turbulence=None, geometry_deviation=None, xfoil_model_form=None, numerical_convergence=None, pitch_rate=None
- **3 and 8 known at use:** alpha: known, Re: known, Ncrit: known, Mach: known, aspect_ratio: known, flap_deflection: known, surface_roughness: unknown, freestream_turbulence: unknown, geometry_deviation: unknown, xfoil_model_form: unknown, numerical_convergence: unknown, pitch_rate: unknown
- **4 held match rule:** Ncrit: {'kind': 'exact'}, Mach: {'kind': 'absolute', 'within': 0.2}, aspect_ratio: {'kind': 'exact'}, flap_deflection: {'kind': 'exact'}
- **5 tolerance:** 0.1 abs (the owner's)
- **6 solver error:** open: not declared
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** Mach: no case column: nothing to read (only the bound and the fallback cover it); aspect_ratio: no case column: nothing to read (only the bound and the fallback cover it); flap_deflection: no case column: nothing to read (only the bound and the fallback cover it); surface_roughness: no case column: nothing to read (only the bound and the fallback cover it); freestream_turbulence: no case column: nothing to read (only the bound and the fallback cover it); geometry_deviation: no case column: nothing to read (only the bound and the fallback cover it); xfoil_model_form: no case column: nothing to read (only the bound and the fallback cover it); numerical_convergence: no case column: nothing to read (only the bound and the fallback cover it); pitch_rate: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** clean_in_box (0.33) matches 811 cases; clean_above_10 (0.33) matches 818 cases; tripped (0.33) matches 821 cases
- **open:** the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error

