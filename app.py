import ast
import json

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import load_csv, load_products


PALETTE = ["#E8A0BF", "#C06C91", "#F2C6D8", "#D8B4C8", "#8F5570"]
CATEGORY_COLORS = {"Skincare": "#E8A0BF", "Makeup": "#8F5570"}
CATEGORIES = ["Skincare", "Makeup"]
px.defaults.template = "plotly_white"
BINARY_COLUMNS = [
    "limited_edition",
    "new",
    "online_only",
    "out_of_stock",
    "sephora_exclusive",
]
BINARY_LABELS = {
    "limited_edition": "Édition limitée",
    "new": "Nouveau",
    "online_only": "En ligne uniquement",
    "out_of_stock": "En rupture",
    "sephora_exclusive": "Exclusivité Sephora",
}


st.set_page_config(page_title="GlowMetrics", page_icon="💗", layout="wide")
st.markdown(
    """
    <style>
    :root { color-scheme: light; }
    [data-testid="stAppViewContainer"] {
        background-color: #FFFAFD;
        color: #34232C;
    }
    [data-testid="stHeader"] { background-color: rgba(255, 250, 253, 0.9); }
    [data-testid="stMain"] { color: #34232C; }
    [data-testid="stMarkdownContainer"],
    [data-testid="stCaptionContainer"],
    [data-testid="stWidgetLabel"],
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"] { color: #34232C !important; }
    h1, h2, h3 { color: #8F5570 !important; }
    [data-testid="stAlert"] {
        background-color: #F8EAF1 !important;
        border-color: #D8B4C8 !important;
        color: #34232C !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("💗 GlowMetrics")
st.caption("Analyse exploratoire des produits Sephora — données de mars 2023")


def has_columns(data, required, file_name):
    """Signale les colonnes absentes et indique si la section peut s'afficher."""
    missing = sorted(set(required).difference(data.columns))
    if missing:
        st.error(
            f"Colonnes nécessaires absentes de {file_name} : "
            + ", ".join(missing)
        )
        return False
    return True


def category_subset(data, category):
    """Applique un choix de catégorie explicite dans un graphique ou tableau."""
    if category == "Les deux":
        return data
    return data[data["primary_category"] == category]


def logarithmic_histogram(data, column, value_label, title):
    """Trace un histogramme avec des classes de valeurs espacées en logarithme."""
    plot_data = data.copy()
    plot_data["log10_value"] = np.log10(plot_data[column])
    minimum_tick = int(np.floor(plot_data["log10_value"].min()))
    maximum_tick = int(np.ceil(plot_data["log10_value"].max()))
    if minimum_tick == maximum_tick:
        maximum_tick += 1

    def format_tick(exponent):
        value = 10**exponent
        if value >= 1_000_000:
            return f"{value / 1_000_000:g} M"
        if value >= 1_000:
            return f"{value / 1_000:g} k"
        return f"{value:g}"

    figure = px.histogram(
        plot_data,
        x="log10_value",
        color="primary_category",
        barmode="overlay",
        opacity=0.75,
        nbins=35,
        color_discrete_map=CATEGORY_COLORS,
        hover_data={column: ":,.0f"},
        labels={
            "log10_value": value_label,
            "primary_category": "Catégorie",
            "count": "Nombre de produits",
        },
        title=title,
    )
    figure.update_xaxes(
        title=value_label,
        tickmode="array",
        tickvals=list(range(minimum_tick, maximum_tick + 1)),
        ticktext=[format_tick(value) for value in range(minimum_tick, maximum_tick + 1)],
        range=[minimum_tick, maximum_tick],
    )
    figure.update_yaxes(title="Nombre de produits")
    figure.update_traces(
        hovertemplate=(
            f"{value_label}: %{{customdata[0]:,.0f}}<br>"
            "Nombre de produits : %{y}<extra>%{fullData.name}</extra>"
        )
    )
    return figure


products = load_products()
base_required = {
    "product_name",
    "brand_name",
    "primary_category",
    "price_usd",
}
if not has_columns(products, base_required, "data/glowmetrics.csv"):
    st.stop()

for numeric_column in [
    "price_usd",
    "rating",
    "reviews",
    "loves_count",
    *BINARY_COLUMNS,
]:
    if numeric_column in products.columns:
        products[numeric_column] = pd.to_numeric(
            products[numeric_column], errors="coerce"
        )

st.sidebar.header("Filtres — onglets 1 à 7")
category_choice = st.sidebar.selectbox(
    "Catégorie",
    ["Skincare", "Makeup", "Les deux"],
    index=2,
)
brands = sorted(products["brand_name"].dropna().unique().tolist())
selected_brands = st.sidebar.multiselect("Marque", brands)
available_prices = products["price_usd"].dropna()
if available_prices.empty:
    st.error("Aucun prix valide n'est disponible dans price_usd.")
    st.stop()
price_range = st.sidebar.slider(
    "Prix (USD)",
    min_value=float(available_prices.min()),
    max_value=float(available_prices.max()),
    value=(float(available_prices.min()), float(available_prices.max())),
    step=1.0,
)

filtered_products = products.copy()
if category_choice != "Les deux":
    filtered_products = filtered_products[
        filtered_products["primary_category"] == category_choice
    ]
if selected_brands:
    filtered_products = filtered_products[
        filtered_products["brand_name"].isin(selected_brands)
    ]
filtered_products = filtered_products[
    filtered_products["price_usd"].between(*price_range)
]

tabs = st.tabs(
    [
        "💰 Prix",
        "🏷️ Marques",
        "🧴 Sous-catégories",
        "⭐ Évaluations",
        "🔗 Relations",
        "🧪 Ingrédients",
        "🎀 Caractéristiques",
        "💬 Avis détaillés",
        "🌸 Conclusion",
    ]
)


# 1. Prix
with tabs[0]:
    st.header("Prix des produits")
    st.write(
        "Statistiques descriptives et détection des prix atypiques par catégorie. "
        "Les prix manquants ne sont pas inclus dans les calculs."
    )
    price_data = filtered_products.dropna(subset=["price_usd"]).copy()
    if price_data.empty:
        st.info("Aucun produit avec un prix valide ne correspond aux filtres.")
    else:
        summary_rows = []
        outlier_rows = []
        for category, category_data in price_data.groupby(
            "primary_category", sort=True
        ):
            prices = category_data["price_usd"]
            q1 = prices.quantile(0.25)
            q3 = prices.quantile(0.75)
            upper_limit = q3 + 1.5 * (q3 - q1)
            category_outliers = category_data[prices > upper_limit]
            count_used = int(prices.count())
            summary_rows.append(
                {
                    "Catégorie": category,
                    "Produits utilisés": count_used,
                    "Prix moyen (USD)": prices.mean(),
                    "Prix médian (USD)": prices.median(),
                    "Prix minimum (USD)": prices.min(),
                    "Prix maximum (USD)": prices.max(),
                    "Écart-type (USD)": prices.std(),
                    "Limite supérieure IQR (USD)": upper_limit,
                    "Valeurs atypiques": len(category_outliers),
                    "Valeurs atypiques (%)": len(category_outliers)
                    / count_used
                    * 100,
                }
            )
            outlier_rows.append(category_outliers)

        st.subheader("Statistiques descriptives et valeurs atypiques")
        st.dataframe(
            pd.DataFrame(summary_rows),
            hide_index=True,
            width="stretch",
            column_config={
                column: st.column_config.NumberColumn(format="$%.2f")
                for column in [
                    "Prix moyen (USD)",
                    "Prix médian (USD)",
                    "Prix minimum (USD)",
                    "Prix maximum (USD)",
                    "Écart-type (USD)",
                    "Limite supérieure IQR (USD)",
                ]
            }
            | {
                "Valeurs atypiques (%)": st.column_config.NumberColumn(
                    format="%.2f %%"
                )
            },
        )

        boxplot = px.box(
            price_data,
            x="primary_category",
            y="price_usd",
            color="primary_category",
            color_discrete_map=CATEGORY_COLORS,
            category_orders={"primary_category": CATEGORIES},
            points="outliers",
            labels={
                "primary_category": "Catégorie",
                "price_usd": "Prix (USD)",
            },
            title="Prix des produits Skincare et Makeup",
        )
        boxplot.update_layout(showlegend=False)
        st.plotly_chart(boxplot, width="stretch")

        all_outliers = pd.concat(outlier_rows, axis=0)
        top_outliers = all_outliers.nlargest(20, "price_usd")
        st.subheader("20 produits atypiques les plus chers")
        st.caption(
            "Limite calculée séparément pour chaque catégorie : Q3 + 1,5 × IQR."
        )
        st.dataframe(
            top_outliers[
                [
                    "product_name",
                    "brand_name",
                    "primary_category",
                    "price_usd",
                ]
            ].rename(
                columns={
                    "product_name": "Produit",
                    "brand_name": "Marque",
                    "primary_category": "Catégorie",
                    "price_usd": "Prix (USD)",
                }
            ),
            hide_index=True,
            width="stretch",
            column_config={
                "Prix (USD)": st.column_config.NumberColumn(format="$%.2f")
            },
        )
    st.info(
        "**À retenir**\n"
        "- Les médianes limitent l'influence des prix très élevés sur le résumé.\n"
        "- Les seuils IQR sont estimés séparément pour Skincare et Makeup.\n"
        "- **Limite :** les valeurs atypiques sont affichées, jamais supprimées."
    )


# 2. Marques
with tabs[1]:
    st.header("Marques")
    brand_category = st.selectbox(
        "Catégorie à comparer",
        ["Skincare", "Makeup", "Les deux"],
        index=2 if category_choice == "Les deux" else CATEGORIES.index(category_choice),
        key="brand_category",
    )
    brand_data = category_subset(filtered_products, brand_category)
    if brand_data.empty:
        st.info("Aucun produit ne correspond aux filtres.")
    else:
        counts = (
            brand_data.dropna(subset=["brand_name"])
            .groupby("brand_name")
            .size()
            .sort_values(ascending=False)
        )
        top_brands = counts.head(10).rename("Produits").reset_index()
        top_brands = top_brands.rename(columns={"brand_name": "Marque"})
        st.subheader("10 marques avec le plus de produits")
        st.caption(f"Produits observés dans la sélection : {len(brand_data):,}.")
        fig = px.bar(
            top_brands,
            x="Produits",
            y="Marque",
            orientation="h",
            color_discrete_sequence=[PALETTE[1]],
            title="Nombre de produits par marque",
            labels={"Produits": "Nombre de produits"},
        )
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig, width="stretch")

        skincare_brands = set(
            products.loc[
                products["primary_category"] == "Skincare", "brand_name"
            ].dropna()
        )
        makeup_brands = set(
            products.loc[
                products["primary_category"] == "Makeup", "brand_name"
            ].dropna()
        )
        st.metric(
            "Marques présentes dans les deux catégories",
            len(skincare_brands & makeup_brands),
        )
        st.caption(
            "Ce nombre est calculé sur le catalogue complet, sans les filtres "
            "de la barre latérale."
        )

        minimum_products = st.number_input(
            "Seuil minimum de produits par marque",
            min_value=1,
            value=20,
            step=1,
        )
        price_by_brand = (
            brand_data.dropna(subset=["brand_name", "price_usd"])
            .groupby("brand_name")["price_usd"]
            .agg(
                **{
                    "Produits utilisés": "count",
                    "Prix moyen (USD)": "mean",
                    "Prix médian (USD)": "median",
                }
            )
            .query("`Produits utilisés` >= @minimum_products")
            .reset_index()
        )
        if price_by_brand.empty:
            st.info("Aucune marque n'atteint le seuil sélectionné.")
        else:
            st.subheader("Prix moyen et médian par marque")
            st.caption(
                f"Marques retenues : {len(price_by_brand)} ; seuil : "
                f"{minimum_products} produits au minimum."
            )
            st.dataframe(
                price_by_brand.rename(columns={"brand_name": "Marque"}),
                hide_index=True,
                width="stretch",
                column_config={
                    "Prix moyen (USD)": st.column_config.NumberColumn(
                        format="$%.2f"
                    ),
                    "Prix médian (USD)": st.column_config.NumberColumn(
                        format="$%.2f"
                    ),
                },
            )
            costly = price_by_brand.nlargest(10, "Prix moyen (USD)")
            affordable = price_by_brand.nsmallest(10, "Prix moyen (USD)")
            left, right = st.columns(2)
            with left:
                costly_fig = px.bar(
                    costly.sort_values("Prix moyen (USD)"),
                    x="Prix moyen (USD)",
                    y="brand_name",
                    orientation="h",
                    color_discrete_sequence=[PALETTE[4]],
                    title="10 marques au prix moyen le plus élevé",
                    labels={
                        "brand_name": "Marque",
                        "Prix moyen (USD)": "Prix moyen (USD)",
                    },
                )
                st.plotly_chart(costly_fig, width="stretch")
            with right:
                affordable_fig = px.bar(
                    affordable.sort_values("Prix moyen (USD)", ascending=False),
                    x="Prix moyen (USD)",
                    y="brand_name",
                    orientation="h",
                    color_discrete_sequence=[PALETTE[0]],
                    title="10 marques au prix moyen le plus abordable",
                    labels={
                        "brand_name": "Marque",
                        "Prix moyen (USD)": "Prix moyen (USD)",
                    },
                )
                st.plotly_chart(affordable_fig, width="stretch")
    st.info(
        "**À retenir**\n"
        "- Le classement dépend de la catégorie choisie et des filtres actifs.\n"
        "- Le seuil réduit l'influence des marques avec peu de produits.\n"
        "- **Limite :** un prix moyen de marque ne décrit pas chaque produit."
    )


