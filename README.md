# Party Stash

A mobile-first D&D inventory. GitHub Pages serves the interface and item catalog. A privately owned Google Apps Script reads and writes the configured spreadsheet's `Party Stash` tab. Players use the Pages URL without signing in.

Active tabs check for updates every few seconds and immediately after a change or when returning to the page. The website sends each change to Google Sheets and waits for confirmation before reporting success. The script serializes website changes and clears the item's cells when the last unit is used. If an existing row includes a numeric total estimate, the script adjusts that estimate proportionally. It leaves the Coin Ledger outside the app.

Each use or addition through the website is saved together with an entry in the `Inventory Log` tab. Entries record Taipei time, action, item, category, and quantities. The log starts at deployment and covers actions taken through the app.

## Deploy

1. Create a standalone project in Google Apps Script using an account with edit access to the inventory spreadsheet.
2. Copy `backend/Code.gs` into the editor and save. Under **Services**, add **Google Sheets API** with identifier `Sheets`. Under **Project Settings → Script Properties**, set `STASH_SPREADSHEET_ID` to the ID from the spreadsheet URL. Create an `Inventory Log` tab with `Time (Taipei)`, `Action`, `Item`, `Category`, `Quantity changed`, and `Quantity after` in A1:F1. Run `doGet` once and grant the script its Google Sheets permission.
3. Choose **Deploy → New deployment → Web app**. Select **Execute as me** and **Who has access → Anyone**.
4. Set `inventoryEndpoint` in `docs/config.js` to the deployment's `/exec` URL. In the GitHub repository, enable Pages from `main` and `/docs`.

The public endpoint accepts list, add, and use operations for the configured stash. Anyone with the website URL can perform these actions. Stock edits use columns A through F of `Party Stash`, with row 4 as its header. The frontend displays the name, category, quantity and effects or notes.

## Rules sources

Loot search covers items already in the stash and 2024 equipment and magic-item records from [Open5e](https://open5e.com/api-docs/) for `srd-2024`, plus the titles in the official [2024 Dungeon Master’s Guide item index](https://www.dndbeyond.com/magic-items?filter-source=146). Open rules results fill in the description. A rulebook reference opens a description field and links to the official item page. The full [2024 Player’s Handbook equipment chapter](https://www.dndbeyond.com/sources/dnd/phb-2024/equipment) is linked in the app. Players can also enter campaign loot manually.

This work includes material from the System Reference Document 5.2.1 by Wizards of the Coast LLC, available at [D&D Beyond](https://www.dndbeyond.com/srd). That material is licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The app uses excerpts and summaries in place of full entries. Open5e provides the structured extraction.

To regenerate the index, export the `items` and `magicitems` records using Open5e API v2 with `document__key__in=srd-2024` and follow the `next` links. Save the two result arrays as `items.json` and `magicitems.json`. Add the official magic item index as `dmg-index.json` with `name`, `type` and `link` fields to include its rulebook references. Run `python scripts/build_catalog.py <export-directory> docs/catalog.json`.
