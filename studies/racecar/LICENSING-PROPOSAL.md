<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Licensing proposal for the race-car material (work package H)

**Status: decided and applied, 2026-12-06.** Vishnu chose option B below (stay in the
public uqais repository with a licence boundary), with PolyForm Noncommercial 1.0.0 for the
software and CC BY-NC 4.0 for data, documents and pictures. Applied in
[LICENSE](LICENSE), [../../LICENSE-SCOPE.md](../../LICENSE-SCOPE.md), the root README and an
SPDX tag on every file here. Nothing is released or tagged. The rest of this document is the
proposal as written. It is not legal advice: whether it would satisfy a lawyer is **not
assessed**.

**The decision this serves (Vishnu, 2026-12-06):**
- The race-car dataset, CFD cases and car script are released free for research use under
  CC BY-NC 4.0, with a commercial licence on request from vishnu@uofa.net.
- The uqais tool keeps its own licence (MIT).
- Wording in the README and the gate report is "free for research use", never "open" or
  "open source".

## 1. What was confirmed first (measured, 2026-12-06)

| Question | Finding |
|---|---|
| uqais licence | `LICENSE` at the repository root is MIT, "Copyright (c) 2026 Vishnu Vettrivel". GitHub reports the repository as MIT. |
| Is the repository public? | **Yes.** `cloudronin/uqais` is public (`gh repo view`: visibility PUBLIC). |
| Is race-car material already visible? | **Yes.** It is not on `main` and not in any tag. The only release, `v0.1.0` (tag `v0.1.0`), contains no file under `studies/racecar`. But the branch `study/racecar-h0` is pushed, and its pull request #19 (open) shows the whole folder. That covers the script, the design table, the gate report and the figures. No CFD case or field is in the repository. |
| Which licence does that visible material carry today? | **None of its own.** The only licence file in the repository is the root MIT one. A reader could take the race-car folder to be under MIT. |
| Release or tag of race-car material | None. None made by this session. |

**The visible branch is the main risk.** Once a commit is on a public pull request, GitHub
keeps it reachable through the pull request even if the branch is later deleted; removing it
fully needs GitHub support. What to do about the material already shown is Vishnu's call.
These steps are not taken:
- make the repository private;
- move the work to a private repository;
- add the licence files below to the branch now, so that at least every new view carries
  them.

## 2. The licence texts (cited)