# 3. Sous-catégories
with tabs[2]:
    st.header("Sous-catégories")
    if not has_columns(
        filtered_products,
        {"secondary_category", "price_usd", "primary_category"},
        "data/glowmetrics.csv",
    ):
        st.info("Cette section nécessite les colonnes indiquées ci-dessus.")
    else:
        subcategory_data = filtered_products.dropna(
            subset=["secondary_category", "primary_category"]
        )
        if subcategory_data.empty:
            st.info("Aucune sous-catégorie ne correspond aux filtres.")
        else:
            counts = (
                subcategory_data.groupby(
                    ["primary_category", "secondary_category"]
                )
                .size()
                .rename("Nombre de produits")
                .reset_index()
            )
            counts["Pourcentage (%)"] = counts.groupby("primary_category")[
                "Nombre de produits"
            ].transform(lambda values: values / values.sum() * 100)
            st.caption(
                "Les pourcentages utilisent comme dénominateur les produits "
                "filtrés dont secondary_category est renseignée."
            )
            st.dataframe(
                counts.rename(
                    columns={
                        "primary_category": "Catégorie",
                        "secondary_category": "Sous-catégorie",
                    }
                ),
                hide_index=True,
                width="stretch",
                column_config={
                    "Pourcentage (%)": st.column_config.NumberColumn(
                        format="%.2f %%"
                    )
                },
            )
            bars = px.bar(
                counts,
                x="Nombre de produits",
                y="secondary_category",
                color="primary_category",
                barmode="group",
                color_discrete_map=CATEGORY_COLORS,
                hover_data={"Pourcentage (%)": ":.2f"},
                labels={
                    "primary_category": "Catégorie",
                    "secondary_category": "Sous-catégorie",
                    "Nombre de produits": "Nombre de produits",
                },
                title="Nombre de produits par sous-catégorie",
            )
            bars.update_yaxes(categoryorder="total ascending")
            st.plotly_chart(bars, width="stretch")

            subcategory_prices = subcategory_data.dropna(
                subset=["price_usd"]
            ).copy()
            subcategory_prices = subcategory_prices[
                subcategory_prices["price_usd"] > 0
            ]
            if subcategory_prices.empty:
                st.info("Aucun prix positif utilisable pour l'échelle logarithmique.")
            else:
                median_order = (
                    subcategory_prices.groupby("secondary_category")["price_usd"]
                    .median()
                    .sort_values(ascending=False)
                    .index.tolist()
                )
                price_box = px.box(
                    subcategory_prices,
                    x="secondary_category",
                    y="price_usd",
                    color="primary_category",
                    color_discrete_map=CATEGORY_COLORS,
                    category_orders={"secondary_category": median_order},
                    labels={
                        "secondary_category": "Sous-catégorie",
                        "primary_category": "Catégorie",
                        "price_usd": "Prix (USD, échelle logarithmique)",
                    },
                    title="Distribution des prix par sous-catégorie",
                )
                price_box.update_yaxes(type="log")
                st.plotly_chart(price_box, width="stretch")
    st.info(
        "**À retenir**\n"
        "- Les sous-catégories les plus fréquentes diffèrent selon le segment.\n"
        "- Les boîtes de prix sont rangées selon leur médiane décroissante.\n"
        "- **Limite :** l'échelle logarithmique facilite la comparaison, mais "
        "n'est pas linéaire."
    )


