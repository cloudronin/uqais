# Steps 4 to 7 on each run's REMIT, raw and hand-fixed

Written by `run_rounds.py`. Raw is the REMIT exactly as the harness wrote it (the agent-path result). Fixed is the copy with the hand fixes logged in `fixes/log.md`. Each was checked by uofa_cli.remit and turned into the contract by uqais.remit.to_contract. Each number is the share of the fresh audit pool sent to the full calculation; lower is cheaper. Hand is the Dec 20 hand-typed contract.

| Run | Fixes | Raw, plenty | Fixed, plenty | Hand, plenty | Raw, 145 | Fixed, 145 | Hand, 145 | One-entry, 145 | Draws certifying a route at 145 (of 500) |
|---|---|---|---|---|---|---|---|---|---|
| P5H-1 | 0 | 48% | 48% | 57% | 100% | 100% | 100% | 100% | 0 |
| P5H-2 | 0 | 48% | 48% | 57% | 100% | 100% | 100% | 100% | 0 |
| P5H-3 | 0 | 48% | 48% | 57% | 100% | 100% | 100% | 100% | 0 |
| P5H-4 | 0 | 48% | 48% | 57% | 100% | 100% | 100% | 100% | 0 |
| P5H-5 | 1 | 66% | 66% | 57% | 100% | 100% | 100% | 100% | 0 |

## Per run

### P5H-1, raw

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, inlet_disturbance=None, rel_roughness=None, visc_ratio=None, buoyancy_Gr=None, correlation_form=None, mach=None, cross_section=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, rel_roughness: unknown, visc_ratio: unknown, buoyancy_Gr: unknown, correlation_form: unknown, mach: unknown, cross_section: known
- **4 held match rule:** wall_bc: {'kind': 'exact'}, cross_section: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Gr: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); mach: no case column: nothing to read (only the bound and the fallback cover it); cross_section: no case column: nothing to read (only the bound and the fallback cover it); x_plus: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-1, fixed

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, inlet_disturbance=None, rel_roughness=None, visc_ratio=None, buoyancy_Gr=None, correlation_form=None, mach=None, cross_section=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, rel_roughness: unknown, visc_ratio: unknown, buoyancy_Gr: unknown, correlation_form: unknown, mach: unknown, cross_section: known
- **4 held match rule:** wall_bc: {'kind': 'exact'}, cross_section: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Gr: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); mach: no case column: nothing to read (only the bound and the fallback cover it); cross_section: no case column: nothing to read (only the bound and the fallback cover it); x_plus: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-2, raw

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 1 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, inlet_disturbance=None, visc_ratio=None, rel_roughness=None, buoyancy_Ri=None, correlation_error=None, heating_nonuniformity=None, viscous_dissipation=None, phase_change=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, visc_ratio: unknown, rel_roughness: unknown, buoyancy_Ri: unknown, correlation_error: unknown, heating_nonuniformity: unknown, viscous_dissipation: unknown, phase_change: unknown
- **4 held match rule:** wall_bc: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Ri: no case column: nothing to read (only the bound and the fallback cover it); correlation_error: no case column: nothing to read (only the bound and the fallback cover it); heating_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it); phase_change: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-2, fixed

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 1 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, inlet_disturbance=None, visc_ratio=None, rel_roughness=None, buoyancy_Ri=None, correlation_error=None, heating_nonuniformity=None, viscous_dissipation=None, phase_change=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, visc_ratio: unknown, rel_roughness: unknown, buoyancy_Ri: unknown, correlation_error: unknown, heating_nonuniformity: unknown, viscous_dissipation: unknown, phase_change: unknown
- **4 held match rule:** wall_bc: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Ri: no case column: nothing to read (only the bound and the fallback cover it); correlation_error: no case column: nothing to read (only the bound and the fallback cover it); heating_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it); phase_change: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-3, raw

- **router reads:** Re (input); Pr (input); wall (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 5 coordinate(s) with edges, 3 with validity, 3 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall=wall, L_D=None, inlet_disturbance=None, Gr=None, mu_ratio=None, e_D=None, D_Dc=None, Br=None
- **3 and 8 known at use:** Re: known, Pr: known, wall: statement P1 holds, L_D: unknown, inlet_disturbance: unknown, Gr: unknown, mu_ratio: unknown, e_D: unknown, D_Dc: known, Br: unknown
- **4 held match rule:** wall: {'kind': 'exact'}, D_Dc: {'kind': 'absolute', 'within': 0.01}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); Gr: no case column: nothing to read (only the bound and the fallback cover it); mu_ratio: no case column: nothing to read (only the bound and the fallback cover it); e_D: no case column: nothing to read (only the bound and the fallback cover it); D_Dc: no case column: nothing to read (only the bound and the fallback cover it); Br: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_D, not known at use; Ri: group needs Gr, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-3, fixed

