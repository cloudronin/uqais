"""Run the original DrivAerML CLI with memoized pure Wilks functions."""
from functools import cache
import runpy
import sys

from uqais import route_bound

route_bound.rank = cache(route_bound.rank)
route_bound.cases_needed = cache(route_bound.cases_needed)
script = "studies/drivaerml/remit-v05/steps4to7.py"
sys.argv = [script, "studies/drivaerml/remit-v05/round/results"]
runpy.run_path(script, run_name="__main__")
