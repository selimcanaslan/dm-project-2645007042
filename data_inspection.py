from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import platform
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import cut_tree, dendrogram, linkage
from sklearn.base import clone
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, MinMaxScaler, StandardScaler
from threadpoolctl import threadpool_limits

# 01 Ayarlar
# Aynı sonuçları alabilmek için rastgele işlemlerde öğrenci numaramın son dört hanesini kullanıyorum
# Dosya yollarını bu dosyanın bulunduğu klasöre göre ayarladım
SEED = 7042
SAMPLE_SIZE = 50000
BASELINE_K = 3
CLUSTER_COUNTS = list(range(2, 9))
ELBOW_COUNTS = list(range(1, 9))
ROOT = Path(__file__).resolve().parent
RAW_PATH = ROOT / "data/raw/online_retail_II.xlsx"
CACHE_PATH = ROOT / "data/cache"
LOCAL_PATH = ROOT / "data/processed"
TABLE_PATH = ROOT / "results/tables"
FIGURE_PATH = ROOT / "results/figures"
for directory in [CACHE_PATH, LOCAL_PATH, TABLE_PATH, FIGURE_PATH]:
    directory.mkdir(parents=True, exist_ok=True)

parser = argparse.ArgumentParser(description="Reproduce the interim segmentation analysis.")
parser.add_argument("--refresh", action="store_true", help="Rebuild the sample cache from Excel.")
arguments = parser.parse_args()

start_time = time.perf_counter()
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 180, "font.size": 11})
thread_limits = threadpool_limits(limits=1)

# 02 Ortak kullandığım fonksiyonlar
# Tabloları ve grafikleri kaydetmek için aynı kodu tekrar yazmak yerine bu fonksiyonları kullanıyorum
# Kümeleme sonuçlarını da aynı ölçütlerle değerlendiriyorum
def save_table(table, name, index=False):
    table.to_csv(TABLE_PATH / f"{name}.csv", index=index, encoding="utf-8-sig", float_format="%.8f")


def save_figure(name):
    plt.tight_layout()
    plt.savefig(FIGURE_PATH / f"{name}.png", bbox_inches="tight")
    plt.close()


def create_rfm(transactions, reference_date):
    # Aynı RFM hesabını tekrar kayıt denemesinde de kullanıyorum
    features = transactions.groupby("Customer ID").agg(
        LastPurchase=("InvoiceDate", "max"),
        Frequency=("Invoice", "nunique"),
        Monetary=("LineTotal", "sum"),
    )
    features["Recency"] = (reference_date - features["LastPurchase"].dt.normalize()).dt.days
    return features[["Recency", "Frequency", "Monetary"]].sort_index()


def create_kmeans(cluster_count):
    # Modeli her yerde aynı başlangıç ayarlarıyla kuruyorum
    return KMeans(n_clusters=cluster_count, n_init=20, random_state=SEED)


def cluster_metrics(space, labels):
    labels = np.asarray(labels)
    # DBSCAN için eksi bir etiketi alan müşterileri puan hesabına katmıyorum
    assigned = labels != -1
    points = np.asarray(space)[assigned]
    groups = labels[assigned]
    sizes = pd.Series(groups).value_counts()
    result = {
        "clusters": len(sizes),
        "noise_fraction": float(1 - assigned.mean()),
        "smallest_cluster": int(sizes.min()) if len(sizes) else 0,
        "largest_cluster_fraction": float(sizes.max() / len(labels)) if len(sizes) else 0.0,
        "silhouette_euclidean": np.nan,
        "davies_bouldin_euclidean": np.nan,
        "valid_metrics": False,
    }

    # Puan hesaplanabilecek en az iki küme varsa değerlendirme yapıyorum
    if 2 <= len(sizes) < len(groups):
        try:
            score = silhouette_score(
                points, groups, sample_size=min(1500, len(groups)), random_state=SEED
            )
        except ValueError:
            score = silhouette_score(points, groups)
        result.update(
            silhouette_euclidean=float(score),
            davies_bouldin_euclidean=float(davies_bouldin_score(points, groups)),
            valid_metrics=True,
        )
    return result