# 4. Évaluations
with tabs[3]:
    st.header("Évaluations et popularité")
    if not has_columns(
        filtered_products,
        {"rating", "reviews", "loves_count", "primary_category", "product_name"},
        "data/glowmetrics.csv",
    ):
        st.info("Cette section nécessite les colonnes indiquées ci-dessus.")
    else:
        rated = filtered_products.dropna(subset=["rating", "reviews"]).copy()
        st.caption(
            f"Produits avec rating et reviews renseignés : **{len(rated):,}**. "
            "Une absence de note n'est pas une note de zéro."
        )
        if rated.empty:
            st.info("Aucun produit avec note et nombre d'avis renseignés.")
        else:
            rating_summary = (
                rated.groupby("primary_category")
                .agg(
                    **{
                        "Produits avec note et avis": ("rating", "count"),
                        "Note médiane": ("rating", "median"),
                        "Avis médians": ("reviews", "median"),
                    }
                )
            )
            love_summary = (
                filtered_products.dropna(subset=["loves_count"])
                .groupby("primary_category")["loves_count"]
                .agg(
                    **{
                        "Produits avec favoris": "count",
                        "Favoris médians": "median",
                    }
                )
            )
            rating_summary = (
                rating_summary.join(love_summary, how="outer")
                .reset_index()
                .rename(columns={"primary_category": "Catégorie"})
            )
            st.dataframe(
                rating_summary,
                hide_index=True,
                width="stretch",
                column_config={
                    "Note médiane": st.column_config.NumberColumn(format="%.2f"),
                    "Avis médians": st.column_config.NumberColumn(format="%d"),
                    "Favoris médians": st.column_config.NumberColumn(format="%d"),
                },
            )

            rating_hist = px.histogram(
                rated,
                x="rating",
                color="primary_category",
                barmode="overlay",
                opacity=0.75,
                nbins=25,
                color_discrete_map=CATEGORY_COLORS,
                labels={
                    "rating": "Note moyenne du produit (sur 5)",
                    "primary_category": "Catégorie",
                    "count": "Nombre de produits",
                },
                title="Distribution des notes par catégorie",
            )
            rating_hist.update_yaxes(title="Nombre de produits")
            st.plotly_chart(rating_hist, width="stretch")

            review_graph = rated[rated["reviews"] > 0]
            st.caption(
                f"Histogramme des avis en échelle logarithmique : "
                f"{len(review_graph):,} produits positifs affichés sur "
                f"{len(rated):,} produits notés."
            )
            reviews_hist = logarithmic_histogram(
                review_graph,
                "reviews",
                "Nombre d'avis (échelle logarithmique)",
                "Distribution du nombre d'avis",
            )
            st.plotly_chart(reviews_hist, width="stretch")
            st.caption(
                "Lecture : l'axe horizontal indique le nombre d'avis par produit; "
                "l'axe vertical indique combien de produits ont ce volume d'avis. "
                "Les couleurs distinguent Skincare et Makeup."
            )

            loves_all = filtered_products.dropna(subset=["loves_count"])
            loves_graph = loves_all[loves_all["loves_count"] > 0]
            st.caption(
                f"Pour les favoris, les zéros sont exclus de ce graphique "
                f"seulement : {len(loves_graph):,} produits positifs affichés "
                f"sur {len(loves_all):,}; les statistiques ne les excluent pas."
            )
            loves_hist = logarithmic_histogram(
                loves_graph,
                "loves_count",
                "Favoris (échelle logarithmique)",
                "Distribution du nombre de favoris",
            )
            st.plotly_chart(loves_hist, width="stretch")
            st.caption(
                "Lecture : l'axe horizontal indique le nombre de favoris par "
                "produit; l'axe vertical indique combien de produits ont ce "
                "volume de favoris. Les couleurs distinguent Skincare et Makeup."
            )

            minimum_reviews = st.number_input(
                "Seuil minimum d'avis pour les meilleurs produits",
                min_value=0,
                value=100,
                step=10,
            )
            eligible = rated[rated["reviews"] >= minimum_reviews]
            for category in CATEGORIES:
                group = eligible[eligible["primary_category"] == category]
                st.subheader(f"Top produits — {category}")
                left, right = st.columns(2)
                with left:
                    st.markdown("**Notes les plus élevées**")
                    st.dataframe(
                        group.sort_values(
                            ["rating", "reviews"], ascending=[False, False]
                        )
                        .head(10)[
                            ["product_name", "brand_name", "rating", "reviews"]
                        ]
                        .rename(
                            columns={
                                "product_name": "Produit",
                                "brand_name": "Marque",
                                "rating": "Note",
                                "reviews": "Avis",
                            }
                        ),
                        hide_index=True,
                        width="stretch",
                    )
                with right:
                    st.markdown("**Nombre d'avis le plus élevé**")
                    st.dataframe(
                        rated[rated["primary_category"] == category]
                        .sort_values("reviews", ascending=False)
                        .head(10)[
                            ["product_name", "brand_name", "reviews", "rating"]
                        ]
                        .rename(
                            columns={
                                "product_name": "Produit",
                                "brand_name": "Marque",
                                "reviews": "Avis",
                                "rating": "Note",
                            }
                        ),
                        hide_index=True,
                        width="stretch",
                    )
    st.info(
        "**À retenir**\n"
        "- Les notes et les volumes d'avis décrivent des aspects différents "
        "des produits.\n"
        "- Les produits sans note sont absents des calculs, pas notés zéro.\n"
        "- **Limite :** les produits les mieux notés sont filtrés selon un "
        "minimum d'avis choisi."
    )


