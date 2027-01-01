name: Update 99p Kindle Deals

on:
  schedule:
    # Runs daily at 08:00 UTC
    - cron: "0 8 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run deals updater
        run: python scripts/update_deals.py

      - name: Commit updated deals.json
        run: |
          if [ -n "$(git status --porcelain deals.json)" ]; then
            git config user.name "github-actions[bot]"
            git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
            git add deals.json
            git commit -m "Update deals.json"
            git push
          else
            echo "No changes to deals.json"
          fi