# Dataset, source, and privacy notes

PantryPilot does not bundle, download, or redistribute RecipeNLG or any other recipe
collection. Obtain a CSV yourself from a source whose terms permit your intended use;
the RecipeNLG-compatible format is supported, not a license grant. Check the dataset's
current license, attribution requirements, permitted commercial use, and redistribution
restrictions directly with its publisher before importing or sharing derived content.

To import, keep the CSV outside the repository and run
`python ..\scripts\import_dataset.py <path-to-file>` from `backend/`. The importer accepts
local files only, maps common title/ingredient/instruction columns, skips rows without
titles and exact normalized duplicate recipes, and parses common leading amounts/units
when possible. Other quantities stay unknown. Rows from an actual import are marked
non-sample; importing does not silently insert sample recipes.

Imported recipe text remains local unless you explicitly submit recipe/pantry details to
the optional Gemini endpoint. The app does not fetch live food prices, verify nutrition,
or guarantee allergen safety from incomplete source ingredient lists.
