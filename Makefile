.PHONY: monitor test

monitor:
	python -m methodology_monitor.cli --config config/checks.json --data-dir data/sample --out-json outputs/sample_validation_report.json --out-md outputs/stakeholder_summary.md

test:
	python -m pytest -q
