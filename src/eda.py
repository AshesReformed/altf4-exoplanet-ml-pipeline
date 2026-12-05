import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch

from src.config import Settings
from src.models import FEATURE_COLUMNS

LOG_SCALE_COLUMNS = {"pl_bmasse", "pl_orbper", "pl_orbsmax", "pl_insol", "st_rad"}
MIN_METHOD_COUNT = 10


def class_labels(settings: Settings) -> dict[str, str]:
    threshold = settings.radius_threshold
    return {"small_size": f"Small (< {threshold} R_Earth)", "larger_size": f"Larger (>= {threshold} R_Earth)"}


def class_colors(settings: Settings) -> dict[str, str]:
    labels = class_labels(settings)
    return {labels["small_size"]: "crimson", labels["larger_size"]: "navy"}


def save_plot(settings: Settings, filename: str, rect=(0, 0, 1, 1)) -> None:
    settings.plots_dir.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(rect=rect)
    plt.savefig(settings.plots_dir / filename, dpi=150)
    plt.close()


def plot_radius_distribution(df: pd.DataFrame, settings: Settings, note: str) -> None:
    fig, (full, zoom) = plt.subplots(1, 2, figsize=(12, 5))
    sns.histplot(df["pl_rade"], bins=60, color="teal", log_scale=True, ax=full)
    full.set_title("All sizes")
    full.set_xlabel("Radius (Earth radii, log scale)")

    close_up = df[df["pl_rade"].between(0.5, 4)]
    sns.histplot(close_up["pl_rade"], bins=40, color="teal", ax=zoom)
    zoom.set_title("Zoom: 0.5 to 4 Earth radii")
    zoom.set_xlabel("Radius (Earth radii)")

    for axis in (full, zoom):
        axis.axvline(settings.radius_threshold, color="red", linestyle="--", label="Size threshold")
    zoom.legend()
    fig.suptitle(f"Planet Radius Distribution {note}")
    save_plot(settings, "01_planet_radius_distribution.png", rect=(0, 0, 1, 0.95))


def plot_discovery_methods(df: pd.DataFrame, settings: Settings) -> None:
    summary = df.groupby("discoverymethod").agg(
        planets=("is_small_size", "size"),
        small_share=("is_small_size", "mean"),
        mass_share=("pl_bmasse", lambda values: values.notna().mean()),
    )
    summary = summary[summary["planets"] >= MIN_METHOD_COUNT].sort_values("planets")
    labels = [f"{name} (n={count:,})" for name, count in summary["planets"].items()]

    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    small_bars = left.barh(labels, summary["small_share"] * 100, color="crimson")
    left.bar_label(small_bars, fmt="%.0f%%", padding=3)
    left.set_xlim(0, summary["small_share"].max() * 120)
    left.set_title("Small-size planets (%)")
    mass_bars = right.barh(labels, summary["mass_share"] * 100, color="gray")
    right.bar_label(mass_bars, fmt="%.0f%%", padding=3)
    right.set_xlim(0, 115)
    right.set_title("Planets with a measured mass (%)")
    fig.suptitle(f"Discovery Methods (at least {MIN_METHOD_COUNT} planets, all planets)")
    save_plot(settings, "02_discovery_methods.png", rect=(0, 0, 1, 0.95))


def plot_features_by_class(df: pd.DataFrame, settings: Settings, note: str) -> None:
    labels, colors = class_labels(settings), class_colors(settings)
    plot_df = df.assign(planet_class=df["size_class"].map(labels))

    fig, axes = plt.subplots(3, 3, figsize=(14, 10))
    for axis, column in zip(axes.flat, FEATURE_COLUMNS):
        sns.histplot(
            data=plot_df, x=column, hue="planet_class", palette=colors, stat="density",
            common_norm=False, element="step", log_scale=column in LOG_SCALE_COLUMNS,
            legend=False, ax=axis,
        )
        axis.set_title(column)
        axis.set_ylabel("")
    handles = [Patch(facecolor=color, edgecolor=color, alpha=0.4, label=name) for name, color in colors.items()]
    fig.legend(handles=handles, loc="lower center", ncol=2)
    fig.suptitle(f"Feature Distributions by Size Class {note}")
    save_plot(settings, "03_feature_distributions_by_class.png", rect=(0, 0.05, 1, 0.97))