def validation_silhouette(estimator, features):
    # Doğrulama müşterilerine eğitimde öğrendiğim dönüşümü uyguluyorum
    scores = cluster_metrics(estimator[:-1].transform(features), estimator.predict(features))
    return scores["silhouette_euclidean"] if scores["valid_metrics"] else -1.0


def plot_eda(sales, rfm, missing, audit):
    figure, axes = plt.subplots(1, 2, figsize=(11, 4))
    missing["missing_percent"].plot.bar(ax=axes[0], color="#3975a8")
    axes[0].set(ylabel="Missing (%)", title="Missing values in the 50,000-row sample")
    axes[0].tick_params(axis="x", rotation=50)
    axes[1].bar(audit["stage"][:3], audit["remaining_rows"][:3], color=["#3975a8", "#39a89a", "#edb14b"])
    axes[1].set(title="Cleaning flow", ylabel="Transaction rows")
    axes[1].tick_params(axis="x", rotation=25)
    save_figure("01_data_quality")
    figure, axes = plt.subplots(1, 2, figsize=(10, 4))
    for axis, column in zip(axes, ["Quantity", "Price"]):
        axis.hist(np.log1p(sales[column]), bins=45, color="#3975a8", edgecolor="white")
        axis.set(xlabel=f"log(1 + {column})", ylabel="Sales rows", title=f"Positive-sales {column}")
    save_figure("02_transaction_distributions")
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.5))
    for axis, column in zip(axes, rfm.columns):
        axis.hist(np.log1p(rfm[column]), bins=35, color="#39a89a", edgecolor="white")
        axis.set(xlabel=f"log(1 + {column})", ylabel="Customers", title=column)
    save_figure("03_rfm_distributions")
    figure, axes = plt.subplots(2, 3, figsize=(10, 6))
    for column_index, column in enumerate(rfm.columns):
        axes[0, column_index].boxplot(rfm[column], tick_labels=[column], flierprops={"markersize": 2})
        axes[0, column_index].set_title("Original units")
        axes[1, column_index].boxplot(np.log1p(rfm[column]), tick_labels=[column], flierprops={"markersize": 2})
        axes[1, column_index].set_title("log(1 + value)")
    save_figure("04_rfm_boxplots")
    figure, axes = plt.subplots(1, 2, figsize=(9, 4))
    for axis, method in zip(axes, ["pearson", "spearman"]):
        correlation = rfm.corr(method=method)
        save_table(correlation, f"rfm_{method}_correlation", index=True)
        image = axis.imshow(correlation, vmin=-1, vmax=1, cmap="RdBu_r")
        axis.set(
            xticks=range(3),
            yticks=range(3),
            xticklabels=rfm.columns,
            yticklabels=rfm.columns,
            title=f"{method.title()} correlation",
        )
        plt.setp(axis.get_xticklabels(), rotation=30, ha="right")
        for row in range(3):
            for column in range(3):
                axis.text(column, row, f"{correlation.iloc[row, column]:.2f}", ha="center", va="center")
    figure.subplots_adjust(left=0.12, right=0.82, wspace=0.6)
    figure.colorbar(image, ax=axes.ravel().tolist(), shrink=0.8, pad=0.04)
    figure.savefig(FIGURE_PATH / "05_rfm_correlations.png", bbox_inches="tight")
    plt.close(figure)
    country_totals = sales.groupby("Country")["LineTotal"].sum().sort_values(ascending=False)
    save_table(country_totals.rename("sample_sales_gbp").to_frame(), "country_sales", index=True)
    plt.figure(figsize=(9, 4))
    country_totals.head(10).sort_values().plot.barh(color="#3975a8")
    plt.xlabel("Observed positive sales in the sample (GBP)")
    plt.title("Top 10 countries; not full-company revenue")
    save_figure("06_country_sales")


# 03 Veriyi okuma ve örnekleme
# İki sayfayı birleştirip ödevde istendiği gibi önce 50 bin işlem satırı seçiyorum
if not RAW_PATH.exists():
    raise FileNotFoundError("First download the source: python download_data.py")
with RAW_PATH.open("rb") as source_file:
    source_hash = hashlib.file_digest(source_file, "sha256").hexdigest()

