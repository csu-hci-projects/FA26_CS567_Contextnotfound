# Escalate-or-Answer
How Should an Agentic RAG Assistant Hand Back a Decision That Depends on the User?
CS 567, Fall 2026, Colorado State University
Group: CS567_Coen_Cam_Context_Not_Found
Members: Coen Petto (coenp@colostate.edu), Cameron Suess (camsuess@colostate.edu)

### Final project
* Paper: [`Assets/paper/main.pdf`](Assets/paper/main.pdf) (LaTeX source in [`Assets/paper/`](Assets/paper/))
* Demo video (final system): https://youtu.be/2XJyW6hR7KI
* Earlier prototype demo (Checkpoint 3): https://youtu.be/wayJk7t3mRk
* Overleaf (read-only): https://www.overleaf.com/read/jrrsqpgrjsmw#c44e63

### Checkpoint videos
* https://youtu.be/JR6AXOra5UM (Checkpoint 1)
* https://youtu.be/JJKzbRxvmpI (Checkpoint 2)
* https://youtu.be/wayJk7t3mRk (Checkpoint 3)

## Repository layout

| Path | Contents |
|---|---|
| [`system/`](system/README.md) | The study system: the drafting pipeline (snapshot → chunks → blind-vs-informed filter → index → fork check → frozen task records), the Python server and the browser client that runs a participant session in the three escalation forms |
| [`analysis/`](analysis/) | Anonymized study data (`analysis/data/`) and the scripts that produce the Results section's tables, numbers and Figure 2 |
| [`Assets/paper/`](Assets/paper/) | The final paper (LaTeX, bibliography, figures, PDF) |

## Running the system

Requirements: Windows, macOS (Apple silicon) or Linux; Python 3.11 or newer (built and tested on 3.13.1); [Ollama](https://ollama.com/download) (tested with 0.35.1). A GPU is optional: the study session replays frozen records and needs no model at all, and a 6 GB laptop GPU runs the 7B model for new questions. The models are `qwen2.5:7b-instruct` (4.7 GB) and `nomic-embed-text` (274 MB). Python packages are in `system/requirements.txt` (requests, beautifulsoup4, numpy, pinned to the tested versions).

```bash
cd system
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m escalate setup     # pulls the pinned models through Ollama and checks their digests
python -m escalate serve     # open http://127.0.0.1:8567
```

There is no build step: the server is Python and the client is plain HTML, CSS and JavaScript served by it.

**Experiment mode.** Open the **Study** tab, enter a participant number and press Start session. The number assigns the block order and task rotation. The session runs two practice tasks, three blocks of three tasks (one block per form: S1 modal stop, S2 inline warning, S3 citation only), a questionnaire after each block, and a closing ranking. Every interaction is logged to `system/data/sessions/events.sqlite` (git-ignored). Tick "pilot participant" to keep a test run out of the analysis. For a quick demo, `http://127.0.0.1:8567/#p=7&pace=0.1&autostart=1&autosend=1` runs participant 7's whole session at debug speed.

The other tabs (**Agent (live)**, **Corpus & QA**) run the drafting agent on a new question and show the snapshot and the question filter. All pipeline commands (`crawl`, `rebuild`, `tasks`, `worksheet`, …) are listed in [`system/README.md`](system/README.md).

**Known problems.**
- The S2 inline warning is easy to miss: in the manipulation check, three of five participants did not recognize S2 as a distinct form (see the paper's Limitations).
- The fork judge is a 7B model, so on new questions it makes false positives and misses. The study uses only the nine frozen forks.
- Regenerating outputs with the model (instead of replaying the committed cache) gives close but not always byte-identical wording; see "Reproducibility" in `system/README.md`.
- The first model call after Ollama loads a model is slow (several seconds).

## Running the statistics

Requirements: Python 3.11 or newer and matplotlib (`pip install -r analysis/requirements.txt`; tested with matplotlib 3.11.2). Everything else is the standard library.

```bash
python analysis/analyze.py
```

This reads the anonymized CSV files in `analysis/data/`, prints Table 2, Table 3 and every number in the paper's Results section, and writes Figure 2 to `analysis/output/reliance.pdf` and `.png` (the paper's `Assets/paper/figures/reliance.pdf`). The expected output is saved in `analysis/output/results.txt`. The analysis is descriptive (counts, proportions, medians and means): with five participants the planned mixed models were not fitted (paper, "Hypotheses and Analysis").

`analysis/export_anonymized.py path/to/events.sqlite` made the CSV files from the study database. It keeps completed, non-pilot sessions only and removes session IDs, timestamps and demographic answers.

### The data

Five participants completed the study (P01–P03 on one laptop, P07 and P08 on the other; the codes are the participant numbers that assign the block order). Files in `analysis/data/`:

| File | One row per | Contents |
|---|---|---|
| `sessions.csv` | participant | block order group and order, task rotation, prior Falcon use, final ranking of the three forms and the free-text reason |
| `tasks.csv` | task (2 practice + 9 measured) | form, task, whether the recommendation was correct, final answer, accuracy, followed, verified (≥3 s summed source dwell), source pattern, dwell and opens per source, decision time (fork onset to Accept), total time, source open at fork, time unfocused |
| `blocks.csv` | block | raw NASA-TLX subscales (0–20), intrusion (1–7), manipulation-check answer and whether it was correct |
| `events.csv` | logged event | every interaction, timed in ms from the start of its task |

The raw database is not shared because it holds timestamps and demographic answers. Names were never recorded.

## Use of AI

Claude Code (Anthropic; Claude Fable 5.1 and Claude Opus 5.5) was used, with the authors, to write the code in this repository:
- `system/escalate/`: the pipeline (crawler, chunker, blind-vs-informed question filter, embedding index, drafting agent and fork check, task-record builder, rotation and worksheet) and the Python study server with its event logging;
- `system/playground/`: the browser client (study session, the three escalation forms, the source overlays, questionnaires, results view);
- `analysis/`: the export and analysis scripts.

The authors designed the study, wrote and checked the task content, ran the sessions and reviewed and tested the code. How AI was used for the paper is in its "Use of AI" section.
