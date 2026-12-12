# ADP_flexible_Roboterzelle
Theory &amp; practice: investigation and implementation of localization methods for reconfigurable robot cells.
# Localization in modular robot cells

This repository contains the software implementation, the project documentation and the evaluation scripts of our group work on position and topology detection of mechatronic modules. The LaTeX source of the written thesis lives on the branch `latex-ausarbeitung`. 

## Project focus
The goal of the work is the investigation, evaluation and **practical implementation** of various localization technologies for use in a flexible, modular laboratory robot cell (approx. 5x5 meters). Among others, the following are considered:
* **optical marker detection:** 
* **Topological detection:** short-range localization at mechanical interfaces (e.g. Near Field Magnetic Positioning).
* **UBW detection:**

## Repository structure
The project is strictly separated into documentation and code components:

### Documentation
* `/doc/project_docs` - The technical project documentation as Markdown (see below).
* `/doc/auswertung` - Evaluation reports of calibration and measurement runs (written by `tools/handeye_offline_cv4/`).
* `/auswertung` - Evaluation scripts, CSVs, figures and tables of all experiments in the thesis (one folder per experiment, see [`auswertung/README.md`](auswertung/README.md)). Raw measurement data are not in the repo; path via `ADP_MESSDATEN` (default `~/ADP/messdaten`).

### Implementation (source code)
* `/src/tagloc` - AprilTag localization: calibration, detection, coordinate systems.
* `/src/vision_server` - The vision system (OPC 40100 + Part 10) including the cell's server
  (`server.py`), discoverability (`discovery/`) and the vendored nodesets (`nodesets/`).
* `/src/ua_program` - Basic implementation of OPC UA programs (spec Part 10).
* `/src/jobs` - Inspection job `calibrate.py`, which the vision server starts as a subprocess.
* `/deploy` - Template of the systemd unit `opcua-server.service` for the Pis, including deployment instructions.
* `/tools` - Print sheets for tags and boards, synthetic test scenes.
* `/config` - Tag map (cell layout), versioned.
* `/data` - Calibration files and recordings. Only selected files are versioned (see [`code/cell-tools-tests.md`](doc/project_docs/code/cell-tools-tests.md)).
* `/tests` - `PYTHONPATH=src python3 -m unittest discover -s tests -t .`

## Technical documentation

The documentation has two levels:

1. **Start here: short documentation of the current code.** Written for people who want to understand
   and use the code (team members, reviewers of the thesis). It describes only the current state on `main`.
2. **In-depth documents.** Concepts, full references, test instructions, work plans and audits. Most of
   them were written while developing with AI agents and also contain history and decisions. Read them
   when you need the details of one topic.

### 1. Start here

| Document | Purpose |
| --- | --- |
| [`doc/project_docs/README.md`](doc/project_docs/README.md) | **Entry point**: map of the documentation, components, folders |
| [`doc/project_docs/layers.md`](doc/project_docs/layers.md) | **Layer 1 and Layer 2 in brief**, with links to the code documents |
| [`doc/project_docs/usage/installation.md`](doc/project_docs/usage/installation.md) | **Installation**: vision Pi, Part 10 program, webskillcomposition |
| [`doc/project_docs/usage/quickstart.md`](doc/project_docs/usage/quickstart.md) | **Quickstart**: minimal copy-paste examples |
| [`doc/project_docs/code/README.md`](doc/project_docs/code/README.md) | Code overview: which parts exist, how they connect, system picture, where each part is described |
| [`doc/project_docs/interfaces/vision-server-interface-short.md`](doc/project_docs/interfaces/vision-server-interface-short.md) | **OPC UA interface of the vision server, short**: addresses, jobs, methods, results |
| [`doc/project_docs/topics/vision-system.md`](doc/project_docs/topics/vision-system.md) | **Vision server operation**: start, configuration (env variables), watchdog, known limitations |
| [`doc/project_docs/code/`](doc/project_docs/code/) | Code reference per area (library, vision server, tools/tests, webskillcomposition parts) |

### 2. In-depth documents

| Document | Purpose |
| --- | --- |
| [`doc/project_docs/interfaces/vision-server-interface.md`](doc/project_docs/interfaces/vision-server-interface.md) | Full OPC UA interface reference for the backend (OPC 40100), including pitfalls and details per method |
| [`doc/project_docs/interfaces/part10-program-interface.md`](doc/project_docs/interfaces/part10-program-interface.md) | Part 10 program and mDNS: the generic operator interface of the cell and discoverability on the network |
| [`doc/project_docs/topics/apriltag-localization.md`](doc/project_docs/topics/apriltag-localization.md) | AprilTag localisation for maintainers: code map, data flow, conventions, maintenance recipes |
| [`doc/project_docs/topics/apriltag-reference.md`](doc/project_docs/topics/apriltag-reference.md) | Overview of the AprilTag functions and file formats, linked to the code reference |
| [`doc/project_docs/topics/vision-system-integration.md`](doc/project_docs/topics/vision-system-integration.md) | Integration of the vision Pis (OPC 40100) into webskillcomposition: blocker status, signal path, risks, plan vs. built |
| [`doc/project_docs/analyses/`](doc/project_docs/analyses/README.md) | Analyses of past problems: what was tried and measured (camera and detector, calibration runs) |
| [`doc/project_docs/work-plans/`](doc/project_docs/work-plans/README.md) | Work plans of all features (planning, decisions, status) |
| [`doc/project_docs/work-plans/legacy-cell.md`](doc/project_docs/work-plans/legacy-cell.md) | Clean-up audit of this repo: dead code, duplications, stopgap solutions, guidelines, test gaps |
| [`doc/project_docs/work-plans/legacy-wsc.md`](doc/project_docs/work-plans/legacy-wsc.md) | Clean-up audit of our share of webskillcomposition, plus the world-tag chain across both repos |
| [`doc/project_docs/work-plans/legacy.md`](doc/project_docs/work-plans/legacy.md) | What is still in there and why, and when it will be removed |
