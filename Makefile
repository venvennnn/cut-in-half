PYTHON ?= python3
export PYTHONPATH := $(CURDIR)

.PHONY: all download clean-places roads across crossings planner stress crash demand demand-model site test

all: download clean-places roads across crossings planner stress crash demand demand-model site

download:
	$(PYTHON) -m pipeline.download

clean-places:
	$(PYTHON) -m pipeline.clean_places

roads:
	$(PYTHON) -m pipeline.road_model

across:
	$(PYTHON) -m pipeline.across

crossings:
	$(PYTHON) -m pipeline.crossings

planner:
	$(PYTHON) -m pipeline.planner

stress:
	$(PYTHON) -m pipeline.stress

crash:
	$(PYTHON) -m crashtest.chainage
	$(PYTHON) -m crashtest.exposure
	$(PYTHON) -m crashtest.test

demand:
	$(PYTHON) -m pipeline.demand

demand-model:
	$(PYTHON) -m crashtest.demand_model

review-slots:
	$(PYTHON) -m pipeline.review_slots

site:
	$(PYTHON) -m pipeline.export_site

test:
	$(PYTHON) -m pytest -q tests
