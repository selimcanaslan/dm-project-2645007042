from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
FIGURE_PATH = ROOT / "results/report_figures"


def create_report_figures(output_path=FIGURE_PATH):
    # Rapordaki çizimleri analizde oluşan tablolardan yeniden hazırlıyorum
    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    rfm = pd.read_csv(ROOT / "data/processed/rfm.csv", index_col="Customer ID")
    missing = pd.read_csv(ROOT / "results/tables/missing_values.csv", index_col=0)
    cv = pd.read_csv(ROOT / "results/tables/kmeans_cv.csv")
    elbow = pd.read_csv(ROOT / "results/tables/elbow_inertia.csv")
    titles = ["Güncellik (R)", "Sıklık (F)", "Parasal değer (M)"]

    def save(name):
        plt.tight_layout(pad=0.6)
        plt.savefig(output_path / name, bbox_inches="tight")
        plt.close()

    # Yazı boyutlarını ve renkleri raporda kullandığım şekilde tutuyorum
    with plt.rc_context({
        "font.family": "DejaVu Serif",
        "font.size": 9,
        "axes.titlesize": 10,
        "savefig.dpi": 240,
    }):
        figure, axis = plt.subplots(figsize=(3.35, 1.65))
        values = missing.loc[["Description", "Customer ID"], "missing_percent"]
        axis.barh(["Ürün açıklaması", "Müşteri numarası"], values, color="#507fa3", height=0.5)
        axis.set(xlabel="Eksik kayıt oranı (%)", xlim=(0, 28))
        for position, value in enumerate(values):
            axis.text(
                value + 0.5, position, f"%{value:.2f}".replace(".", ","),
                va="center", fontsize=8,
            )
        axis.spines[["top", "right"]].set_visible(False)
        save("report_missing.png")

        figure, axes = plt.subplots(1, 3, figsize=(6.95, 1.95))
        for axis, column, title in zip(axes, rfm.columns, titles):
            axis.hist(
                np.log1p(rfm[column]), bins=30, color="#507fa3",
                edgecolor="white", linewidth=0.25,
            )
            axis.set(title=title, xlabel="log(1 + değer)", ylabel="Müşteri sayısı")
            axis.spines[["top", "right"]].set_visible(False)
        save("report_distributions.png")

        figure, axis = plt.subplots(figsize=(3.35, 2.1))
        axis.boxplot(
            np.log1p(rfm).to_numpy(), tick_labels=["R", "F", "M"],
            flierprops={"markersize": 2.0, "alpha": 0.45},
            medianprops={"color": "#b14b31"},
        )
        axis.set(ylabel="log(1 + değer)")
        axis.spines[["top", "right"]].set_visible(False)
        save("report_boxplots.png")

        correlation = rfm.corr(method="spearman")
        figure, axis = plt.subplots(figsize=(3.35, 2.55))
        image = axis.imshow(correlation, vmin=-1, vmax=1, cmap="RdBu_r")
        axis.set(
            xticks=range(3), yticks=range(3),
            xticklabels=["R", "F", "M"], yticklabels=["R", "F", "M"],
        )
        for row in range(3):
            for column in range(3):
                value = correlation.iloc[row, column]
                axis.text(
                    column, row, f"{value:.2f}".replace(".", ","),
                    ha="center", va="center",
                    color="white" if abs(value) > 0.7 else "black",
                )
        figure.colorbar(image, ax=axis, shrink=0.9)
        save("report_correlation.png")

        figure, axes = plt.subplots(1, 2, figsize=(6.95, 2.25))
        axes[0].plot(elbow["k"], elbow["training_inertia"], "o-", markersize=4, color="#507fa3")
        axes[0].set(title="Dirsek yöntemi", xlabel="Küme sayısı (k)", ylabel="Küme içi kareler toplamı")
        axes[1].errorbar(
            cv["k"], cv["mean_test_score"], yerr=cv["std_test_score"],
            fmt="o-", capsize=3, markersize=4, color="#507fa3",
        )
        axes[1].set(title="Beş katlı doğrulama", xlabel="Küme sayısı (k)", ylabel="Ortalama silhouette")
        for axis in axes:
            axis.spines[["top", "right"]].set_visible(False)
        save("report_selection.png")

        # Word içinde rahat okunması için iki geniş grafiğin dikey sürümünü de çiziyorum
        plt.rcParams.update({"font.size": 8, "axes.titlesize": 9})
        figure, axes = plt.subplots(3, 1, figsize=(3.35, 3.7))
        for axis, column, title in zip(axes, rfm.columns, titles):
            axis.hist(
                np.log1p(rfm[column]), bins=30, color="#507fa3",
                edgecolor="white", linewidth=0.25,
            )
            axis.set(title=title, xlabel="log(1 + değer)", ylabel="Müşteri")
            axis.spines[["top", "right"]].set_visible(False)
        figure.tight_layout(pad=0.5, h_pad=0.6)
        figure.savefig(output_path / "report_distributions_word.png", bbox_inches="tight")
        plt.close(figure)

        figure, axes = plt.subplots(2, 1, figsize=(3.35, 3.15))
        axes[0].plot(elbow["k"], elbow["training_inertia"], "o-", markersize=3, color="#507fa3")
        axes[0].set(title="Dirsek yöntemi", xlabel="Küme sayısı (k)", ylabel="Kareler toplamı")
        axes[1].errorbar(
            cv["k"], cv["mean_test_score"], yerr=cv["std_test_score"],
            fmt="o-", capsize=3, markersize=3, color="#507fa3",
        )
        axes[1].set(title="Beş katlı doğrulama", xlabel="Küme sayısı (k)", ylabel="Ortalama silhouette")
        for axis in axes:
            axis.spines[["top", "right"]].set_visible(False)
        figure.tight_layout(pad=0.5, h_pad=0.6)
        figure.savefig(output_path / "report_selection_word.png", bbox_inches="tight")
        plt.close(figure)


if __name__ == "__main__":
    create_report_figures()
    print(f"Report figures: {FIGURE_PATH}")
