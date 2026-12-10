from pathlib import Path

import pandas as pd
import streamlit as st


DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_products() -> pd.DataFrame:
    """Charge le catalogue de produits depuis le fichier CSV."""
    return load_csv("glowmetrics.csv")


@st.cache_data
def load_csv(file_name: str) -> pd.DataFrame:
    """Charge un fichier CSV du dossier data avec mise en cache."""
    file_path = DATA_DIR / file_name
    if not file_path.exists():
        raise FileNotFoundError(f"Fichier de données introuvable : {file_path}")
    return pd.read_csv(file_path)