# 5. Relations
with tabs[4]:
    st.header("Relations entre variables")
    st.warning(
        "Une corrélation décrit une association statistique ; elle ne démontre "
        "pas une relation de cause à effet."
    )
    relation_category = st.selectbox(
        "Catégories pour l'analyse des relations",
        ["Les deux", "Skincare", "Makeup"],
        index=0,
        key="relation_category",
    )
    relation_data = category_subset(filtered_products, relation_category)
    relation_columns = ["price_usd", "rating", "reviews", "loves_count"]
    if not has_columns(
        relation_data,
        set(relation_columns + ["primary_category", "product_name", "brand_name"]),
        "data/glowmetrics.csv",
    ):
        st.info("Cette section nécessite les colonnes indiquées ci-dessus.")
    else:
        st.subheader("Matrice de corrélation")
        corr_data = relation_data[relation_columns].dropna()
        st.caption(
            f"Produits complets utilisés pour la matrice : "
            f"{len(corr_data):,}. Les lignes incomplètes sont ignorées."
        )
        if corr_data.empty:
            st.info("Aucun produit ne possède toutes les variables renseignées.")
        else:
            corr = corr_data.corr()
            heatmap = px.imshow(
                corr,
                text_auto=".2f",
                zmin=-1,
                zmax=1,
                color_continuous_scale=[
                    "#8F5570",
                    "#F2C6D8",
                    "#FFFFFF",
                    "#E8A0BF",
                ],
                labels={"x": "Variable", "y": "Variable", "color": "Corrélation"},
                title=f"Corrélations — {relation_category}",
            )
            st.plotly_chart(heatmap, width="stretch")

        st.subheader("Nuage de points interactif")
        x_variable, y_variable = st.columns(2)
        with x_variable:
            x_axis = st.selectbox(
                "Variable sur l'axe horizontal",
                relation_columns,
                index=2,
                key="scatter_x",
            )
        with y_variable:
            y_axis = st.selectbox(
                "Variable sur l'axe vertical",
                relation_columns,
                index=3,
                key="scatter_y",
            )
        scatter_data = relation_data.dropna(
            subset=[
                x_axis,
                y_axis,
                "product_name",
                "brand_name",
                "primary_category",
            ]
        ).copy()
        scatter_data = scatter_data[
            (scatter_data[x_axis] > 0) & (scatter_data[y_axis] > 0)
        ]
        st.caption(
            f"Produits affichés : {len(scatter_data):,}. Les valeurs non "
            "positives sont exclues uniquement du nuage à axes logarithmiques."
        )
        if scatter_data.empty:
            st.info("Aucun produit positif ne peut être affiché sur ces axes.")
        else:
            scatter = px.scatter(
                scatter_data,
                x=x_axis,
                y=y_axis,
                color="primary_category",
                color_discrete_map=CATEGORY_COLORS,
                log_x=True,
                log_y=True,
                custom_data=[
                    "product_name",
                    "brand_name",
                    "price_usd",
                    "rating",
                    "reviews",
                    "loves_count",
                ],
                labels={
                    x_axis: f"{x_axis} (échelle logarithmique)",
                    y_axis: f"{y_axis} (échelle logarithmique)",
                    "primary_category": "Catégorie",
                },
                title=f"{y_axis} selon {x_axis}",
            )
            scatter.update_traces(
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "Marque : %{customdata[1]}<br>"
                    "Prix : %{customdata[2]} USD<br>"
                    "Note : %{customdata[3]}<br>"
                    "Avis : %{customdata[4]}<br>"
                    "Favoris : %{customdata[5]}<extra></extra>"
                )
            )
            st.plotly_chart(scatter, width="stretch")
    st.info(
        "**À retenir**\n"
        "- La matrice résume les associations linéaires entre les quatre mesures.\n"
        "- Le nuage permet d'inspecter chaque produit au survol.\n"
        "- **Limite :** corrélation ≠ causalité ; les valeurs manquantes "
        "réduisent l'échantillon."
    )


