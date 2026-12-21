# Tooling log

One line each time the engine or its tools blocked, misled or forced a workaround.
- Changing a component's fields and calling `build_game` keeps the old schema in the open project: scenes then save the old field names and the game refuses to load them ("Unknown or invalid gameplay component or field", without saying which). Restarting the editor fixes it. ~5 min.
