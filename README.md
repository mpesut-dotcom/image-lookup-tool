# Image Lookup Tool

A lightweight Flask web app for quickly searching and downloading images by numeric code.

## Features

- **Code-based search** — Enter comma-separated numeric codes to instantly find matching images
- **Smart matching** — Searching `1` finds both `1 Palm Tree_LR.jpg` and zero-padded `001` variants, with a warning only when multiple results exist
- **Image preview** — Click any thumbnail for a full-size lightbox view
- **Individual downloads** — Download any single image directly
- **Group management** — Save search results as named groups
- **Bulk ZIP download** — Download all images in a group as a single ZIP file

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

## How It Works

Images are stored in the `slike/` folder. The app extracts numeric codes from two filename formats:

| Format | Example | Extracted Code |
|---|---|---|
| IdeaCard format | `IdeaCard_512x768_72dpi_107.jpg` | `107` |
| Named format | `1 Palm Tree_LR.jpg` | `1` |

## Tech Stack

- Python / Flask
- Vanilla JavaScript (no framework dependencies)
- HTML5 / CSS3