# 6. Ingrédients
with tabs[5]:
    st.header("Ingrédients")
    st.caption(
        "La fréquence d'un ingrédient ne mesure pas son efficacité."
    )
    ingredient_file = load_csv("ingredients.csv")
    ingredient_columns = {
        "product_id",
        "primary_category",
        "liste_finale",
    }
    if not has_columns(
        ingredient_file, ingredient_columns, "data/ingredients.csv"
    ):
        st.info("Impossible de calculer les fréquences sans ces colonnes.")
    elif "product_id" not in filtered_products.columns:
        st.error("Colonne product_id absente de data/glowmetrics.csv.")
    else:
        scoped_ids = set(filtered_products["product_id"].dropna())
        ingredient_products = ingredient_file[
            ingredient_file["product_id"].isin(scoped_ids)
        ].copy()
        ingredient_products = ingredient_products.dropna(
            subset=["primary_category", "liste_finale"]
        )
        ingredient_products["ingredient_list"] = ingredient_products[
            "liste_finale"
        ].map(json.loads)
        if not ingredient_products["ingredient_list"].map(
            lambda value: isinstance(value, list)
        ).all():
            raise ValueError(
                "Une valeur de liste_finale n'est pas une liste JSON."
            )
        ingredient_products["product_count_key"] = ingredient_products[
            "product_id"
        ]
        ingredient_long = ingredient_products[
            ["product_count_key", "primary_category", "ingredient_list"]
        ].explode("ingredient_list")
        ingredient_long = ingredient_long.dropna(subset=["ingredient_list"])
        ingredient_long["ingredient_list"] = ingredient_long[
            "ingredient_list"
        ].astype(str)
        ingredient_long = ingredient_long.drop_duplicates(
            ["product_count_key", "primary_category", "ingredient_list"]
        )
        denominators = (
            ingredient_products.groupby("primary_category")["product_id"]
            .nunique()
            .to_dict()
        )
        st.caption(
            "Dénominateur : produits filtrés disposant d'une liste d'ingrédients "
            f"valide — Skincare {denominators.get('Skincare', 0):,}, Makeup "
            f"{denominators.get('Makeup', 0):,}."
        )
        frequency = (
            ingredient_long.groupby(["primary_category", "ingredient_list"])[
                "product_count_key"
            ]
            .nunique()
            .rename("Produits")
            .reset_index()
        )
        frequency["Part des produits (%)"] = frequency.apply(
            lambda row: row["Produits"]
            / denominators[row["primary_category"]]
            * 100,
            axis=1,
        )

        top_ingredients = {}
        top_frames = []
        for category in CATEGORIES:
            top = (
                frequency[frequency["primary_category"] == category]
                .nlargest(15, "Part des produits (%)")
                .copy()
            )
            top_ingredients[category] = top["ingredient_list"].tolist()
            top_frames.append(top)
        top_union = sorted(
            set(top_ingredients["Skincare"]) | set(top_ingredients["Makeup"])
        )
        top_plot_data = pd.concat(top_frames, ignore_index=True)
        if top_plot_data.empty:
            st.info("Aucun ingrédient exploitable dans les produits sélectionnés.")
        else:
            st.subheader("Top 15 — part des produits contenant l'ingrédient")
            top_fig = px.bar(
                top_plot_data,
                x="Part des produits (%)",
                y="ingredient_list",
                color="primary_category",
                barmode="group",
                color_discrete_map=CATEGORY_COLORS,
                labels={
                    "ingredient_list": "Ingrédient",
                    "primary_category": "Catégorie",
                    "Part des produits (%)": "Produits contenant l'ingrédient (%)",
                },
                title="Ingrédients les plus fréquents par catégorie",
            )
            top_fig.update_yaxes(categoryorder="total ascending")
            st.plotly_chart(top_fig, width="stretch")

            st.subheader("Écart Skincare − Makeup")
            if all(denominators.get(category, 0) > 0 for category in CATEGORIES):
                percent_lookup = frequency.set_index(
                    ["primary_category", "ingredient_list"]
                )["Part des produits (%)"]
                difference_rows = []
                for ingredient in top_union:
                    skincare_share = percent_lookup.get(
                        ("Skincare", ingredient), 0.0
                    )
                    makeup_share = percent_lookup.get(("Makeup", ingredient), 0.0)
                    difference_rows.append(
                        {
                            "Ingrédient": ingredient,
                            "Écart (points de pourcentage)": (
                                skincare_share - makeup_share
                            ),
                        }
                    )
                differences = pd.DataFrame(difference_rows).sort_values(
                    "Écart (points de pourcentage)"
                )
                diff_fig = px.bar(
                    differences,
                    x="Écart (points de pourcentage)",
                    y="Ingrédient",
                    orientation="h",
                    color="Écart (points de pourcentage)",
                    color_continuous_scale=["#8F5570", "#F2C6D8", "#E8A0BF"],
                    title="Différence de fréquence par ingrédient",
                    labels={
                        "Écart (points de pourcentage)": "Écart (points de pourcentage)"
                    },
                )
                diff_fig.add_vline(x=0, line_color="#8F5570")
                st.plotly_chart(diff_fig, width="stretch")
            else:
                st.info(
                    "L'écart nécessite des produits avec liste d'ingrédients dans "
                    "les deux catégories. Élargissez le filtre Catégorie."
                )

        search = st.text_input(
            "Rechercher un ingrédient",
            placeholder="Ex. water, glycerin",
        ).strip().casefold()
        if search:
            exact = frequency[
                frequency["ingredient_list"].str.casefold() == search
            ]
            if exact.empty:
                suggestions = sorted(
                    ingredient_long.loc[
                        ingredient_long["ingredient_list"].str.contains(
                            search, case=False, regex=False
                        ),
                        "ingredient_list",
                    ].unique()
                )[:10]
                if suggestions:
                    st.caption("Ingrédients correspondants : " + ", ".join(suggestions))
                else:
                    st.info("Aucun ingrédient correspondant dans cette sélection.")
            else:
                shares = exact.set_index("primary_category")[
                    "Part des produits (%)"
                ]
                result_rows = [
                    {
                        "Catégorie": category,
                        "Produits contenant l'ingrédient": int(
                            frequency.loc[
                                (frequency["primary_category"] == category)
                                & (frequency["ingredient_list"].str.casefold() == search),
                                "Produits",
                            ].sum()
                        ),
                        "Produits utilisés": int(denominators.get(category, 0)),
                        "Part des produits (%)": float(shares.get(category, 0.0)),
                    }
                    for category in CATEGORIES
                    if denominators.get(category, 0) > 0
                ]
                st.dataframe(
                    pd.DataFrame(result_rows),
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "Part des produits (%)": st.column_config.NumberColumn(
                            format="%.2f %%"
                        )
                    },
                )
    st.info(
        "**À retenir**\n"
        "- Chaque ingrédient est compté au plus une fois par produit.\n"
        "- Les parts sont calculées sur les produits ayant une liste exploitable.\n"
        "- **Limite :** fréquence de présence ≠ efficacité cosmétique."
    )


