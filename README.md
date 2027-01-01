# 99p Kindle Deals Tracker

A lightweight, modular GitHub Pages web app for filtering UK 99p Kindle deals by genre, rating, and wishlist/read status, paired with a daily GitHub Action.

## Files Included
- `index.html`, `styles.css`, `app.js` — Modular front-end dashboard with light/dark/system theme toggle, genre & rating filters, wishlist/read tracking, Add Deal modal, and JSON import/export.
- `deals.json` — Deal feed loaded automatically by the web app when hosted on GitHub Pages (ships with sample data).
- `scripts/update_deals.py` — Daily Python script to fetch Amazon UK 99p deals and write `deals.json`.
- `.github/workflows/update-deals.yml` — GitHub Actions workflow scheduled daily at 08:00 UTC.
- `requirements.txt` — Python dependencies for the workflow.

## Setup on GitHub (5 minutes)
1. **Create a new repository** on GitHub (e.g. `kindle-99p-tracker`).
2. **Upload all files** from this folder, keeping the `.github/workflows/` and `scripts/` directory structure intact.
3. **Enable GitHub Pages:**
   - Go to **Settings -> Pages**.
   - Under **Build and deployment**, select **Deploy from a branch** -> `main` -> `/ (root)` -> **Save**.
4. **Enable Actions write permissions (if needed):**
   - Go to **Settings -> Actions -> General -> Workflow permissions**.
   - Select **Read and write permissions** and click **Save**.
5. **Run it once manually:**
   - Go to the **Actions** tab, click **Update 99p Kindle Deals**, and click **Run workflow**.

## Note on Amazon Scraping
Amazon actively rate-limits and uses CAPTCHAs on automated requests from cloud IPs (including GitHub Actions runners). If a run gets blocked or returns no deals, `scripts/update_deals.py` safely leaves your existing `deals.json` untouched so your site stays working. You can also import a `deals.json` file manually at any time using the **Import JSON** button in the app.
