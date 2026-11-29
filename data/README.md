# Recipe data

The application does not bundle or download a production recipe dataset. Obtain
one only after reviewing its license and redistribution terms, then import a
local CSV. Rows without titles and exact normalized duplicate recipes are skipped
by preprocessing. Common leading ingredient quantities and units are parsed where
possible; unavailable amounts remain unknown.

```powershell
Set-Location backend
python ..\scripts\import_dataset.py C:\path\to\licensed-recipes.csv
```

For the small, explicitly labeled development fixture, import it separately:

```powershell
Set-Location backend
python ..\scripts\import_dataset.py ..\data\sample\sample_recipes.csv --sample
```

The sample is not included in production imports and is marked in the UI. To
replace rows of the same kind (sample or production), use `--replace`. Raw and
processed datasets should remain local and are excluded from version control.
Missing fields and quantities remain unknown; importing the sample does not
silently replace an absent real dataset.