cache_key = {
    "source_sha256": source_hash,
    "seed": SEED,
    "sample_size": SAMPLE_SIZE,
    "schema_version": 1,
}
metadata_path = CACHE_PATH / "sample_metadata.json"
sample_path = CACHE_PATH / "sample.csv"
cached = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
string_columns = {name: "string" for name in ["Invoice", "StockCode", "Description", "Country"]}

if not arguments.refresh and sample_path.exists() and cached.get("cache_key") == cache_key:
    print("Loading the verified sample cache...", flush=True)
    sample = pd.read_csv(
        sample_path,
        index_col="source_row",
        dtype={
            **string_columns,
            "Customer ID": "float64",
            "Quantity": "int64",
            "Price": "float64",
        },
        parse_dates=["InvoiceDate"],
    )
    source_metadata = cached["source_metadata"]
else:
    print("Reading both Excel sheets; the first run can take about a minute...", flush=True)
    sheets = pd.read_excel(RAW_PATH, sheet_name=None, dtype=string_columns)
    transactions = pd.concat(sheets.values(), ignore_index=True)
    source_metadata = {
        "sheets": [
            {"sheet": name, "rows": len(table), "columns": len(table.columns)}
            for name, table in sheets.items()
        ],
        "rows": len(transactions),
        "columns": len(transactions.columns),
        "first_invoice_date": str(transactions["InvoiceDate"].min()),
        "last_invoice_date": str(transactions["InvoiceDate"].max()),
    }
    sample = transactions.sample(n=SAMPLE_SIZE, random_state=SEED).copy()
    sample.to_csv(sample_path, index_label="source_row", float_format="%.17g")
    metadata_path.write_text(
        json.dumps({"cache_key": cache_key, "source_metadata": source_metadata}, indent=2),
        encoding="utf-8",
    )
    del transactions, sheets

sample["InvoiceDate"] = pd.to_datetime(sample["InvoiceDate"]).astype("datetime64[us]")
assert len(sample) == SAMPLE_SIZE and sample.index.is_unique
save_table(pd.DataFrame(source_metadata["sheets"]), "source_sheets")

# 04 Sütunlar ve eksik değerler
# Sütunların ne anlama geldiğini ve ne kadar eksik veri olduğunu burada kaydediyorum
# Müşteri numarasını bir ölçüm olarak kullanmıyorum sadece kayıtları bir araya getirmek için tutuyorum
schema = pd.DataFrame(
    [
        ["Invoice", "nominal", "Invoice identifier; C prefix denotes cancellation"],
        ["StockCode", "nominal", "Product identifier"],
        ["Description", "nominal", "Product description"],
        ["Quantity", "ratio for positive sales", "Units; signed adjustments in raw data"],
        ["InvoiceDate", "interval", "Timestamp; differences have meaning, absolute ratios do not"],
        ["Price", "ratio", "Unit price in GBP"],
        ["Customer ID", "nominal", "Customer identifier, not a feature"],
        ["Country", "nominal", "Customer country"],
    ],
    columns=["column", "measurement_level", "meaning"],
)
schema["python_dtype"] = schema["column"].map(sample.dtypes.astype(str))
save_table(schema, "variable_dictionary")
missing = pd.DataFrame({
    "missing_count": sample.isna().sum(),
    "missing_percent": sample.isna().mean() * 100,
})
save_table(missing, "missing_values", index=True)

missing_customer = sample["Customer ID"].isna()
missing_invoices = sample.loc[missing_customer, "Invoice"].unique()
extra_invoice_rows = int((sample["Invoice"].isin(missing_invoices) & ~missing_customer).sum())
customer_rows = sample.dropna(subset=["Customer ID"]).copy()
cancelled = customer_rows["Invoice"].str.upper().str.startswith("C", na=False)
nonpositive_quantity = customer_rows["Quantity"] <= 0
nonpositive_price = customer_rows["Price"] <= 0
sales = customer_rows.loc[~cancelled & ~nonpositive_quantity & ~nonpositive_price].copy()
assert np.allclose(sales["Customer ID"] % 1, 0)
sales["Customer ID"] = sales["Customer ID"].astype("int64").astype("string")

