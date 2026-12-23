# ASVS self-assessment

| File | Contents |
|------|----------|
| [`asvs-5.0.0-en.flat.json`](asvs-5.0.0-en.flat.json) | The OWASP ASVS 5.0.0 requirements, unchanged |
| [`asvs_report.py`](asvs_report.py) | Builds a report from the requirements and an assessment |

To change a status, edit the assessment in the script, not the document, then rebuild it:

```sh
backend/.venv/bin/python scripts/security/asvs_report.py scripts/security/asvs-5.0.0-en.flat.json docs/security/asvs-l2.md
```

Details of open items stay out of the repository: use `WITHHELD` as their evidence. Result:
[`docs/security/asvs-l2.md`](../../docs/security/asvs-l2.md).
