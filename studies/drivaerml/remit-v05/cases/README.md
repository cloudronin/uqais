# The DrivAerML case file

`drivaerml.csv` is written by `../build_cases.py`: one row per held-out car (145), with its stratum (in range or out of range, by the dataset authors' isolation score), its part in shared split v1 (build, bound, kept back), whether it sits outside the 339 training cars' parameter box, the 16 shape parameters, the isolation score, our DoMINO full run's predicted Cd (`pred`) and the dataset's CFD Cd at constant reference area (`truth`). `synthetic` is 0 for the real file.

Built from DrivAerML (Ashton et al. 2024, neashton/drivaerml at revision 5d448b209bf654503c64ce7261c34fa125f46392), CC BY-SA 4.0. This file carries the same licence.