# 05 Temizleme kararları
# Müşterisi belli olmayan kayıtları iptalleri ve pozitif olmayan adet ya da fiyatları ayırdım
# İptalleri önceki satışlarla eşleştirmediğim için hesapladığım tutar net ciroyu göstermiyor
# Tekrar görünen satırların hata olduğundan emin olamadığım için bunları şimdilik tutuyorum
# Bu satırları silmenin etkisine en sonda ayrıca bakıyorum
duplicate_extra = int(sales.duplicated().sum())
sales.loc[sales.duplicated(keep=False)].to_csv(LOCAL_PATH / "duplicate_examples.csv", index=False)
audit = pd.DataFrame(
    [
        ["sample", len(sample), 0, "Fixed 50,000 transaction-row sample"],
        [
            "identified_customers", len(customer_rows), len(sample) - len(customer_rows),
            "Exclude missing Customer ID",
        ],
        [
            "positive_sales", len(sales), len(customer_rows) - len(sales),
            "Exclude cancellation OR quantity <= 0 OR price <= 0",
        ],
        ["duplicate_policy_keep", len(sales), 0, "Keep exact repeats; compare removal separately"],
    ],
    columns=["stage", "remaining_rows", "removed_at_stage", "decision"],
)
save_table(audit, "cleaning_audit")
quality = {
    "cancellation_rows": int(cancelled.sum()),
    "nonpositive_quantity_rows": int(nonpositive_quantity.sum()),
    "nonpositive_price_rows": int(nonpositive_price.sum()),
    "cancel_quantity_disagreement": int((cancelled != nonpositive_quantity).sum()),
    "extra_identified_rows_if_whole_invoice_removed": extra_invoice_rows,
    "exact_duplicate_extra_rows": duplicate_extra,
    "remaining_missing_descriptions": int(sales["Description"].isna().sum()),
}

# 06 Müşteri bazında RFM tablosu
# Her müşteri için son alışverişten geçen günü farklı fatura sayısını ve harcama toplamını hesaplıyorum
# Referans tarih olarak veri döneminin bitişinden bir gün sonrasını alıyorum
# Yalnızca örneklemdeki işlemleri gördüğüm için bunlar müşterinin tam geçmişini anlatmıyor
reference_date = pd.Timestamp(source_metadata["last_invoice_date"]).normalize() + pd.Timedelta(days=1)
sales["LineTotal"] = sales["Quantity"] * sales["Price"]
rfm = create_rfm(sales, reference_date)
assert (rfm > 0).all().all() and not rfm.isna().any().any() and rfm.index.is_unique
rfm.to_csv(LOCAL_PATH / "rfm.csv")

summary = rfm.describe(percentiles=[0.25, 0.5, 0.75, 0.95, 0.99]).T
summary["skewness"] = rfm.skew()
save_table(summary, "rfm_summary", index=True)

# Uç değerleri işaretliyorum ama yüksek harcamalar gerçek olabileceği için müşterileri silmiyorum
quartiles = rfm.quantile([0.25, 0.75])
iqr = quartiles.loc[0.75] - quartiles.loc[0.25]
outliers = (rfm < quartiles.loc[0.25] - 1.5 * iqr) | (rfm > quartiles.loc[0.75] + 1.5 * iqr)
save_table(
    pd.DataFrame({
        "iqr_lower": quartiles.loc[0.25] - 1.5 * iqr,
        "iqr_upper": quartiles.loc[0.75] + 1.5 * iqr,
        "flagged_customers": outliers.sum(),
        "flagged_percent": outliers.mean() * 100,
    }),
    "rfm_outliers",
    index=True,
)

# Hesabı elle de kontrol edebilmek için bir müşterinin kayıtlarını ayrı kaydediyorum
example_customer = rfm.index[0]
sales.loc[sales["Customer ID"] == example_customer].to_csv(LOCAL_PATH / "manual_check_transactions.csv", index=False)
rfm.loc[[example_customer]].to_csv(LOCAL_PATH / "manual_check_expected.csv")

# 07 Veriyi tanımak için grafikler
# Eksikleri dağılımları uç değerleri ve özellikler arasındaki ilişkileri grafiklerle inceliyorum
# Harcama grafiklerinde yalnızca seçtiğim örneklemdeki satışları gösteriyorum
plot_eda(sales, rfm, missing, audit)