def plot_period_vs_radius(df: pd.DataFrame, settings: Settings, note: str) -> None:
    labels, colors = class_labels(settings), class_colors(settings)
    plt.figure(figsize=(9, 6))
    sns.scatterplot(
        data=df.assign(planet_class=df["size_class"].map(labels)),
        x="pl_orbper", y="pl_rade", hue="planet_class", palette=colors, alpha=0.6, s=25,
    )
    plt.xscale("log")
    plt.yscale("log")
    plt.axhline(settings.radius_threshold, color="black", linestyle=":")
    plt.title(f"Orbital Period vs. Planet Radius {note}")
    plt.xlabel("Orbital period (days, log scale)")
    plt.ylabel("Radius (Earth radii, log scale)")
    plt.legend(title="Size class")
    save_plot(settings, "04_orbital_period_vs_radius.png")


def plot_correlations(df: pd.DataFrame, settings: Settings, note: str) -> None:
    columns = ["pl_rade", *FEATURE_COLUMNS, "is_small_size"]
    plt.figure(figsize=(9, 7))
    sns.heatmap(df[columns].corr(method="spearman"), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
    plt.title(f"Spearman Correlation Heatmap {note}")
    save_plot(settings, "05_numeric_correlation_heatmap.png")


def plot_overview(df: pd.DataFrame, settings: Settings, note: str) -> None:
    labels, colors = class_labels(settings), class_colors(settings)
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))

    counts = df["size_class"].map(labels).value_counts()
    left.bar(counts.index, counts.values, color=[colors[name] for name in counts.index])
    left.set_title("Size Class Balance")
    left.set_ylabel("Number of planets")

    missing = df[FEATURE_COLUMNS].isnull().mean().sort_values() * 100
    right.barh(missing.index, missing.values, color="gray")
    right.set_title("Missing Values per Feature")
    right.set_xlabel("Missing (%)")
    fig.suptitle(f"Data Overview {note}")
    save_plot(settings, "06_size_classes_and_missing_values.png", rect=(0, 0, 1, 0.95))


def write_findings(df: pd.DataFrame, subset: pd.DataFrame, settings: Settings) -> None:
    small = int(df["is_small_size"].sum())
    transit_small = int(subset["is_small_size"].sum())
    medians = subset.groupby("size_class")[FEATURE_COLUMNS].median().round(3).T
    lines = [
        "EDA FINDINGS",
        f"Validated planets: {len(df):,} (small-size: {small:,}, larger-size: {len(df) - small:,})",
        f"{settings.training_method} planets: {len(subset):,} "
        f"(small-size: {transit_small:,}, larger-size: {len(subset) - transit_small:,})",
        f"Median radius, all planets: {df['pl_rade'].median():.3f} Earth radii",
        "",
        f"Median feature values for {settings.training_method} planets, by size class:",
        medians.to_string(),
        "",
        "Notes",
        "- Size classes come from radius only and do not confirm planetary composition.",
        "- Masses that NASA estimated from the radius were removed to avoid leaking the class into the features.",
        f"- Only {settings.training_method} planets are used for the feature plots: other methods mostly find giants.",
        "- Correlation does not prove causation.",
    ]
    settings.findings_path.write_text("\n".join(lines), encoding="utf-8")


def run_eda(df: pd.DataFrame, settings: Settings) -> None:
    if df.empty:
        raise ValueError("EDA cannot run because the dataset is empty.")

    subset = df[df["discoverymethod"] == settings.training_method]
    if subset.empty:
        raise ValueError(f"No '{settings.training_method}' planets found for the feature plots.")
    note = f"({settings.training_method} planets)"

    print("\n--- Dataset overview ---")
    print(f"Rows: {len(df):,} | {settings.training_method} planets: {len(subset):,}")
    print("\n--- Size categories (all planets) ---")
    print(df["size_class"].value_counts().to_string())
    print(f"\n--- Size categories ({settings.training_method} planets) ---")
    print(subset["size_class"].value_counts().to_string())
    print("\n--- Missing values (all planets) ---")
    print(df.isna().sum().sort_values(ascending=False).to_string())

    sns.set_theme(style="whitegrid")
    plot_radius_distribution(subset, settings, note)
    plot_discovery_methods(df, settings)
    plot_features_by_class(subset, settings, note)
    plot_period_vs_radius(subset, settings, note)
    plot_correlations(subset, settings, note)
    plot_overview(subset, settings, note)
    write_findings(df, subset, settings)
    print(f"EDA plots and findings saved in: {settings.output_dir}")
