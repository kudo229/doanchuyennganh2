"""Run meaningful local phase 4/5/6 regressions without touching project MySQL data."""
from pathlib import Path
import sys,unittest,json
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'tests')]
loader=unittest.TestLoader();suite=loader.discover(str(root/'tests/phase4'),pattern='test_*.py')
for name in ('test_classical_summary','test_summary_lifecycle','test_summary_evaluation','test_phase4_protocol','test_phase56'):
    suite.addTests(loader.loadTestsFromName(name))
out=root/'experiments/phase6';out.mkdir(parents=True,exist_ok=True)
with (out/'regressions.log').open('w',encoding='utf-8') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
report={'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
    'passed':result.wasSuccessful(),'scope':'isolated DB; real classifier/metrics/DOCX; ASR error paths mocked, not ASR quality'}
(out/'regressions.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
sys.exit(not result.wasSuccessful())
