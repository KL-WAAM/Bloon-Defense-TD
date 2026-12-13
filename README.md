# Bloon Defense TD — Mesa AI Case Study

A Python-based tower defense simulation inspired by Bloons Tower Defense. The project uses **Mesa** to model the game environment and compares a greedy tower-placement strategy against random placement across multiple map layouts.

## Project objectives

- Build an interactive tower defense simulation.
- Model bloons moving along a route and towers attacking them.
- Allow manual tower placement and simulation controls.
- Implement a greedy AI strategy for selecting tower locations.
- Compare the AI strategy with random tower placement across different maps.
- Evaluate performance using pops, leaks, hits, and turns.

## Features

- Three map layouts: Single File, Clustered, and Spaced.
- Five bloon types: Red, Blue, Green, Yellow, and Pink.
- Manual tower placement with a limited starting budget.
- Play, pause, step, and reset controls.
- Greedy AI tower placement.
- AI-versus-random comparison.

## Technologies

- Python
- Mesa
- HTML Canvas / browser-based interface
- Python standard library

## How it works

The game is represented by a custom Mesa model. Bloons progress along the map route, while placed towers attack bloons within range. The player can place towers manually or use the greedy placement strategy.

The greedy strategy evaluates candidate tower locations using route coverage, prioritising locations that cover previously uncovered route positions. It is a heuristic strategy, not a trained machine-learning model or reinforcement-learning agent.

## Experimental comparison

The project compares one greedy-AI run with ten random-placement trials for each map.

| Map | AI pops | Random average pops | AI leaks | Random average leaks |
|---|---:|---:|---:|---:|
| Single File | 5 | 3.70 | 0 | 1.30 |
| Clustered | 5 | 2.60 | 0 | 2.40 |
| Spaced | 5 | 2.40 | 0 | 2.60 |

These results apply to the tested maps and simulation settings; they do not establish that the greedy strategy will outperform random placement in every configuration.

## Requirements

Python 3.10 or later is recommended.

```powershell
pip install -r requirements.txt
```

## Run the project

From the project directory:

```powershell
python app.py
```

Open this address in your browser:

```text
http://127.0.0.1:8765
```

Stop the server with `Ctrl+C`.

## Repository structure

```text
Bloon-Defense-TD/
├── outputs.zip/
├── app.py
├── supporting Python modules used by app.py
├── requirements.txt
├── README.md
├── .gitignore
└── Bloon_Defense_TD_AI_Case_Study_Report.docx
```

Include supporting Python modules that are part of the working application. Do not upload `.venv/`, `__pycache__/`, or backup copies.

## Screenshots

Place your screenshots in the `screenshots/` folder. You can display one in this README with:

```markdown
![Game dashboard](screenshots/dashboard.png)
```

## Report

The full case-study report is included as `Bloon_Defense_TD_AI_Case_Study_Report.docx`.