**CC BY-NC 4.0**
(<https://creativecommons.org/licenses/by-nc/4.0/legalcode.en>, read 2026-12-06):
- §1 item 9 defines NonCommercial as "not primarily intended for or directed towards
  commercial advantage or monetary compensation".
- §2(a)(1) grants the rights "for NonCommercial purposes only".
- §2(b)(3): the Licensor "expressly reserves any right to collect such royalties" for use
  other than NonCommercial. This is the basis for a commercial licence on request.
- §1 item 6: "Licensed Material" is "the artistic or literary work, database, or other
  material"; it does not mention software.
- §5: disclaimer of warranties and limitation of liability.

**Creative Commons FAQ**, entry "Can I apply a Creative Commons license to software?"
(<https://creativecommons.org/faq/>, read 2026-12-06):
- Its answer opens: "We recommend against using Creative Commons licenses for software."
- It points to the FSF and OSI licence lists instead.
- It says CC licences "may be used for software documentation".

So CC BY-NC 4.0 fits the data, the pictures and the documents, but not the script.

**PolyForm Noncommercial License 1.0.0**
(<https://raw.githubusercontent.com/polyformproject/polyform-licenses/1.0.0/PolyForm-Noncommercial-1.0.0.md>,
read 2026-12-06) is a licence written for software:
- **Copyright License:** "a copyright license for the software".
- **Noncommercial Purposes:** "Any noncommercial purpose is a permitted purpose."
- **Personal Uses:** this covers "research, experiment, and testing for the benefit of public
  knowledge".
- **Noncommercial Organizations:** use by charitable and educational institutions, public
  research organisations, and public safety, health, environmental and government bodies is
  permitted "regardless of the source of funding".

It also has a patent licence and a patent-defence clause, which CC BY-NC does not. It is not
an OSI "open source" licence; that matches "free for research use".

## 3. Proposal

### 3a. Which licence for which file

| Material | Proposed licence | Why |
|---|---|---|
| The car script and CFD tooling: `carscript/`, `cfd/*.py`, `design.py`, `batch.py`, `render_cover.py`, `cover_blender.py`, the tests in `tests/test_racecar_script.py`, `launchd/` | **PolyForm Noncommercial 1.0.0**, plus a commercial licence on request | A software licence, per the CC FAQ above; noncommercial; covers research by people and public institutions |
| The CFD case files: the OpenFOAM dictionaries under `system/`, `constant/`, `0.orig/` and the `Allrun` script | **PolyForm Noncommercial 1.0.0** | `case.py` writes them and `Allrun` is a shell program, so they are code-like inputs. Keeping them under the script's licence avoids a split inside one case folder |
| Dataset outputs: forces, fields, surface and plane VTK, the STL geometry of each variant, `design.csv`, `reserve.csv` | **CC BY-NC 4.0** | "database, or other material" (§1 item 6) |
| Documents and pictures: `gate-report.md`, `sources.md`, `chapter-notes.md`, `README.md`, `figures/`, the cover figure | **CC BY-NC 4.0** | The CC FAQ allows documentation; figures are artistic or literary works |
| The uqais tool | **MIT**, unchanged | Vishnu's decision |

Both licences are noncommercial, so the material is free for research use and a commercial
licence is offered on request. That makes it dual licensing by the copyright holder; the
book is Vishnu's own, so the licences do not bind him.

**Note on "research":** under both texts, the test is noncommercial purpose, not "research"
as such. Research inside a company for its products is likely commercial use. The README
should say so plainly, so that "free for research use" is not read more widely than the
licences allow.

### 3b. Where it lives: two options

**Option A (recommended): its own repository, private until release.** For example
`cloudronin/racecar-cfd-dataset`, with:
- `LICENSE` holding PolyForm Noncommercial 1.0.0;
- `LICENSE-DATA` holding CC BY-NC 4.0;
- a `LICENSING.md` that says which paths each covers, and how to ask for a commercial
  licence;
- a `requires` note that it uses uqais (MIT) as a dependency.

Why:
- Root licences are what people and tools (GitHub, package indexes, citation files) read.
  A public repository whose root says MIT and whose subfolder says something stricter invites
  mistakes.
- A separate repository keeps the uqais releases clean of race-car files.
- The repository can stay private until Vishnu decides to release.

The cost is moving history. `git filter-repo --subdirectory-filter studies/racecar`, or a
fresh start, gives the new repository its own history. The commits already shown on PR #19
in uqais stay there unless removed (see section 1).

**Option B: stay in uqais, with a licence boundary.** Add `studies/racecar/LICENSE` (PolyForm
Noncommercial 1.0.0), `studies/racecar/LICENSE-DATA` (CC BY-NC 4.0) and
`studies/racecar/LICENSING.md`. Change the root `LICENSE`/README to state that the MIT
licence covers everything except `studies/racecar/`, which has its own terms.
- This is quicker and keeps PR #19 as it is.
- But GitHub will still show "MIT" for the repository.
- The CFD cases (gigabytes) would not live in git either way. They would go to a data host
  (e.g. Zenodo with a DOI, as the spec plans) under CC BY-NC 4.0 and PolyForm Noncommercial.

## 4. Check: does anything we redistribute carry conflicting terms? (measured, 2026-12-06)

Checked:
- every file tracked under `studies/racecar` and `docs/work-package-h-race-car.md`;
- the reviewer package (`runs/reviewer-package/`, 191 files, including the source tarball).

| Item | Found | Conflict? |
|---|---|---|
| Rulebook PDF (FIA 2022 Technical Regulations) | Not in the repository, not in the package. A working copy is in this session's scratch folder only | None. We cite article numbers, paraphrase, and use Appendix 1 coordinates as facts (gate report, H0.1). Whether coordinates count as facts to a lawyer: **not assessed** |
| Thesis and paper PDFs (Senior 2002; Ruhrmann and Zhang 2003; Zhang, Toet and Zerihan 2006) | Not in the repository, not in the package. Text extracts are in the scratch folder only | None. `sources.md` cites sections and uses one short quote ("the rounded nose and the square mid-section") |
| Third-party CAD or mesh (PERRINN, FIA reference-volume CAD, `dharshanrajrd-cmyk/F1-CFD-OpenFOAM`, any team's) | None anywhere. No PDF, STEP, IGES, Parasolid, SolidWorks, Fusion or Rhino file in either place | None |
| STL files | Ours: the scripted car's surfaces, and the known-answer body scripted from the thesis's published dimensions (K-01 to K-05) | None for the car. The known-answer body is our geometry of a published test shape; the thesis publishes its dimensions. **Not assessed** by a lawyer |
| OpenFOAM | Not redistributed. The logs in the package (e.g. `log.checkMesh`) carry OpenFOAM's header banner | No conflict expected: OpenFOAM is GPL, and program output is not normally covered by it. The FAQ check was not done for OpenFOAM specifically (**not assessed**) |
| OpenFOAM motorBike tutorial (GPL) | In `runs/tutorial`, used for the speed test; **not** in the repository or the package | None, as long as it stays out |
| Python libraries (numpy, scipy, manifold3d, trimesh, matplotlib) | Not redistributed; named as requirements | None |
| Blender (GPL) for the cover | Not redistributed. Its renders are our output | None expected |
| Figures | All made by our scripts (matplotlib, our renders) | None |

**One wording fix made:** `sources.md` and `chapter-notes.md` described the PERRINN decision
with "open licence" and "open dataset". Both now say "free for research use (CC BY-NC 4.0)".
The decision itself is unchanged.

**Re-run before the push (measured, 2026-12-06, after the licence files were added):**
- No PDF, STEP, IGES, Parasolid, SolidWorks, Fusion, Rhino, STL, OBJ or VTK file is tracked in
  the repository.
- No such file was ever committed on `study/racecar-h0`; the whole branch history was
  searched.
- The largest files the branch adds are our own figures (under 0.7 MB each).
- No "all rights reserved" or permission notice from a third party appears in the race-car
  files or the work-package spec.
- `tests/test_racecar_script.py` and `docs/work-package-h-race-car.md` sit outside
  `studies/racecar/`, so the MIT scope line covers them. They were not moved.
