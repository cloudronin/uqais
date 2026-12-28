"""Offline NASA Test 197 characterization. Run from any directory."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import zipfile

import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parent
COUNTS = 10000
REPEATS = (74, 79, 81)
REPEATS_070 = (69, 78, 80)
# The classical folder adds these six columns to the base table. NASA's variable
# file does not define them. Reading them as the classical wall-corrected values
# rests on the folder name, the column names and the values.
CLASSICAL = ("WCALPHA", "WCMACH", "WCQFT", "WCCLC", "WCCDC", "WCCMC")
CONVENTIONS = {"nowall": ("ALPHA", "CL", "CD"), "classical": ("WCALPHA", "WCCLC", "WCCDC"),
               "twics": ("AWALL", "CLWALL", "CDWALL")}
GRID = np.arange(2.5, 5.01, 0.25)
STATIONS = {2: .4286, 3: .5546, 4: .6773, 5: .7954, 6: .9150}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(data):
    rows = list(csv.DictReader(io.StringIO(data.decode("ascii"))))
    return {k: np.array([float(row[k]) for row in rows]) for k in rows[0]}


def load():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name)
    runs = {}
    with zipfile.ZipFile(ROOT / "NTF197Data.zip") as archive:
        for n, size in [(69, 35), (74, 35), (77, 32), (78, 13), (79, 13), (80, 13), (81, 13)]:
            a = read_rows(archive.read(f"TWICSCorr/t197R{n}t.csv"))
            b = read_rows(archive.read(f"ClassicalCorr/t197R{n}.csv"))
            require(len(set(a["POINT"])) == len(a["POINT"]) == size, "point IDs")
            for k, expected in dict(TEST=197, RUN=n, SERIES=12, CONFIG=2,
                                    CONFTS=1, CONFT=99).items():
                require(np.all(a[k] == expected), k)
            for k in ("TEST", "RUN", "POINT", "CL", "CD", "ALPHA"):
                np.testing.assert_array_equal(a[k], b[k])
            for k in CLASSICAL:
                require(k not in a, k)
                a[k] = b[k]
            for k in ("ALPHA", "WCALPHA", "AWALL"):
                require(np.all(np.diff(a[k]) > 0), k)
            require(all(np.isfinite(v).all() for v in a.values()), "nonfinite data")
            runs[n] = a
    return runs


def at_lift(a, key, lift="CLWALL", cubic=False):
    """Use the unique upward crossing of 0.5 in the lift column and its neighbours."""
    x = a[lift]
    (i,) = np.flatnonzero(np.diff(x >= .5))
    require(x[i] < .5 <= x[i+1] and i > 0 and i+2 < len(x), "lift bracket")
    if cubic:
        s = slice(i-1, i+3)
        return float(PchipInterpolator(x[s], a[key][s], extrapolate=False)(.5))
    return float(np.interp(.5, x[i:i+2], a[key][i:i+2]))


def aligned(runs, key, angles, cubic=False):
    values = []
    for n in REPEATS:
        x, y = runs[n]["AWALL"], runs[n][key]
        require(np.all((angles >= x[0]) & (angles <= x[-1])), "extrapolation")
        values.append(PchipInterpolator(x, y)(angles) if cubic else np.interp(angles, x, y))
    return np.std(values, axis=0, ddof=1)


def rms(x):
    return np.sqrt(np.mean(np.square(x)))


def tables(runs):
    loads, geometry, corrections, angles, pressure = [], [], [], [], []
    for n, a in runs.items():
        for pair, other in [("twics_minus_nowall", "nowall"), ("twics_minus_classical", "classical")]:
            (alpha, lift, drag), (alpha0, lift0, drag0) = CONVENTIONS["twics"], CONVENTIONS[other]
            for key, diff in [("CD_counts", (a[drag] - a[drag0]) * COUNTS), ("CL", a[lift] - a[lift0]),
                              ("alpha_deg", a[alpha] - a[alpha0])]:
                corrections.append([n, pair, key, len(diff), min(diff), np.mean(diff), max(diff)])
        for cubic in (False, True):
            base, classical, wall = (at_lift(a, drag, lift, cubic) * COUNTS
                                     for _, lift, drag in CONVENTIONS.values())
            loads.append([n, "pchip" if cubic else "linear", at_lift(a, "AWALL", cubic=cubic),
                          at_lift(a, "MWALL", cubic=cubic), at_lift(a, "CREYN", cubic=cubic),
                          base, classical, wall, wall-base, wall-classical])
        for j, eta in STATIONS.items():
            geometry.append([n, eta, at_lift(a, f"THETA{j}"), at_lift(a, f"Z{j}")])

    for cubic in (False, True):
        grid = np.sort(np.append(GRID, 2.96247))
        drag = aligned(runs, "CDWALL", grid, cubic) * COUNTS
        lift = aligned(runs, "CLWALL", grid, cubic)
        for x, d, l in zip(grid, drag, lift):
            angles.append(["pchip" if cubic else "linear", x, d, l])
        for mask in [grid <= 3, grid > 3, grid > 0]:
            use = mask & (grid != 2.96247)
            print("PCHIP" if cubic else "linear", grid[use][[0, -1]],
                  "RMS SD (counts, CL)", rms(drag[use]), rms(lift[use]))

    for k in runs[74]:
        if k.startswith("CP") and "XOC" + k[2:] in runs[74]:
            pos = "XOC" + k[2:]
            x = runs[74][pos][0]
            require(0 <= x <= 1 and all(np.all(a[pos] == x) for a in runs.values()), pos)
            group = "surface"
        elif k.startswith(("NAC", "CPS")):
            x, group = "", "nacelle" if k.startswith("NAC") else "seal"
        else:
            continue
        all_values = np.concatenate([a[k] for a in runs.values()])
        missing = np.count_nonzero(all_values == -888)
        require(np.all(np.abs(all_values[all_values != -888]) < 10), k)
        if missing:
            pressure.append([group, k, x, missing, "", "", "", "", ""])
        else:
            cp = [at_lift(runs[n], k) for n in REPEATS]
            pressure.append([group, k, x, 0, *cp, np.std(cp, ddof=1),
                             rms(aligned(runs, k, GRID))])
    for eta in STATIONS.values():
        data = np.array([row[2:] for row in geometry if row[1] == eta and row[0] in REPEATS])
        print("eta", eta, "theta and z mean, SD", data.mean(0), data.std(0, ddof=1))
    for label, group in [("Mach 0.85", REPEATS), ("Mach 0.70", REPEATS_070)]:
        for method in ("linear", "pchip"):
            subset = np.array([row[-5:] for row in loads if row[0] in group and row[1] == method])
            print(label, method, "lift 0.5 mean and SD (no wall, classical, TWICS, "
                  "TWICS-no wall, TWICS-classical)", subset.mean(0), subset.std(0, ddof=1))
    for group in ("surface", "nacelle", "seal"):
        valid = [row for row in pressure if row[0] == group and not row[3]]
        print(group, len(valid), "median, p90, max SD at CL=.5 and RMS SD over angles",
              np.quantile([row[-2:] for row in valid], [.5, .9, 1], axis=0),
              max(valid, key=lambda row: row[-2])[1])
    return {
        "loads": ("run method awall_deg mwall reynolds_million cd_nowall_counts cd_classical_counts "
                  "cd_twics_counts twics_minus_nowall_counts twics_minus_classical_counts", loads),
        "geometry": ("run eta theta z", geometry),
        "corrections": ("run pair quantity points min_delta mean_delta max_delta", corrections),
        "angles": ("method awall_deg sd_cdwall_counts sd_clwall", angles),
        "pressure": ("group channel x_over_c sentinel_rows cp74 cp79 cp81 sd_fixed_lift rms_sd_angles", pressure),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate results instead of checking")
    args = parser.parse_args()
    for name, (header, rows) in tables(load()).items():
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([f"{v:.8f}" if isinstance(v, (float, np.floating)) else v for v in row])
        path = ROOT / "results" / (name + ".csv")
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(buf.getvalue().encode())
        else:
            require(path.read_text() == buf.getvalue(), f"result mismatch: {name}")


if __name__ == "__main__":
    main()
