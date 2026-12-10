# 💗 GlowMetrics

### Sephora Dataset Analysis — Skincare & Makeup

GlowMetrics is an interactive exploratory data analysis project built around the **Sephora product dataset**. It compares the Skincare and Makeup catalogs across pricing, brands, ratings, ingredients, and product attributes.

> **Dataset snapshot:** March 2023<br>
> **Built with:** Python · Streamlit · Pandas · NumPy · Plotly

---

## Table of Contents

- [Project Goals](#project-goals)
- [Dashboard Features](#dashboard-features)
- [Dataset Files](#dataset-files)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Using the Dashboard](#using-the-dashboard)
- [Methodology and Limitations](#methodology-and-limitations)
- [Technology Stack](#technology-stack)

## Project Goals

This project explores and compares Sephora's Skincare and Makeup products to:

- analyze price distributions and identify outliers;
- find the most represented brands and subcategories;
- examine ratings, review counts, and product popularity;
- explore relationships between price, ratings, reviews, and favorites;
- compare listed ingredients and product attributes;
- summarize key observations and their limitations.

## Dashboard Features

The Streamlit dashboard is organized into nine tabs:

| Tab | What it covers |
| --- | --- |
| 💰 Price | Descriptive statistics and unusually priced products |
| 🏷️ Brands | Most represented brands and brand price comparisons |
| 🧴 Subcategories | Subcategory distribution and pricing |
| ⭐ Ratings | Ratings, review counts, favorites, and top-rated products |
| 🔗 Relationships | Correlation matrix and interactive scatter plots |
| 🧪 Ingredients | Common ingredients, category differences, and ingredient search |
| 🎀 Product Attributes | Limited editions, new products, exclusives, and other attributes |
| 💬 Detailed Reviews | Rating distribution, yearly trends, and frequent words |
| 🌸 Conclusion | Summary of findings and analytical limitations |

The first seven tabs share filters for product category, brand, and USD price range. Plotly charts are interactive.

## Dataset Files

The project uses the **Sephora dataset** and supporting analysis CSVs stored in `data/`:

| File | Description |
| --- | --- |
| `glowmetrics.csv` | Main Sephora product catalog: products, brands, prices, ratings, reviews, categories, and attributes |
| `ingredients.csv` | Ingredient lists prepared for comparative analysis |
| `avis_notes.csv` | Rating distribution in the detailed reviews |
| `avis_par_annee.csv` | Review counts and rating indicators by year |
| `avis_mots_5_etoiles.csv` | Frequent words in the five-star review sample |
| `avis_mots_1_2_etoiles.csv` | Frequent words in the one- and two-star review sample |
| `avis_catalogue_vs_avis.csv` | Comparison of catalog ratings and review counts with detailed reviews |

The app reads these CSV files directly from `data/`. Keep the filenames and folder structure unchanged when replacing or updating the data.

## Project Structure

```text
glow-metrics/
├── .streamlit/
│   └── config.toml             # Streamlit theme
├── data/                       # CSV files used by the dashboard
├── GlowMetrics (2).ipynb       # Exploratory analysis notebook
├── app.py                      # Streamlit application
├── utils.py                    # CSV loading and caching helpers
├── requirements.txt            # Python dependencies
└── README.md
```

## Installation and Setup

Python 3.10 or later is recommended.

1. Clone the repository and move into the project directory:

   ```bash
   git clone https://github.com/maramkssm/Glow-Metrics-Data-Analysis.git
   cd Glow-Metrics-Data-Analysis
   ```

2. Create and activate a virtual environment:

   **Windows (PowerShell)**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the required packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the dashboard from the project root:

   ```bash
   streamlit run app.py
   ```

Streamlit will print a local URL to open in your browser. The application expects its CSV files in the `data/` directory.

## Using the Dashboard

Choose Skincare, Makeup, or both, then optionally select brands and adjust the price range. Charts and tables in the first seven tabs update based on these filters. **Detailed Reviews** and **Conclusion** contain dedicated analyses that are independent of the sidebar filters.

The `GlowMetrics (2).ipynb` notebook contains an executable exploratory analysis. Open it in Jupyter or Google Colab and make sure the dataset files are available in that environment.

## Methodology and Limitations

- Findings describe a snapshot of the Sephora product catalog collected in **March 2023**; they may not represent the current catalog.
- Missing values are excluded from relevant calculations, so sample sizes can vary between analyses.
- Detailed reviews and text analysis cover **Skincare only**. The word-frequency analysis uses a **2% sample**, so it does not represent every review.
- Ingredient frequency does not measure an ingredient's effectiveness or its effect on customer satisfaction.
- Correlations describe associations and do not establish cause and effect.
- This is a descriptive project; it does not perform prediction, classification, or causal inference.

## Technology Stack

- **Python** for data processing
- **Streamlit** for the interactive dashboard
- **Pandas** and **NumPy** for data manipulation and analysis
- **Plotly** for interactive visualizations

---

<p align="center">
  Made with 💗 to explore beauty data clearly and interactively.
</p>