# 7. Caractéristiques
with tabs[6]:
    st.header("Caractéristiques des produits")
    if not has_columns(
        filtered_products,
        set(BINARY_COLUMNS + ["primary_category", "variation_type", "highlights"]),
        "data/glowmetrics.csv",
    ):
        st.info("Cette section nécessite les colonnes indiquées ci-dessus.")
    else:
        st.subheader("Part des produits ayant la caractéristique")
        characteristic_rows = []
        for column in BINARY_COLUMNS:
            for category in CATEGORIES:
                values = pd.to_numeric(
                    filtered_products.loc[
                        filtered_products["primary_category"] == category, column
                    ],
                    errors="coerce",
                ).dropna()
                yes_count = int((values == 1).sum())
                characteristic_rows.append(
                    {
                        "Caractéristique": BINARY_LABELS[column],
                        "Catégorie": category,
                        "Produits utilisés": len(values),
                        "Oui": yes_count,
                        "Part oui (%)": (
                            yes_count / len(values) * 100 if len(values) else np.nan
                        ),
                    }
                )
        characteristic_data = pd.DataFrame(characteristic_rows)
        st.caption(
            "Le dénominateur est le nombre de produits avec une valeur binaire "
            "renseignée pour la caractéristique."
        )
        st.dataframe(
            characteristic_data,
            hide_index=True,
            width="stretch",
            column_config={
                "Part oui (%)": st.column_config.NumberColumn(format="%.2f %%")
            },
        )
        characteristic_chart = px.bar(
            characteristic_data,
            x="Caractéristique",
            y="Part oui (%)",
            color="Catégorie",
            barmode="group",
            color_discrete_map=CATEGORY_COLORS,
            labels={
                "Part oui (%)": "Produits avec « oui » (%)",
                "Catégorie": "Catégorie",
            },
            title="Part des produits ayant chaque caractéristique",
        )
        st.plotly_chart(characteristic_chart, width="stretch")

        variation_data = filtered_products.dropna(
            subset=["variation_type", "primary_category"]
        )
        st.subheader("Types de variation")
        st.caption(
            f"Produits utilisés : {len(variation_data):,} avec variation_type "
            "renseigné."
        )
        if variation_data.empty:
            st.info("Aucun type de variation renseigné dans cette sélection.")
        else:
            variation_counts = (
                variation_data.groupby(["primary_category", "variation_type"])
                .size()
                .rename("Produits")
                .reset_index()
            )
            variation = px.bar(
                variation_counts,
                x="variation_type",
                y="Produits",
                color="primary_category",
                barmode="group",
                color_discrete_map=CATEGORY_COLORS,
                labels={
                    "variation_type": "Type de variation",
                    "primary_category": "Catégorie",
                    "Produits": "Nombre de produits",
                },
                title="Types de variation par catégorie",
            )
            st.plotly_chart(variation, width="stretch")

        st.subheader("Étiquettes highlights les plus fréquentes")
        highlight_rows = []
        for category in CATEGORIES:
            category_highlights = filtered_products.loc[
                filtered_products["primary_category"] == category, "highlights"
            ].dropna()
            labels_by_product = []
            for raw_labels in category_highlights:
                parsed_labels = ast.literal_eval(raw_labels)
                if not isinstance(parsed_labels, list):
                    raise ValueError(
                        "Une valeur de highlights n'est pas une liste."
                    )
                labels_by_product.append(set(str(label) for label in parsed_labels))
            st.caption(
                f"{category} : {len(labels_by_product):,} produits avec "
                "highlights renseigné."
            )
            label_counts = {}
            for product_labels in labels_by_product:
                for label in product_labels:
                    label_counts[label] = label_counts.get(label, 0) + 1
            for label, count in sorted(
                label_counts.items(), key=lambda item: item[1], reverse=True
            )[:10]:
                highlight_rows.append(
                    {
                        "Catégorie": category,
                        "Étiquette": label,
                        "Produits": count,
                    }
                )
        if highlight_rows:
            highlights_chart = px.bar(
                pd.DataFrame(highlight_rows),
                x="Produits",
                y="Étiquette",
                color="Catégorie",
                barmode="group",
                orientation="h",
                color_discrete_map=CATEGORY_COLORS,
                facet_col="Catégorie",
                title="Top 10 des highlights par catégorie",
                labels={
                    "Produits": "Nombre de produits",
                    "Étiquette": "Highlight",
                },
            )
            highlights_chart.update_yaxes(matches=None, categoryorder="total ascending")
            st.plotly_chart(highlights_chart, width="stretch")
        else:
            st.info("Aucune étiquette highlight renseignée.")
    st.info(
        "**À retenir**\n"
        "- Les taux binaires sont calculés sur les valeurs renseignées.\n"
        "- Les highlights sont comptés une fois au plus par produit.\n"
        "- **Limite :** les mentions marketing ne garantissent pas un effet."
    )


