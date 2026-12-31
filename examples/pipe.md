# Square air pipe · Linux adapter example

An independent teaching case for OpenCFD OpenFOAM v2112 (v1912 unverified). Uniform inlet in m/s,
0.5 m long, 10 mm square, steady laminar flow. The result is the area mean
inlet kinematic pressure relative to the zero outlet in m²/s². Use small positive
speeds such as 0.1 m/s. This is an unvalidated example, not a mesh study.

In a trusted, initialized OpenFOAM environment, save the following as a JSON
file with an absolute base directory and pass it to job plan and start via
--solver. Review the program and directory before running job run FOLDER
--execute KEY with the execution_key from plan. A copied case runs Allrun.
The original must contain no postProcessing directory or symlinks. Require
a SIMPLE convergence message and matching final time in the named file.
The adapter does not validate the physical model or sandbox user code.

    {"kind":"openfoam","timeout":120,"base":"/absolute/path/to/examples/pipe",
     "parameters":{"x_speed":"0/U"},"output":"inletMean/0/surfaceFieldValue.dat",
     "scalar":"areaAverage(p)"}
