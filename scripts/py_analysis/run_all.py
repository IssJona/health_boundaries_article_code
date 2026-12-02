"""
Runs the whole Python pipeline in order

    python scripts/py_analysis/run_all.py            # everything
    python scripts/py_analysis/run_all.py 3 4 5      # only some steps

Steps 1-2 are slow (take somewhere between 15-30 min)
Their outputs are cached in resultados/intermediate, so later steps can be re-run on their own
"""
import subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = {1: "01_prepare_inputs.py", 2: "02_raster_pass.py", 3: "03_build_base.py",
         4: "04_boundaries_fragility.py", 5: "05_robustness.py", 6: "06_figures_py.py"}
todo = [int(a) for a in sys.argv[1:]] or list(STEPS)
for k in todo:
    t = time.time()
    print(f"\n=== Step {k}: {STEPS[k]}", flush=True)
    subprocess.run([sys.executable, str(HERE / STEPS[k])], check=True, cwd=HERE)
    print(f"=== Step {k} finished in {time.time() - t:.0f} s", flush=True)