# 08 Eğitim test ayrımı ve küme sayısının seçimi
# Müşterilerin yüzde yirmisini test için ayırıp küme sayısını eğitim kısmında seçiyorum
# Beş katlı doğrulamada ölçeklemeyi her seferinde yalnızca eğitim parçasına göre yapıyorum
# Testte aynı dönemdeki başka müşterilerin kümelere nasıl dağıldığına bakıyorum
# Hazır müşteri grubu etiketleri olmadığı için ayrışmayı silhouette ile değerlendiriyorum
train_rfm, test_rfm = train_test_split(rfm, test_size=0.2, random_state=SEED)
assert set(train_rfm.index).isdisjoint(test_rfm.index)
folds = KFold(n_splits=5, shuffle=True, random_state=SEED)
baseline_model = Pipeline([
    ("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
    ("scale", StandardScaler()),
    ("cluster", create_kmeans(BASELINE_K)),
])
print(f"RFM customers: {len(rfm)}; train: {len(train_rfm)}; test: {len(test_rfm)}", flush=True)
print("Searching k=2..8 with five-fold customer-level CV...", flush=True)
search = GridSearchCV(
    baseline_model,
    {"cluster__n_clusters": CLUSTER_COUNTS},
    scoring=validation_silhouette,
    cv=folds,
    n_jobs=1,
    error_score="raise",
    return_train_score=False,
)
search.fit(train_rfm)
cv_results = pd.DataFrame(search.cv_results_)
cv_results["k"] = cv_results["param_cluster__n_clusters"].astype(int)
save_table(
    cv_results[[
        "k",
        "mean_test_score",
        "std_test_score",
        "rank_test_score",
        *[f"split{fold}_test_score" for fold in range(5)],
    ]].sort_values("k"),
    "kmeans_cv",
)

selected_model = search.best_estimator_
selected_k = int(search.best_params_["cluster__n_clusters"])
baseline_model.fit(train_rfm)
test_space = selected_model[:-1].transform(test_rfm)
train_space = selected_model[:-1].transform(train_rfm)
holdout_rows = []
for name, model in [("baseline_k3", baseline_model), ("cv_selected_kmeans", selected_model)]:
    holdout_rows.append({
        "model": name,
        "k": model["cluster"].n_clusters,
        "scope": "untouched_customer_test",
        **cluster_metrics(test_space, model.predict(test_rfm)),
    })
save_table(pd.DataFrame(holdout_rows), "holdout_results")

inertias = []
for cluster_count in ELBOW_COUNTS:
    model = create_kmeans(cluster_count).fit(train_space)
    inertias.append(model.inertia_)
save_table(pd.DataFrame({"k": ELBOW_COUNTS, "training_inertia": inertias}), "elbow_inertia")
figure, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].plot(ELBOW_COUNTS, inertias, "o-", color="#3975a8")
axes[0].set(xlabel="k", ylabel="Training inertia", title="Elbow diagnostic; training customers")
ordered_cv = cv_results.sort_values("k")
axes[1].errorbar(ordered_cv["k"], ordered_cv["mean_test_score"], yerr=ordered_cv["std_test_score"], fmt="o-", capsize=4)
axes[1].set(xlabel="k", ylabel="Held-out-fold silhouette", title="Five-fold CV mean +/- standard deviation")
save_figure("07_cluster_number_selection")

# 09 Ölçekleme seçiminin etkisi
# Üç kümeyi sabit tutarak farklı ölçekleme seçeneklerini aynı eğitim bölmeleriyle deniyorum
# Grupları ortak bir ölçekte değerlendirerek ön işleme seçiminin etkisine bakıyorum
preprocessors = {
    "raw_no_scaling": FunctionTransformer(),
    "standard_only": StandardScaler(),
    "minmax_only": MinMaxScaler(),
    "log_standard": Pipeline([
        ("log", FunctionTransformer(np.log1p)),
        ("scale", StandardScaler()),
    ]),
}
preprocessing_rows = []
for fold_number, (fit_indices, validation_indices) in enumerate(folds.split(train_rfm), start=1):
    fit_rows, validation_rows = train_rfm.iloc[fit_indices], train_rfm.iloc[validation_indices]
    reference_transform = clone(baseline_model[:-1]).fit(fit_rows)
    reference_space = reference_transform.transform(validation_rows)
    for name, preprocessor in preprocessors.items():
        candidate = Pipeline([
            ("preprocess", clone(preprocessor)),
            ("cluster", create_kmeans(BASELINE_K)),
        ])
        candidate.fit(fit_rows)
        preprocessing_rows.append({
            "preprocessing": name,
            "fold": fold_number,
            **cluster_metrics(reference_space, candidate.predict(validation_rows)),
        })
