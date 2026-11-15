from pathlib import Path
import hashlib
import io
import time
import urllib.error
import urllib.request
import zipfile

# Ham veriyi depoya eklemek yerine UCI üzerinden indiriyorum
# Aynı veriyle çalıştığımdan emin olmak için dosyanın özet değerini kontrol ediyorum
SOURCE_URLS = [
    "https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip",
    "https://raw.githubusercontent.com/bonifasiusx/lrfm-analysis-online-retail-store/8aa7b29ab32bf63eb4274f67645832e452125ebf/online_retail_II.xlsx",
]
EXPECTED_SHA256 = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
ROOT = Path(__file__).resolve().parent
DESTINATION = ROOT / "data/raw/online_retail_II.xlsx"


def download_workbook(source_url):
    request = urllib.request.Request(
        source_url,
        headers={"User-Agent": "CustomerSegmentationCourseProject/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        workbook_bytes = response.read()
    if source_url.endswith(".zip"):
        # Arşivin tamamını açmak yerine yalnızca kullanacağım Excel dosyasını alıyorum
        with zipfile.ZipFile(io.BytesIO(workbook_bytes)) as archive:
            candidates = [name for name in archive.namelist() if Path(name).name == DESTINATION.name]
            if len(candidates) != 1:
                raise ValueError("The archive does not contain exactly one expected workbook.")
            workbook_bytes = archive.read(candidates[0])
    if hashlib.sha256(workbook_bytes).hexdigest() != EXPECTED_SHA256:
        raise ValueError("The downloaded workbook differs from the original analysis source.")
    return workbook_bytes


if DESTINATION.exists():
    print(f"Source already exists: {DESTINATION}")
else:
    # UCI bağlantısı çalışmazsa aynı dosyanın yedeğini deniyorum
    # İki kaynağı da en fazla ikişer kez deneyip yalnızca doğruladığım dosyayı kaydediyorum
    sources = SOURCE_URLS * 2
    for attempt, source_url in enumerate(sources, start=1):
        print(f"Downloading data ({attempt}/{len(sources)}) from {source_url}", flush=True)
        try:
            workbook_bytes = download_workbook(source_url)
            break
        except (urllib.error.URLError, TimeoutError, zipfile.BadZipFile, ValueError) as error:
            print(f"Download failed: {error}", flush=True)
            if attempt < len(sources):
                time.sleep(2)
    else:
        raise SystemExit(
            "All download sources failed. Internet access is required. "
            "Check the connection and run the same command again."
        )
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_bytes(workbook_bytes)

with DESTINATION.open("rb") as source_file:
    source_hash = hashlib.file_digest(source_file, "sha256").hexdigest()
if source_hash != EXPECTED_SHA256:
    raise SystemExit(
        "The local workbook differs from the original analysis source. "
        "Check data/raw/online_retail_II.xlsx."
    )
print("SHA-256:", source_hash)
