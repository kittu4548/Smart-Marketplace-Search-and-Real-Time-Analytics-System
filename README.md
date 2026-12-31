# Smart Marketplace Search and Real Time Analytics System

> **Project status:** Academic local prototype  
> **Documentation refreshed:** December 31, 2026

NexaMarket is a Streamlit-based marketplace prototype for exploring catalogue search, inventory updates, duplicate-listing review, activity analytics, and algorithm benchmarks. It uses a local SQLite database and synthetic demonstration data.

## Features

- **Overview:** catalogue totals, available stock, activity counts, and featured listings.
- **Smart Search:** keyword relevance scoring with category and maximum-price filters.
- **Catalogue Manager:** browse products, add listings, update price/stock, and inspect version history.
- **Duplicate Review:** generate possible duplicate-title pairs using Jaccard similarity for human review.
- **Analytics:** inspect event types, distinct visitors, popular products, and latency percentiles.
- **Algorithm Lab:** compare a linear price-range scan with binary-search boundaries over a sorted price array.

## Technology

Python, Streamlit, SQLite, pandas, NumPy, and Plotly.

## Requirements

- Python 3.10 or newer
- pip

## Run locally

### Windows PowerShell

```powershell
git clone https://github.com/kittu4548/market-place.git
cd market-place
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

### macOS / Linux

```bash
git clone https://github.com/kittu4548/market-place.git
cd market-place
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit normally starts at http://localhost:8501.

## Database and sample data

The app stores data in `marketplace.db` next to `app.py`. On first launch, if the product and event tables are empty, it seeds a demonstration catalogue of 1,000 synthetic products and sample activity events.

**Important:** the sample data is fictional. This is a local academic prototype, not a production commerce system. Back up the database before manually changing or replacing it.

## Project structure

```text
market-place/
├── app.py
├── marketplace.db
├── requirements.txt
├── README.md
└── CHANGELOG.md
```

## Known prototype limitations

- Search uses a lightweight token-overlap score, not a production search engine.
- Duplicate review compares a limited sample of catalogue titles and only proposes candidates; it does not delete records.
- The Algorithm Lab demonstrates query-time trade-offs. Sorting/index construction is a separate preprocessing cost and should be measured for a fair end-to-end benchmark.
- Event data is generated locally; it is not a live customer event stream.
- There is no payment processing, authentication, order fulfilment, or production security layer.

## Academic use

Use the Algorithm Lab and Analytics pages to demonstrate algorithmic trade-offs and data-system measurements. Benchmark results depend on the local machine, dataset size, and whether preprocessing costs are included.