# 8. Avis détaillés
with tabs[7]:
    st.header("Avis détaillés — Skincare uniquement")
    st.warning(
        "Ces avis concernent uniquement le Skincare. Cet onglet n'est pas "
        "filtrable par la barre latérale."
    )
    notes = load_csv("avis_notes.csv")
    by_year = load_csv("avis_par_annee.csv")
    five_words = load_csv("avis_mots_5_etoiles.csv")
    low_words = load_csv("avis_mots_1_2_etoiles.csv")
    agreement = load_csv("avis_catalogue_vs_avis.csv")
    if "product_id" in agreement.columns:
        st.metric(
            "Produits Skincare représentés dans les avis détaillés",
            f"{agreement['product_id'].nunique():,}",
        )
    else:
        st.error(
            "Colonne nécessaire absente de data/avis_catalogue_vs_avis.csv : "
            "product_id"
        )

    if has_columns(
        notes,
        {"Note", "Nombre d'avis", "Pourcentage (%)"},
        "data/avis_notes.csv",
    ):
        notes["Nombre d'avis"] = pd.to_numeric(
            notes["Nombre d'avis"], errors="coerce"
        )
        notes["Pourcentage (%)"] = pd.to_numeric(
            notes["Pourcentage (%)"], errors="coerce"
        )
        note_count = notes["Nombre d'avis"].sum()
        five_star_share = notes.loc[notes["Note"].astype(str) == "5", "Pourcentage (%)"].sum()
        st.metric("Avis détaillés", f"{note_count:,.0f}")
        st.caption(
            f"Distribution des notes sur {note_count:,.0f} avis ; "
            f"{five_star_share:.1f} % sont des notes à 5 étoiles."
        )
        notes_chart = px.bar(
            notes,
            x="Note",
            y="Nombre d'avis",
            text="Pourcentage (%)",
            color="Note",
            color_discrete_sequence=PALETTE,
            title="Distribution des notes des avis Skincare",
            labels={
                "Note": "Note (étoiles)",
                "Nombre d'avis": "Nombre d'avis",
            },
        )
        st.plotly_chart(notes_chart, width="stretch")

    if has_columns(
        by_year,
        {
            "annee",
            "nombre_avis",
            "note_moyenne",
        },
        "data/avis_par_annee.csv",
    ):
        by_year["annee"] = pd.to_numeric(by_year["annee"], errors="coerce")
        by_year["nombre_avis"] = pd.to_numeric(
            by_year["nombre_avis"], errors="coerce"
        )
        by_year["note_moyenne"] = pd.to_numeric(
            by_year["note_moyenne"], errors="coerce"
        )
        st.subheader("Évolution par année")
        st.caption(
            "Les données de 2023 s'arrêtent au 21 mars ; cette année est donc "
            "incomplète."
        )
        left, right = st.columns(2)
        with left:
            yearly_count = px.bar(
                by_year,
                x="annee",
                y="nombre_avis",
                color_discrete_sequence=[PALETTE[1]],
                labels={"annee": "Année", "nombre_avis": "Nombre d'avis"},
                title="Nombre d'avis par année",
            )
            st.plotly_chart(yearly_count, width="stretch")
        with right:
            yearly_rating = px.line(
                by_year,
                x="annee",
                y="note_moyenne",
                markers=True,
                color_discrete_sequence=[PALETTE[4]],
                labels={"annee": "Année", "note_moyenne": "Note moyenne (sur 5)"},
                title="Note moyenne par année",
            )
            st.plotly_chart(yearly_rating, width="stretch")

    word_columns = {"Mot", "Nombre d'avis", "Pourcentage (%)"}
    if has_columns(five_words, word_columns, "data/avis_mots_5_etoiles.csv"):
        st.subheader("Mots fréquents dans les avis à 5 étoiles")
        five_fig = px.bar(
            five_words,
            x="Nombre d'avis",
            y="Mot",
            orientation="h",
            color_discrete_sequence=[PALETTE[0]],
            title="Mots les plus fréquents — 5 étoiles",
        )
        five_fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(five_fig, width="stretch")
    if has_columns(
        low_words, word_columns, "data/avis_mots_1_2_etoiles.csv"
    ):
        st.subheader("Mots fréquents dans les avis à 1 ou 2 étoiles")
        low_fig = px.bar(
            low_words,
            x="Nombre d'avis",
            y="Mot",
            orientation="h",
            color_discrete_sequence=[PALETTE[4]],
            title="Mots les plus fréquents — 1 ou 2 étoiles",
        )
        low_fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(low_fig, width="stretch")
    st.caption(
        "Les fréquences de mots proviennent d'un échantillon de 2 % des avis."
    )

    if has_columns(
        agreement,
        {"rating", "note_avis", "product_name"},
        "data/avis_catalogue_vs_avis.csv",
    ):
        agreement["rating"] = pd.to_numeric(
            agreement["rating"], errors="coerce"
        )
        agreement["note_avis"] = pd.to_numeric(
            agreement["note_avis"], errors="coerce"
        )
        agreement_plot = agreement.dropna(
            subset=["rating", "note_avis", "product_name"]
        )
        st.subheader("Note catalogue et note recalculée")
        st.caption(
            f"Produits comparés : {len(agreement_plot):,}. La diagonale indique "
            "un accord parfait entre les deux notes."
        )
        agree_fig = px.scatter(
            agreement_plot,
            x="rating",
            y="note_avis",
            hover_name="product_name",
            labels={
                "rating": "Note du catalogue (sur 5)",
                "note_avis": "Note recalculée à partir des avis (sur 5)",
            },
            color_discrete_sequence=[PALETTE[1]],
            title="Comparaison des notes produit",
        )
        agree_fig.add_trace(
            go.Scatter(
                x=[0, 5],
                y=[0, 5],
                mode="lines",
                name="Accord parfait",
                line={"color": "#8F5570", "dash": "dash"},
            )
        )
        agree_fig.update_xaxes(range=[0, 5])
        agree_fig.update_yaxes(range=[0, 5])
        st.plotly_chart(agree_fig, width="stretch")

    st.info(
        "**À retenir**\n"
        "- La majorité des avis détaillés sont positifs ; la distribution "
        "annuelle montre aussi leur évolution.\n"
        "- Les avis détaillés et l'analyse de mots ne couvrent que Skincare.\n"
        "- **Limite :** 2023 est partielle et les mots viennent d'un échantillon "
        "de 2 %."
    )


