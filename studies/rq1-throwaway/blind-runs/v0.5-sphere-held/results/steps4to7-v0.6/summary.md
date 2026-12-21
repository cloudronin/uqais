# Steps 4 to 7 on each run's REMIT, raw and hand-fixed

Written by `run_rounds.py`. Raw is the REMIT exactly as the harness wrote it (the agent-path result). Fixed is the copy with the hand fixes logged in `fixes/log.md`. Each was checked by uofa_cli.remit and turned into the contract by uqais.remit.to_contract. Each number is the share of the fresh audit pool sent to the full calculation; lower is cheaper. Hand is the Dec 20 hand-typed contract.

| Run | Fixes | Raw, plenty | Fixed, plenty | Hand, plenty | Raw, 145 | Fixed, 145 | Hand, 145 | One-entry, 145 | Draws certifying a route at 145 (of 500) |
|---|---|---|---|---|---|---|---|---|---|
| S5H-1 | 0 | 44% | 44% | 44% | 100% | 100% | 100% | 100% | 0 |
| S5H-2 | 0 | 44% | 44% | 44% | 100% | 100% | 100% | 100% | 0 |
| S5H-3 | 0 | 44% | 44% | 44% | 100% | 100% | 100% | 100% | 0 |
| S5H-4 | 0 | 44% | 44% | 44% | 100% | 100% | 100% | 100% | 0 |
| S5H-5 | 0 | 44% | 44% | 44% | 100% | 100% | 100% | 100% | 0 |

## Per run

### S5H-1, raw

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 7 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, a=None, rho=None, ks_over_D=None, Tu=None, spin=None, blockage=None, accel=None, corr_error=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, a: statement S1 holds, rho: statement S1 holds, ks_over_D: unknown, Tu: unknown, spin: unknown, blockage: unknown, accel: unknown, corr_error: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}, T: {'kind': 'absolute', 'within': 10}, a: {'kind': 'relative', 'within': 0.05}, rho: {'kind': 'relative', 'within': 0.05}, ks_over_D: {'kind': 'absolute', 'within': 0.0001}, Tu: {'kind': 'absolute', 'within': 0.005}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); ks_over_D: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); corr_error: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-1, fixed

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 7 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, a=None, rho=None, ks_over_D=None, Tu=None, spin=None, blockage=None, accel=None, corr_error=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, a: statement S1 holds, rho: statement S1 holds, ks_over_D: unknown, Tu: unknown, spin: unknown, blockage: unknown, accel: unknown, corr_error: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}, T: {'kind': 'absolute', 'within': 10}, a: {'kind': 'relative', 'within': 0.05}, rho: {'kind': 'relative', 'within': 0.05}, ks_over_D: {'kind': 'absolute', 'within': 0.0001}, Tu: {'kind': 'absolute', 'within': 0.005}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); ks_over_D: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); corr_error: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-2, raw

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, p=None, k_s=None, Tu=None, a=None, spin=None, accel=None, blockage=None, corr_err=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, p: unknown, k_s: unknown, Tu: unknown, a: unknown, spin: unknown, accel: unknown, blockage: unknown, corr_err: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); p: no case column: nothing to read (only the bound and the fallback cover it); k_s: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); corr_err: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, not known at use
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-2, fixed

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, p=None, k_s=None, Tu=None, a=None, spin=None, accel=None, blockage=None, corr_err=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, p: unknown, k_s: unknown, Tu: unknown, a: unknown, spin: unknown, accel: unknown, blockage: unknown, corr_err: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); p: no case column: nothing to read (only the bound and the fallback cover it); k_s: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); corr_err: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, not known at use
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-3, raw

- **router reads:** D (input); U (input); fluid (guard); nu (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 4 held value(s)
- **2 names to data columns:** D=D, U=U, fluid=fluid, nu=nu, T=None, rho=None, c=None, roughness=None, Tu=None, spin=None, accel=None, blockage=None, corr_error=None
- **3 and 8 known at use:** D: known, U: known, fluid: statement S1 holds, nu: statement S1 holds, T: unknown, rho: statement S1 holds, c: statement S1 holds, roughness: unknown, Tu: unknown, spin: unknown, accel: unknown, blockage: unknown, corr_error: unknown
- **4 held match rule:** fluid: {'kind': 'exact'}, nu: {'kind': 'relative', 'within': 0.1}, rho: {'kind': 'relative', 'within': 0.1}, c: {'kind': 'relative', 'within': 0.2}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); c: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); corr_error: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs c, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-3, fixed

