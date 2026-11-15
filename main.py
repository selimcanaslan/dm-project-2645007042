from pathlib import Path
import subprocess
import sys

# Veriyi indirip analizi ve rapor grafiklerini buradan sırayla çalıştırıyorum
# Bir adım hata verirse sonraki adıma geçmeden duruyorum
root = Path(__file__).resolve().parent

for script_name in ["download_data.py", "data_inspection.py", "report_figures.py"]:
    print(f"\nRunning {script_name}...", flush=True)
    command = [sys.executable, str(root / script_name)]
    if script_name == "data_inspection.py":
        command.extend(sys.argv[1:])
    try:
        subprocess.run(command, cwd=root, check=True)
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
