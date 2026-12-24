"""Run only in a disposable baseline worktree. Insert point dispatch before main."""
from pathlib import Path

path = Path("studies/rq1-throwaway/steps4to7/run.py")
code = path.read_text()
mark = 'if __name__ == "__main__":'
assert code.count(mark) == 1
path.write_text(code.replace(mark, '''
from uqais.interval import point_cell, Interval
_scalar = cell_of

def cell_of(row, coords, contract):
    wrapped = {k: Interval(v, v, "native", "legacy replay") if type(v) in (float, int) else v
               for k, v in row.items()}
    return point_cell(wrapped, coords, contract, _scalar)

''' + mark))