- **router reads:** D (input); U (input); fluid (guard); nu (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 4 held value(s)
- **2 names to data columns:** D=D, U=U, fluid=fluid, nu=nu, T=None, rho=None, c=None, roughness=None, Tu=None, spin=None, accel=None, blockage=None, corr_error=None
- **3 and 8 known at use:** D: known, U: known, fluid: statement S1 holds, nu: statement S1 holds, T: unknown, rho: statement S1 holds, c: statement S1 holds, roughness: unknown, Tu: unknown, spin: unknown, accel: unknown, blockage: unknown, corr_error: unknown
- **4 held match rule:** fluid: {'kind': 'exact'}, nu: {'kind': 'relative', 'within': 0.1}, rho: {'kind': 'relative', 'within': 0.1}, c: {'kind': 'relative', 'within': 0.2}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); c: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); corr_error: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs c, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-4, raw

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 4 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, a=None, k_rough=None, Tu=None, spin=None, accel=None, blockage=None, rho=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, a: statement S1 holds, k_rough: unknown, Tu: unknown, spin: unknown, accel: unknown, blockage: unknown, rho: statement S1 holds
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}, a: {'kind': 'relative', 'within': 0.1}, rho: {'kind': 'relative', 'within': 0.05}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); k_rough: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-4, fixed

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 4 with validity, 2 group formula(s), 4 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, a=None, k_rough=None, Tu=None, spin=None, accel=None, blockage=None, rho=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, a: statement S1 holds, k_rough: unknown, Tu: unknown, spin: unknown, accel: unknown, blockage: unknown, rho: statement S1 holds
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.05}, fluid: {'kind': 'exact'}, a: {'kind': 'relative', 'within': 0.1}, rho: {'kind': 'relative', 'within': 0.05}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); k_rough: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); spin: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); rho: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-5, raw

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 4 with validity, 3 group formula(s), 3 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, p=None, k=None, Tu=None, a=None, omega=None, accel=None, blockage=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, p: unknown, k: unknown, Tu: unknown, a: statement S1 holds, omega: unknown, accel: unknown, blockage: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.1}, fluid: {'kind': 'exact'}, a: {'kind': 'relative', 'within': 0.1}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); p: no case column: nothing to read (only the bound and the fallback cover it); k: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); omega: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry; rel_rough: group needs k, not known at use
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

### S5H-5, fixed

- **router reads:** D (input); U (input); nu (guard); fluid (guard); Re (group)
- **routes, plenty:** 2 bounded (90% bound 0.000633, 0.0259); 1 named unbounded and sent to the full calculation (unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 3 coordinate(s) with edges, 4 with validity, 3 group formula(s), 3 held value(s)
- **2 names to data columns:** D=D, U=U, nu=nu, fluid=fluid, T=None, p=None, k=None, Tu=None, a=None, omega=None, accel=None, blockage=None
- **3 and 8 known at use:** D: known, U: known, nu: statement S1 holds, fluid: statement S1 holds, T: unknown, p: unknown, k: unknown, Tu: unknown, a: statement S1 holds, omega: unknown, accel: unknown, blockage: unknown
- **4 held match rule:** nu: {'kind': 'relative', 'within': 0.1}, fluid: {'kind': 'exact'}, a: {'kind': 'relative', 'within': 0.1}
- **5 tolerance:** 0.1 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** T: no case column: nothing to read (only the bound and the fallback cover it); p: no case column: nothing to read (only the bound and the fallback cover it); k: no case column: nothing to read (only the bound and the fallback cover it); Tu: no case column: nothing to read (only the bound and the fallback cover it); a: no case column: nothing to read (only the bound and the fallback cover it); omega: no case column: nothing to read (only the bound and the fallback cover it); accel: no case column: nothing to read (only the bound and the fallback cover it); blockage: no case column: nothing to read (only the bound and the fallback cover it); Ma: group needs a, which the data does not carry; rel_rough: group needs k, not known at use
- **population check:** air_in_box (0.33) matches 1473 cases; air_wider (0.33) matches 2934 cases; water_in_box (0.33) matches 1516 cases

