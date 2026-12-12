# Lint and tests need only Python with numpy and matplotlib. `make reproduce` rebuilds every
# number and figure from the committed pairs and call logs; it needs no model. `make run` checks
# a run's plan against its log, the main run's unless DIR is set, and sends nothing.
PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
export PYTHONPATH := src
RUN = $(PY) -m skill_vs_harness.run

# The pilot pairs have their own seed, never reused for the main run. FILLERS is the difficulty
# knob (unlinked sentences per report): 4 first, then 8 and 12 if the open reviewer catches more
# than 85% of the pilot flaws. ARMS limits a run to some of the reviewers, e.g. ARMS=open.
# results/pilot-f* hold the first pilot, on pairs from the generator before its fixes;
# results/pilot2-f* hold the pilot on pairs from the fixed generator.
PILOT_SEED := 20261211
MAIN_SEED := 20261212
# Part 5's pairs come from consistent.py, the generator whose sound copies show no unplanned
# conflict, with their own seed; part 5 has its own folder and report.
PART5_SEED := 20261216
PART5 = results/part5
FILLERS ?= 4
N ?= 96
PILOT = results/pilot2-f$(FILLERS)
MAIN = results/main
DIR ?= $(MAIN)
ARMS ?= open guided walk walk-map
# Part 4's folders (results/part4*) hold refine.py's runs, and part 5's folder its own runs, which
# the part 1 report does not read.
RUNS = $(filter-out results/part4% results/part5%,$(patsubst %/pairs.jsonl,%,$(wildcard results/*/pairs.jsonl)))
# Part 4's report is rebuilt only once it is committed, so never while its run is unfinished.
PART4 = $(shell git ls-tree --name-only HEAD results/part4/report.md 2>/dev/null)
PART5_REPORT = $(shell git ls-tree --name-only HEAD $(PART5)/report.md 2>/dev/null)

.PHONY: test lint pairs pairs-main pairs-part5 run send-pilot send-main send-claude check-settings reproduce \
	recount

lint:
	$(PY) -m ruff check src tests scripts
	$(PY) -m ruff format --check src tests scripts

test: lint
	$(PY) -m pytest

pairs:
	$(RUN) pairs --n 12 --seed $(PILOT_SEED) --fillers $(FILLERS) --prefix pilot- \
		--out $(PILOT)/pairs.jsonl

pairs-main:
	$(RUN) pairs --n $(N) --seed $(MAIN_SEED) --fillers $(FILLERS) --prefix main- \
		--out $(MAIN)/pairs.jsonl

pairs-part5:
	$(RUN) pairs --n 96 --seed $(PART5_SEED) --fillers 12 --prefix part5- --consistent \
		--out $(PART5)/pairs.jsonl

# Checks the run plan for DIR against its log and counts the calls still missing. Sends nothing.
# DIR is the main run unless set, which is complete, so a bare `make run` reports 0 missing. For a
# Claude model's run, add MODEL=<full model id>, e.g. DIR=results/claude-haiku-5-5.
run:
	$(RUN) run --pairs $(DIR)/pairs.jsonl --log $(DIR)/log.jsonl --arms $(ARMS) \
		$(if $(MODEL),--claude $(MODEL))

# The two targets below send requests to the Ollama server at localhost:11434, one at a time, and
# unload the model after every four requests and every reviewer. Start the server with
# OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_CONTEXT_LENGTH=4096; qwen3.5:4b takes
# 4.0 GB when loaded and grows with every request until unloaded (to 6.1 GB within 12 requests).
# A pair needs 13 calls, plus up to one judge call for each link the model maps that is not planted.
send-pilot:
	$(RUN) run --pairs $(PILOT)/pairs.jsonl --log $(PILOT)/log.jsonl --arms $(ARMS) --send --unload

send-main:
	$(RUN) run --pairs $(MAIN)/pairs.jsonl --log $(MAIN)/log.jsonl --send --unload

# Sends the missing calls of DIR to the Claude model MODEL (a full model id) through Claude's
# command-line tool at TOOL, one at a time, as part 3 of PREDICTIONS.md registers them. The run
# stops at the first call that returns an error, a usage or rate limit included. DIR must be set,
# so that a Claude run never writes to the default folder, the small model's main run.
send-claude:
	$(if $(and $(MODEL),$(TOOL)),,$(error set MODEL and TOOL))
	$(if $(filter file,$(origin DIR)),$(error set DIR to the run's folder))
	$(RUN) run --pairs $(DIR)/pairs.jsonl --log $(DIR)/log.jsonl --arms $(ARMS) \
		--claude $(MODEL) --tool "$(TOOL)" --send

# Reads the three links each of the twelve settings can show in each design kind with the judge of
# claude-haiku-5-5, before the eight settings of settings2.json are used. With TOOL set it makes
# the missing calls, one at a time; without, it sends nothing and rebuilds the table from the log.
check-settings:
	$(PY) -m skill_vs_harness.settings_check --out results/settings-check \
		$(if $(TOOL),--tool "$(TOOL)" --send)

reproduce:
	$(PY) -m skill_vs_harness.report $(RUNS) --figures figures
	$(PY) -m skill_vs_harness.settings_check --out results/settings-check
	$(if $(PART4),$(PY) -m skill_vs_harness.refine_report --dir results/part4)
	$(if $(PART5_REPORT),$(PY) -m skill_vs_harness.part5_report --dir $(PART5))

# Recounts the registered results from the raw call logs with scripts/recount.py, which shares no
# code with the package, and compares them with each run's summary.json.
recount:
	$(PY) scripts/recount.py
