# How do I make a cut list from a Blender model?

**New Year's Special: the first person to claim [Cabinet Cut List and Nesting](https://tanglement.ai/cabinet-cut-list-and-nesting/?utm_source=github&utm_medium=readme&utm_campaign=nye) gets it free (normal price $89). One free copy of each of our other downloads: [tanglement.ai/first-one-free](https://tanglement.ai/first-one-free/?utm_source=github&utm_medium=readme&utm_campaign=nye)**

**Pictures, the free download and the workshop PDF edition: [Cut List for Blender](https://tanglement.ai/cut-list-for-blender/?utm_source=github&utm_medium=readme&utm_campaign=places-1231).**

**Cut List Table** is a free add-on for Blender 5.2 and later. It lists every part of your model with quantity, length, width, thickness and material, on screen and as a CSV file.

![The table the add-on wrote for a seven-part cabinet: parts, quantity, length, width, thickness and material](docs/cut-list-table.png)

## Install

1. Download `cut_list_free-1.0.0.zip` from the [latest release](../../releases/latest). Do not unzip it.
2. In Blender: Edit > Preferences > Get Extensions, open the arrow menu, choose **Install from Disk** and pick the zip.

## Use

1. Model each board as its own object at real size, with a material named after what you buy.
2. Press `N` in the 3D view and open the **Cut List** tab.
3. Choose millimeters, centimeters or inches and a folder, then press **Make cut list**.
4. Open `parts.csv` in any spreadsheet.

## Limits

- It lists visible mesh objects, measured after their modifiers. Objects displayed as wire or bounds are left out.
- A part needs thickness: a flat plane is not listed.
- It makes the list only: no drawings, board layouts or PDF.

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). Copyright 2026 Tanglement. Questions: support@tanglement.ai

AI-Assisted. Created by a professional software engineer with AI assistance.

---

[Cut List for Blender on tanglement.ai](https://tanglement.ai/cut-list-for-blender/?utm_source=github&utm_medium=readme&utm_campaign=traffic-1229); the paid version ($15) adds a workshop PDF with dimensioned views, part drawings, board layouts with numbered cuts and a shopping list.