# 9. Conclusion
with tabs[8]:
    st.header("Conclusion")
    st.caption(
        "Cet onglet de synthèse n'est pas filtré par les contrôles de la barre latérale."
    )
    st.write(
        """
        L'exploration met en évidence des différences entre les catalogues
        Skincare et Makeup. Dans le jeu de données complet, le prix médian et le
        prix moyen du Skincare sont supérieurs à ceux du Makeup. Les catégories
        et les marques les plus représentées varient également entre ces deux
        segments. Les évaluations, le volume d'avis et les favoris complètent
        cette comparaison en décrivant des dimensions distinctes de popularité
        et de satisfaction observée.

        Les ingrédients les plus souvent déclarés ne sont pas identiques dans
        les deux catégories. Leur présence décrit la composition déclarée :
        elle ne permet pas de conclure à l'efficacité d'un ingrédient ni à un
        effet sur la note d'un produit. De même, les relations statistiques
        entre prix, notes, avis et favoris ne démontrent aucune causalité.
        """
    )
    st.subheader("Limites générales")
    st.markdown(
        """
        - Il s'agit de résultats descriptifs sur un catalogue collecté en mars
          2023 ; ils ne décrivent pas nécessairement l'offre actuelle.
        - Les valeurs manquantes sont ignorées pour les calculs concernés, ce
          qui peut faire varier les effectifs d'une analyse à l'autre.
        - Les avis détaillés disponibles concernent uniquement le Skincare ;
          aucune comparaison détaillée du texte des avis Makeup n'est possible.
        - La présence d'un ingrédient dans une liste ne signifie pas qu'il est
          efficace, ni qu'il a causé une note ou une préférence.
        - Les associations observées (corrélations) ne démontrent pas de lien
          de cause à effet.
        """
    )
    st.info(
        "**Synthèse**\n"
        "- Prix, assortiment et indicateurs d'évaluation permettent une "
        "comparaison descriptive des deux catégories.\n"
        "- Les conclusions restent limitées au catalogue et aux avis fournis.\n"
        "- **Limite :** cette interface ne fait ni prédiction, ni classification, "
        "ni inférence causale."
    )
