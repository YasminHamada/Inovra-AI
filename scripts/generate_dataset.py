"""Generate the invoices dataset locally.

Folder layout:
    your-project/
    ├── run_generator.py
    └── file-data/        <- the files downloaded from Kaggle
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
SOURCE_DIR = BASE_DIR / "file-data"
WORK_DIR = BASE_DIR / "inv"
ZIP_NAME = BASE_DIR / "dataset"  # creates dataset.zip


def run(*args, cwd, check=True):
    """Run a Python command with the current interpreter, using UTF-8."""
    env = {**os.environ, "PYTHONUTF8": "1"}
    subprocess.run([sys.executable, *args], cwd=cwd, env=env, check=check)


def prepare_workdir() -> Path:
    """Copy the source files, unzip them and return the script's folder."""
    if not SOURCE_DIR.exists():
        sys.exit(f"Folder not found: {SOURCE_DIR}")

    shutil.rmtree(WORK_DIR, ignore_errors=True)
    shutil.copytree(SOURCE_DIR, WORK_DIR)

    for archive in list(WORK_DIR.rglob("files.zip")):
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(archive.parent)

    script = next(WORK_DIR.rglob("generate_invoices.py"), None)
    if script is None:
        sys.exit("generate_invoices.py was not found in file-data")

    return script.parent


def show_sample(dataset_dir: Path, supplier_id: str = "S3"):
    """Open the first invoice of the given supplier."""
    with open(dataset_dir / "ground_truth.json", encoding="utf-8") as f:
        invoices = json.load(f)

    invoice = next((i for i in invoices if i["supplier_id"] == supplier_id), None)
    if invoice is None:
        print(f"No invoice found for supplier {supplier_id}")
        return

    print(invoice["invoice_id"], invoice["supplier_name"])
    Image.open(dataset_dir / invoice["image"]).show()


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    work = prepare_workdir()
    print("Running from:", work)

    run("-m", "pip", "install", "-q",
        "arabic-reshaper", "python-bidi", "fonttools", "pillow", cwd=work)

    run("generate_invoices.py", "--check-fonts", cwd=work, check=False)

    run("generate_invoices.py", "--n", "40", "--out", "dataset",
        "--seed", "42", cwd=work)

    dataset_dir = work / "dataset"
    show_sample(dataset_dir)

    shutil.make_archive(str(ZIP_NAME), "zip", dataset_dir)
    print(f"Dataset compressed: {ZIP_NAME}.zip")


if __name__ == "__main__":
    main()

#python run_generator.py to run the script and generate the dataset. The dataset will be saved as a zip file named dataset.zip in the same directory as the script.    