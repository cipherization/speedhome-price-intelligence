# SPEEDHOME Property Price Intelligence App

A web app that automatically scrapes rental listing data from SPEEDHOME.com and presents it as an interactive price intelligence dashboard.

## Features

- **Smart Search**: Type an area name (autocomplete suggestions) or paste a SPEEDHOME URL directly
- **Price Summary Table**: Per room type stats — unit count, average, median, mode, fair price (trimmed mean), min/max, avg sqft
- **All Listings Table**: Full unit list with filters by room type, furnish status, and price range
- **Rent Type Coverage**: Shows availability of daily/monthly/yearly rental data
- **Price Chart**: Bar chart comparing avg vs median per room type
- **Export**: Download as Excel (.xlsx, multi-sheet) or CSV — filename includes area and date
- **Mobile Responsive**: Tables scroll horizontally on small screens

## Tech Stack

- **Python 3.11+**
- **Streamlit** — UI framework
- **requests + BeautifulSoup4** — HTML scraping (no headless browser needed; SPEEDHOME is SSR)
- **pandas** — data processing
- **openpyxl** — Excel export

## How It Works

SPEEDHOME uses Next.js with server-side rendering, meaning listing data is embedded directly in the HTML — no JavaScript execution required. The scraper fetches pages with a standard HTTP GET, parses listing cards using CSS selectors and regex, and handles pagination automatically (up to 5 pages by default).

Scraping behavior:
- 1.5 second delay between requests
- Only accesses `/rent/*` paths (explicitly allowed in SPEEDHOME's robots.txt)
- No login required, only public pages

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deployment

Recommended: [Streamlit Community Cloud](https://streamlit.io/cloud)

1. Push to GitHub
2. Connect repo at share.streamlit.io
3. Set main file as `app.py`

**Note on cloud deployment**: Some cloud platforms use IP ranges that may be rate-limited by SPEEDHOME. If data fails to load after deployment, the workaround is to scrape locally, save results to a JSON file in the repo, and load from that file as fallback.

## Project Structure

```
speedhome-app/
├── app.py          # Streamlit UI
├── scraper.py      # HTTP fetching + HTML parsing
├── processor.py    # Statistics calculation
├── exporter.py     # Excel/CSV export
├── areas.py        # Area name list for autocomplete
└── requirements.txt
```

## Data Fields

Each listing includes:
- Title, Property Name, Area
- Room Type (Studio, 1BR, 2BR, 3BR, etc.)
- Monthly Price (RM), Yearly Price (RM)
- Size (sqft)
- Furnish Status (if available on listing card or detail page)
- Bathrooms, Parking
- Direct link to SPEEDHOME listing