preprocessing_results = pd.DataFrame(preprocessing_rows)
save_table(preprocessing_results, "preprocessing_cv_folds")

# Puan hesaplanamayan denemeleri boş bırakıp kaç katın geçerli olduğunu da kaydediyorum
# Standart sapmayı GridSearchCV ile aynı şekilde hesaplamak için ddof değerini sıfır alıyorum
save_table(
    preprocessing_results.groupby("preprocessing").agg(
        silhouette_mean=("silhouette_euclidean", "mean"),
        silhouette_std=("silhouette_euclidean", lambda values: values.std(ddof=0)),
        dbi_mean=("davies_bouldin_euclidean", "mean"),
        dbi_std=("davies_bouldin_euclidean", lambda values: values.std(ddof=0)),
        valid_folds=("valid_metrics", "sum"),
        smallest_cluster=("smallest_cluster", "min"),
        max_largest_cluster_fraction=("largest_cluster_fraction", "max"),
    ),
    "preprocessing_comparison",
    index=True,
)

# 10 Diğer kümeleme yöntemleri ve uzaklıklar
# Hiyerarşik kümeleme ve DBSCAN için ilk denemeleri eğitim müşterileri üzerinde yapıyorum
# Ward yönteminde Öklid uzaklığını kullanıp average ve complete için Manhattan uzaklığını da deniyorum
# DBSCAN ile bir kümeye girmeyen müşterileri puana katmıyorum ama oranlarını ayrıca kaydediyorum
# Yöntemin kendi uzaklığıyla hesaplanan silhouette puanını da ayrı tutuyorum
print("Comparing hierarchical linkages, distances, and DBSCAN on training customers...", flush=True)
algorithm_rows = [{
    "algorithm": "KMeans",
    "linkage": "none",
    "distance": "euclidean",
    "parameters": f"k={selected_k}",
    "scope": "training_descriptive",
    **cluster_metrics(train_space, selected_model.predict(train_rfm)),
}]
hierarchical_trees = {}

for linkage_name, distance in [
    ("single", "euclidean"),
    ("complete", "euclidean"),
    ("average", "euclidean"),
    ("ward", "euclidean"),
    ("complete", "cityblock"),
    ("average", "cityblock"),
]:
    tree = linkage(train_space, method=linkage_name, metric=distance)
    for cluster_count in CLUSTER_COUNTS:
        labels = cut_tree(tree, n_clusters=cluster_count).ravel()
        metrics = cluster_metrics(train_space, labels)
        try:
            native_score = silhouette_score(
                train_space,
                labels,
                metric=distance,
                sample_size=min(1500, len(train_space)),
                random_state=SEED,
            )
        except ValueError:
            native_score = silhouette_score(train_space, labels, metric=distance)
        metrics["silhouette_native_distance"] = float(native_score)
        algorithm_rows.append({
            "algorithm": "Hierarchical",
            "linkage": linkage_name,
            "distance": distance,
            "parameters": f"k={cluster_count}",
            "scope": "training_descriptive",
            **metrics,
        })
    if distance == "euclidean":
        hierarchical_trees[linkage_name] = tree

for distance in ["euclidean", "manhattan"]:
    for epsilon in [0.2, 0.35, 0.5, 0.75]:
        for min_samples in [5, 10, 20]:
            labels = DBSCAN(eps=epsilon, min_samples=min_samples, metric=distance).fit_predict(train_space)
            algorithm_rows.append({
                "algorithm": "DBSCAN",
                "linkage": "none",
                "distance": distance,
                "parameters": f"eps={epsilon}; min_samples={min_samples}",
                "scope": "training_descriptive",
                **cluster_metrics(train_space, labels),
            })