- **router reads:** Re (input); Pr (input); wall (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 5 coordinate(s) with edges, 3 with validity, 3 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall=wall, L_D=None, inlet_disturbance=None, Gr=None, mu_ratio=None, e_D=None, D_Dc=None, Br=None
- **3 and 8 known at use:** Re: known, Pr: known, wall: statement P1 holds, L_D: unknown, inlet_disturbance: unknown, Gr: unknown, mu_ratio: unknown, e_D: unknown, D_Dc: known, Br: unknown
- **4 held match rule:** wall: {'kind': 'exact'}, D_Dc: {'kind': 'absolute', 'within': 0.01}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); Gr: no case column: nothing to read (only the bound and the fallback cover it); mu_ratio: no case column: nothing to read (only the bound and the fallback cover it); e_D: no case column: nothing to read (only the bound and the fallback cover it); D_Dc: no case column: nothing to read (only the bound and the fallback cover it); Br: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_D, not known at use; Ri: group needs Gr, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-4, raw

- **router reads:** Re (input); Pr (input); wall_condition (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_condition=wall, L_over_D=None, inlet_disturbance=None, heat_direction=None, mu_ratio=None, roughness=None, buoyancy=None, correlation_form=None, cross_section=None, viscous_dissipation=None, circumferential_nonuniformity=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_condition: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, heat_direction: unknown, mu_ratio: unknown, roughness: unknown, buoyancy: unknown, correlation_form: unknown, cross_section: known, viscous_dissipation: unknown, circumferential_nonuniformity: unknown
- **4 held match rule:** wall_condition: {'kind': 'exact'}, cross_section: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); heat_direction: no case column: nothing to read (only the bound and the fallback cover it); mu_ratio: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); buoyancy: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); cross_section: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it); circumferential_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-4, fixed

- **router reads:** Re (input); Pr (input); wall_condition (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.125, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 4 coordinate(s) with edges, 3 with validity, 2 group formula(s), 2 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_condition=wall, L_over_D=None, inlet_disturbance=None, heat_direction=None, mu_ratio=None, roughness=None, buoyancy=None, correlation_form=None, cross_section=None, viscous_dissipation=None, circumferential_nonuniformity=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_condition: statement P1 holds, L_over_D: unknown, inlet_disturbance: unknown, heat_direction: unknown, mu_ratio: unknown, roughness: unknown, buoyancy: unknown, correlation_form: unknown, cross_section: known, viscous_dissipation: unknown, circumferential_nonuniformity: unknown
- **4 held match rule:** wall_condition: {'kind': 'exact'}, cross_section: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); inlet_disturbance: no case column: nothing to read (only the bound and the fallback cover it); heat_direction: no case column: nothing to read (only the bound and the fallback cover it); mu_ratio: no case column: nothing to read (only the bound and the fallback cover it); roughness: no case column: nothing to read (only the bound and the fallback cover it); buoyancy: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); cross_section: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it); circumferential_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); Gz: group needs L_over_D, not known at use
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-5, raw

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.0525, 0.0172); 3 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 3 with validity, 1 group formula(s), 1 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, transition_disturbance=None, correlation_form=None, rel_roughness=None, visc_ratio=None, buoyancy_Ri=None, heating_nonuniformity=None, viscous_dissipation=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, transition_disturbance: unknown, correlation_form: unknown, rel_roughness: unknown, visc_ratio: unknown, buoyancy_Ri: unknown, heating_nonuniformity: unknown, viscous_dissipation: unknown
- **4 held match rule:** wall_bc: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); transition_disturbance: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Ri: no case column: nothing to read (only the bound and the fallback cover it); heating_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

### P5H-5, fixed

- **router reads:** Re (input); Pr (input); wall_bc (guard); Pe (group)
- **routes, plenty:** 2 bounded (90% bound 0.0325, 0.0523); 4 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **routes, 145:** 0 bounded; 2 named unbounded and sent to the full calculation (bound over tolerance, unbounded)
- **1 prose edges, validity, held values, formulas:** 2 coordinate(s) with edges, 3 with validity, 1 group formula(s), 1 held value(s)
- **2 names to data columns:** Re=Re, Pr=Pr, wall_bc=wall, L_over_D=None, transition_disturbance=None, correlation_form=None, rel_roughness=None, visc_ratio=None, buoyancy_Ri=None, heating_nonuniformity=None, viscous_dissipation=None
- **3 and 8 known at use:** Re: known, Pr: known, wall_bc: statement P1 holds, L_over_D: unknown, transition_disturbance: unknown, correlation_form: unknown, rel_roughness: unknown, visc_ratio: unknown, buoyancy_Ri: unknown, heating_nonuniformity: unknown, viscous_dissipation: unknown
- **4 held match rule:** wall_bc: {'kind': 'exact'}
- **5 tolerance:** 0.15 rel (the owner's)
- **6 solver error:** 0
- **7 population:** 3 strata from REMIT; cases still from draw.py (see the population check)
- **router may not read:** L_over_D: no case column: nothing to read (only the bound and the fallback cover it); transition_disturbance: no case column: nothing to read (only the bound and the fallback cover it); correlation_form: no case column: nothing to read (only the bound and the fallback cover it); rel_roughness: no case column: nothing to read (only the bound and the fallback cover it); visc_ratio: no case column: nothing to read (only the bound and the fallback cover it); buoyancy_Ri: no case column: nothing to read (only the bound and the fallback cover it); heating_nonuniformity: no case column: nothing to read (only the bound and the fallback cover it); viscous_dissipation: no case column: nothing to read (only the bound and the fallback cover it)
- **population check:** heat_flux_in_box (0.33) matches 1473 cases; heat_flux_wide (0.33) matches 2979 cases; wall_temp_in_box (0.33) matches 1471 cases

