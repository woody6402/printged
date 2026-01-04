# genGedLinkList_5

Generate an HTML link list from a GEDCOM file with optional filters for birth years and places.

This tool is useful for genealogy projects where you want a **filtered, clickable overview of persons** from a GEDCOM file (e.g. exported from MyHeritage, Gramps, etc.).

---

## Features

- Parse standard **GEDCOM** files
- Filter persons by **birth year range**
- Filter persons by **place (substring match)**
- Generate a **self-contained HTML file**
- Multiple place filters supported

---

## Requirements

- Python **3.8+**
- No external dependencies (standard library only)

---

## Installation

Clone the repository:

```bash
git clone https://github.com/yourusername/genGedLinkList_5.git
cd genGedLinkList_5
```

(Optional but recommended)

```bash
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
# or
.\.venv\Scripts\activate  # Windows
```

---

## Usage

```bash
genGedLinkList_5.py [-h] [--from-year FROM_YEAR] [--to-year TO_YEAR]
                    [-o OUTPUT] [--ort ORT]
                    gedcom
```

### Positional Arguments

| Argument | Description |
|--------|-------------|
| `gedcom` | Input **GEDCOM** file |

### Options

| Option | Description |
|------|-------------|
| `-h`, `--help` | Show help message and exit |
| `--from-year FROM_YEAR` | Show only persons born **from this year onward** (inclusive) |
| `--to-year TO_YEAR` | Show only persons born **up to this year** (inclusive) |
| `-o OUTPUT`, `--output OUTPUT` | Output HTML file (default: `out.html`) |
| `--ort ORT` | Place filter (substring). Can be specified multiple times |

---

## Examples

### Basic usage

```bash
python genGedLinkList_5.py family.ged
```

### Filter by birth year range

```bash
python genGedLinkList_5.py family.ged \
  --from-year 1800 \
  --to-year 1900
```

### Filter by multiple locations

```bash
python genGedLinkList_5.py family.ged \
  --ort Baden \
  --ort Wien
```

### Full example

```bash
python genGedLinkList_5.py family.ged \
  --from-year 1700 \
  --to-year 1850 \
  --ort Baden \
  --ort Wien \
  --output personen.html
```

---

## Output

The script generates an **HTML file** containing:

- A list of persons matching the filters
- Names, dates, and places (if present in GEDCOM)
- Clickable structure suitable for browsing or archiving

You can open the output file directly in any web browser.

---

## Notes

- Place filtering uses **substring matching** (case-insensitive)
- Missing or malformed dates are skipped gracefully
- Designed for **readability**, not GEDCOM modification

---

## License

MIT License

---

## Contributing

Pull requests and improvements are welcome.
Please open an issue first if you plan major changes.

---

## Author

Created for historical and genealogical research projects.