algorithm_results = pd.DataFrame(algorithm_rows)
save_table(algorithm_results, "algorithm_training_comparison")
figure, axes = plt.subplots(2, 2, figsize=(12, 7))
for axis, (name, tree) in zip(axes.flat, hierarchical_trees.items()):
    dendrogram(
        tree,
        truncate_mode="lastp",
        p=16,
        show_leaf_counts=True,
        leaf_rotation=90,
        leaf_font_size=8,
        ax=axis,
        color_threshold=0,
    )
    axis.set(
        title=f"{name.title()} linkage / Euclidean",
        xlabel="Leaf: train-row index or (branch size)",
        ylabel="Merge distance",
    )
save_figure("08_hierarchical_dendrograms")

# Üç algoritmayı karşılaştırmak için aynı müşteri örneklerini kullanıyorum
sample_size = int(len(train_rfm) * 0.8)
sample_generator = np.random.default_rng(SEED)
comparison_samples = []

for _ in range(5):
    positions = sample_generator.choice(
        len(train_rfm), size=sample_size, replace=False
    )
    comparison_samples.append(train_rfm.iloc[positions])

print("Comparison sample sizes:", [len(sample) for sample in comparison_samples])

comparison_rows = []

for round_number, sample_rfm in enumerate(comparison_samples, start=1):
    preprocessor = clone(selected_model[:-1])
    sample_space = preprocessor.fit_transform(sample_rfm)

    labels = create_kmeans(selected_k).fit_predict(sample_space)
    comparison_rows.append({
        "round": round_number,
        "algorithm": "KMeans",
        **cluster_metrics(sample_space, labels),
    })

    ward_tree = linkage(sample_space, method="ward", metric="euclidean")
    ward_labels = cut_tree(ward_tree, n_clusters=2).ravel()
    comparison_rows.append({
        "round": round_number,
        "algorithm": "Ward",
        **cluster_metrics(sample_space, ward_labels),
    })

    dbscan_labels = DBSCAN(
        eps=0.50,
        min_samples=10,
        metric="euclidean",
    ).fit_predict(sample_space)

    comparison_rows.append({
        "round": round_number,
        "algorithm": "DBSCAN",
        **cluster_metrics(sample_space, dbscan_labels),
    })

comparison_results = pd.DataFrame(comparison_rows)
save_table(comparison_results, "algorithm_subsample_comparison")

comparison_summary = comparison_results.groupby("algorithm", sort=False).agg(
    valid_rounds=("valid_metrics", "sum"),
    silhouette_mean=("silhouette_euclidean", "mean"),
    silhouette_std=("silhouette_euclidean", "std"),
    davies_bouldin_mean=("davies_bouldin_euclidean", "mean"),
    davies_bouldin_std=("davies_bouldin_euclidean", "std"),
    noise_fraction_mean=("noise_fraction", "mean"),
).reset_index()

save_table(comparison_summary, "algorithm_subsample_summary")

# 11 Müşteri grupları ve tekrar kayıtların etkisi
# Eğitimde seçtiğim modelle bütün müşterilerin hangi gruba girdiğini belirliyorum
# Grupları numaralarına göre değil müşteri sayıları ve RFM değerlerine göre yorumluyorum
labelled_rfm = rfm.copy()
labelled_rfm["Cluster"] = selected_model.predict(rfm)
labelled_rfm["Split"] = np.where(labelled_rfm.index.isin(train_rfm.index), "train", "test")
labelled_rfm.to_csv(LOCAL_PATH / "rfm_clusters.csv")
profiles = labelled_rfm.groupby("Cluster").agg(
    customers=("Monetary", "size"),
    recency_median=("Recency", "median"),
    frequency_median=("Frequency", "median"),
    monetary_median=("Monetary", "median"),
    monetary_total=("Monetary", "sum"),
)
profiles["customer_percent"] = profiles["customers"] / len(rfm) * 100
profiles["observed_sales_percent"] = profiles["monetary_total"] / rfm["Monetary"].sum() * 100
save_table(profiles, "cluster_profiles", index=True)
save_table(pd.crosstab(labelled_rfm["Cluster"], labelled_rfm["Split"]), "cluster_sizes_by_split", index=True)
figure, axes = plt.subplots(1, 2, figsize=(11, 4))
profiles["customers"].plot.bar(ax=axes[0], color="#3975a8", rot=0)
axes[0].set(title="Cluster sizes (train model applied to all customers)", ylabel="Customers")
scatter = axes[1].scatter(
    np.log1p(rfm["Frequency"]),
    np.log1p(rfm["Monetary"]),
    c=labelled_rfm["Cluster"],
    cmap="tab10",
    s=8,
    alpha=0.5,
)
axes[1].legend(*scatter.legend_elements(), title="Cluster", loc="best")
axes[1].set(
    xlabel="log(1 + Frequency)",
    ylabel="log(1 + Monetary)",
    title="Two-dimensional view of three-feature clusters",
)
save_figure("09_cluster_profiles")

