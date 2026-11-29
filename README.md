# Smart Marketplace Search and Real-Time Analytics System

A local Streamlit prototype for the Algorithm Engineering for Data Systems project.

## Requirements
- Python 3.10 or newer
- Windows, macOS, or Linux

## Run on Windows (PowerShell)
```powershell
cd smart_marketplace
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run on macOS/Linux
```bash
cd smart_marketplace
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The application creates `marketplace.db` automatically and seeds 1,000 synthetic products and sample events on first run. All data is fictional.

## Pages
- Overview: catalogue and activity summary
- Smart Search: keyword search with price/category filters and ranking
- Catalogue Manager: add/update products and inspect version history
- Duplicate Review: find near-duplicate title candidates
- Analytics: event activity, unique visitors and latency percentiles
- Algorithm Lab: compare linear and sorted range search

This is an academic local prototype, not a production commerce system. It does not process payments or use real customer data.
