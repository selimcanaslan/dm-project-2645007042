from pathlib import Path
import hashlib
import io
import urllib.request
import zipfile

# Ham veriyi depoya eklemek yerine UCI üzerinden indiriyorum
# Aynı veriyle çalıştığımdan emin olmak için dosyanın özet değerini kontrol ediyorum
SOURCE_URL = "https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip"
EXPECTED_SHA256 = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
ROOT = Path(__file__).resolve().parent
DESTINATION = ROOT / "data/raw/online_retail_II.xlsx"

if DESTINATION.exists():
    print(f"Source already exists: {DESTINATION}")
else:
    print("Downloading the original UCI archive...")
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "CustomerSegmentationCourseProject/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        archive_bytes = response.read()
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        candidates = [
            name for name in archive.namelist()
            if Path(name).name == DESTINATION.name
        ]
        if len(candidates) != 1:
            raise ValueError("The archive does not contain exactly one expected workbook.")
        # Arşivin tamamını açmak yerine yalnızca kullanacağım Excel dosyasını alıyorum
        workbook_bytes = archive.read(candidates[0])
        if hashlib.sha256(workbook_bytes).hexdigest() != EXPECTED_SHA256:
            raise ValueError("The downloaded workbook differs from the original analysis source.")
        DESTINATION.parent.mkdir(parents=True, exist_ok=True)
        DESTINATION.write_bytes(workbook_bytes)

with DESTINATION.open("rb") as source_file:
    source_hash = hashlib.file_digest(source_file, "sha256").hexdigest()
if source_hash != EXPECTED_SHA256:
    raise ValueError(
        "The local workbook differs from the original analysis source. "
        "Check data/raw/online_retail_II.xlsx."
    )
print("SHA-256:", source_hash)
