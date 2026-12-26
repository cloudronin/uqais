"""v0.11 step 8. The rule is uqais.watch_v011 in the installed package. This file holds no rule.

It keeps this study's command and the protocol's link working: same names, same output.
Needs uqais importable (pip install -e . from the checkout root, or PYTHONPATH=src).
"""
from uqais.watch_v011 import *  # noqa: F401,F403
from uqais.watch_v011 import main, policy  # noqa: F401

if __name__=="__main__":
    main()
