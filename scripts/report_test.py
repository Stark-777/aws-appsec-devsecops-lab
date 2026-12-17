"""Synthetic npm results only. Exercise the actual exit and summary path."""
import json
import os
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import report

for levels, code, expected in [
    ([], 0, 'PASSED'), (['low'], 0, 'PASSED WITH WARNINGS'),
    (['moderate'], 0, 'PASSED WITH WARNINGS'), (['high'], 1, 'FAILED'),
    (['critical'], 1, 'FAILED'), (['low','moderate','high','critical'], 1, 'FAILED'),
    (None, 0, 'SCANNER ERROR'), ([], 2, 'SCANNER ERROR')
]:
    counts = {key: (levels or []).count(key) for key in ['info','low','moderate','high','critical']}
    counts['total'] = sum(counts.values())
    raw = json.dumps(dict(metadata=dict(vulnerabilities=counts), vulnerabilities={})) if levels is not None else '{'
    with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()) as output:
        summary = Path(tmp) / 'summary'
        with patch.dict(os.environ, RUNNER_TEMP=tmp, GITHUB_STEP_SUMMARY=str(summary)), \
             patch('report.subprocess.check_output', return_value='fixture'), \
             patch('report.subprocess.run', side_effect=[CompletedProcess([],code,raw.encode()), CompletedProcess([],0)]):
            result = report.main('sca')
        assert result == (code or int(levels is None))
        assert summary.read_text().splitlines()[0].endswith('— ' + expected)
        assert ('::warning::' in output.getvalue()) == bool(set(levels or []) & {'low','moderate'})
        assert ('::error::' in output.getvalue()) == bool(result)
    print('Synthetic audit', levels, expected, result)
