# Changelog

## 2.7.6

Changes since 2.7.1.

- Grids docked on an inset connector are treated as docked ships. Applies to locked inset pairs and to unlocked inset connectors within 3 m of each other. Config: `insetIsDocked` (default `true`).
- Irrigation Systems are switched off and their ice is returned to storage while no farm plot on the base has a living crop. They switch back on when a crop is planted. No effect if no farm plots are found. Config: `irrigationAuto` (default `true`).
- The home container must have a conveyor connection to a working assembler or refinery. Otherwise another container is chosen. Results are cached and refreshed every 150 cycles.
- `reset` also clears the home container.
- New argument `release`: turns conveyor pull back on for generators, reactors and assemblers, switches irrigation systems on, removes `(xx%)` from container names, then pauses the script. Runs over several ticks.
- Programmable Block info shows the home container, the number of assemblers without a conveyor connection to it, and the number of inset-docked grids.
- New warning: assemblers present but none connected to the home container.
- Added `build.py`: Python build with the same output rules as `build.ps1`. `--members` also shortens the script's own field and method names.
