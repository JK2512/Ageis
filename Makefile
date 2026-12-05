.PHONY: run test
run:
	PYTHONPATH=src python -m aegis

test:
	python -m unittest discover -s tests -v