# Tekrar satırlarını silince sonucun ne kadar değiştiğini aynı müşteriler ve bölmelerle kontrol ediyorum
deduplicated_sales = sales.drop_duplicates(subset=list(sample.columns)).copy()
deduplicated_rfm = create_rfm(deduplicated_sales, reference_date).reindex(rfm.index)
deduplication_rows = []
for policy, features in [("keep_exact_repeats", rfm), ("drop_exact_repeats_assumption", deduplicated_rfm)]:
    for fold_number, (fit_indices, validation_indices) in enumerate(folds.split(train_rfm), start=1):
        fit_ids, validation_ids = train_rfm.index[fit_indices], train_rfm.index[validation_indices]
        model = clone(baseline_model).fit(features.loc[fit_ids])
        reference_transform = clone(baseline_model[:-1]).fit(rfm.loc[fit_ids])
        metrics = cluster_metrics(
            reference_transform.transform(rfm.loc[validation_ids]),
            model.predict(features.loc[validation_ids]),
        )
        deduplication_rows.append({
            "policy": policy,
            "fold": fold_number,
            "observed_monetary_total": float(features["Monetary"].sum()),
            **metrics,
        })
save_table(pd.DataFrame(deduplication_rows), "duplicate_policy_sensitivity")

# 12 Sonuçları ve kullanılan sürümleri kaydetme
# Analizi tekrar çalıştırdığımda karşılaştırabilmek için sonuç özetini ve paket sürümlerini kaydediyorum
environment = {
    package: importlib.metadata.version(package)
    for package in [
        "pandas", "numpy", "openpyxl", "scikit-learn", "scipy", "matplotlib", "threadpoolctl"
    ]
}
run_summary = {
    "seed": SEED,
    "sample_size": SAMPLE_SIZE,
    "source_sha256": source_hash,
    "source": source_metadata,
    "reference_date": str(reference_date.date()),
    "quality_checks": quality,
    "sales_rows": len(sales),
    "customers": len(rfm),
    "train_customers": len(train_rfm),
    "test_customers": len(test_rfm),
    "selected_k": selected_k,
    "best_cv_silhouette": float(search.best_score_),
    "baseline_cv_silhouette": float(
        cv_results.loc[cv_results["k"] == BASELINE_K, "mean_test_score"].iloc[0]
    ),
    "holdout": holdout_rows,
    "python": platform.python_version(),
    "packages": environment,
    "duplicate_policy": "keep; removal is a sensitivity experiment",
    "monetary_scope": "observed positive sales in a row sample; not net lifetime revenue",
    "comparison_scope": "hierarchical and DBSCAN results are descriptive training experiments",
    "silhouette_sampling": (
        "at most 1500 assigned customers, fixed SEED; "
        "small-cluster fallback uses all assigned customers"
    ),
}
(ROOT / "results/run_summary.json").write_text(
    json.dumps(run_summary, indent=2, allow_nan=False), encoding="utf-8"
)

print(audit.to_string(index=False))
print("\nHeld-out customer results:")
print(pd.DataFrame(holdout_rows).to_string(index=False))
print(f"\nSelected k: {selected_k}; figures: {len(list(FIGURE_PATH.glob('*.png')))}")
print(f"Completed in {time.perf_counter() - start_time:.1f} seconds. Outputs: {ROOT / 'results'}")
