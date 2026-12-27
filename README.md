# 🚀 Inovra AI — Intelligent Invoice Processing

> 🧾 An end-to-end AI pipeline that turns supplier invoice images into structured, validated, and price-analyzed data.

## 👤 Participant

| Field            | Value                                |
| ---------------- | ------------------------------------ |
| Full Name        | Yasmine Hamada                        |
| Project Name     | Inovra AI                            |
| GitHub Username  | [YasminHamada](https://github.com/YasminHamada) |
| Challenge Batch  | June–July 2026                       |
| Training Program | Large Language Models (LLMs) Program |
| Organization     | [**Edrak for Ai**](https://edrak4ai.com/en) |

---

# 📖 Project Overview

**Inovra AI** is an intelligent invoice processing system that automates the full journey of a supplier invoice — from a raw photo or PDF to a validated database record and an AI-powered price analysis report.

The pipeline is built around a curated dataset of **40 invoice images from 4 suppliers**, a preprocessing stage that normalizes and straightens the images, a multi-model extraction stage powered by **Gemini** vision models with a strict **Pydantic schema**, an evaluation stage that measures extraction quality against ground truth, a two-layer validation stage (data + mathematical), a persistence layer on **PostgreSQL (Supabase)** via **SQLAlchemy**, and finally a **price analysis** stage that compares each new price against the supplier's last known price and produces an LLM-written analysis and recommendation.

The result is a system that not only reads invoices, but *understands* them: it checks that the numbers add up, stores them reliably, and tells the user what changed in pricing and what to do about it.

---

# ✨ Features

* **Dataset Generation** — 40 invoice images collected from 4 different suppliers, covering varied layouts, fonts, and image quality.
* **Image Preprocessing** — automatic resizing and deskewing (straightening tilted scans) before extraction.
* **Multi-Model Data Extraction** — invoice fields extracted with Gemini 3.5 Flash Lite, Gemini 3.8 Flash, and Gemini 4 Hydron, driven by a carefully engineered prompt and a Pydantic schema.
* **Structured Output** — every extraction is validated against a Pydantic model, so the output is always typed and predictable.
* **Evaluation** — extracted data compared against ground truth using **Linear Sum Assignment** with **fuzzy similarity**, producing accuracy and F1 metrics.
* **Two-Layer Validation** — data validation (types, required fields, formats) followed by mathematical validation (line totals, subtotal, tax, and invoice total must reconcile).
* **Database Persistence** — invoices stored in PostgreSQL on Supabase through SQLAlchemy, with three normalized tables: `Invoice`, `Supplier`, and `Invoice Item`. Duplicate invoices are not re-inserted.
* **Price Analysis** — each item's new price is compared with the same supplier's previous price, and an LLM generates an executive summary, key insights, and recommendations.
* **Web Interface** — a clean three-step workflow: Upload → Review → Analyze.

---

# 🛠️ Technologies Used

| Layer                | Technology                                              |
| -------------------- | ------------------------------------------------------- |
| Language             | Python                                                  |
| LLM / Vision Models  | Gemini 3.5 Flash Lite, Gemini 3.8 Flash, Gemini 4 Hydron |
| Schema Validation    | Pydantic                                                |
| Evaluation           | Linear Sum Assignment, fuzzy string similarity          |
| Database             | PostgreSQL (Supabase)                                   |
| ORM                  | SQLAlchemy                                              |
| Image Processing     | Pillow / OpenCV (resize, deskew)                        |
| Interface            | Web UI (Upload → Review → Analyze)                      |

---

# 📁 Project Structure

```text
Inovra-AI/
├── app.py                      # Streamlit entry point (sidebar navigation + page routing)
├── requirements.txt            # Python dependencies
├── style.css                   # Global custom theme
├── .streamlit/
│   └── config.toml             # Streamlit theme configuration
├── ui/
│   ├── upload.py               # Step 1 — upload invoice (image / PDF) and run extraction
│   ├── invoice_review.py       # Step 2 — review, edit, validate and save the invoice
│   ├── analysis_report.py      # Step 3 — price comparison and AI analysis report
│   └── style.py                # Shared UI components (header, steps, cards, sidebar)
├── services/
│   ├── extraction.py           # Gemini client, prompt, Pydantic schema, invoice extraction
│   ├── validation.py           # Data validation + mathematical validation
│   ├── database.py             # SQLAlchemy models (Supplier, Invoice, Invoice Item) and queries
│   └── price_analysis.py       # Price comparison + LLM-generated analysis and recommendations
├── utils/
│   ├── preprocessing.py        # Image resize, page flattening and deskew
│   ├── pdf_handler.py          # PDF → images conversion (PyMuPDF)
│   └── normalization.py        # Drug-name normalization and fuzzy matching
└── scripts/
    ├── generate_dataset.py     # Builds the 40-image / 4-supplier dataset
    └── evaluation              # Evaluation script (Linear Sum Assignment + fuzzy similarity)
```

---

# ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/YasminHamada/Inovra-AI.git
cd Inovra-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Streamlit secrets

The app reads its credentials from Streamlit secrets. Create `.streamlit/secrets.toml` in the project root:

```toml
# Gemini API
GEMINI_API_KEY = "your_gemini_api_key"

# Supabase / PostgreSQL
SUPABASE_DB_URL = "postgresql://<user>:<password>@<host>:<port>/<database>"
PASWORD_DB = "your_database_password"
```

> `.streamlit/secrets.toml` is listed in `.gitignore` — never commit it.

### 5. Initialize the database

The schema is created through the SQLAlchemy models in `services/database.py` (`Supplier_DB`, `Invoice_DB`, `Invoice_Item_DB`):

```bash
python -c "from services.database import create_tables; create_tables()"
```

---

# 🚀 Usage

### Run the web interface

```bash
streamlit run app.py
```

### Run the dataset generator

```bash
python scripts/generate_dataset.py
```

### Run the evaluation

```bash
python scripts/evaluation
```

### The three-step workflow

1. **Upload** — add a PDF or image of the supplier invoice.
2. **Review** — check the extracted items, quantities, discounts, and totals; edit if needed, then click **Check Invoice** to validate.
3. **Analyze** — compare prices against the supplier's history and generate the AI analysis report.

### Pipeline stages

| # | Stage                  | What happens                                                                 |
| - | ---------------------- | ---------------------------------------------------------------------------- |
| 1 | Dataset Generation     | 40 invoice images from 4 suppliers are collected and labeled.                |
| 2 | Preprocessing          | Images are resized and deskewed (tilt corrected).                            |
| 3 | Data Extraction        | Gemini models extract fields using a prompt + Pydantic schema.               |
| 4 | Evaluation             | Extracted data vs. ground truth via Linear Sum Assignment + fuzzy similarity. |
| 5 | Validation             | Data validation, then mathematical validation of totals.                     |
| 6 | Saving in Database     | PostgreSQL (Supabase) + SQLAlchemy; `Invoice`, `Supplier`, `Invoice Item`.    |
| 7 | Price Analysis         | Last price vs. new price per supplier + LLM analysis and recommendation.      |

---

# 📸 Demo

### 1. Upload Invoice

<img width="1357" height="644" alt="upload_page" src="https://github.com/user-attachments/assets/53d177d1-9453-4656-8a0a-16f7e0e8add0" />

### 2. Invoice Review

<img width="1338" height="512" alt="revew1" src="https://github.com/user-attachments/assets/0d04124c-f9fa-4542-88e5-8d57106569e1" />

### 3. Invoice Information

<img width="1337" height="633" alt="r2" src="https://github.com/user-attachments/assets/b23a4da7-6756-4fa8-b3af-d2cb9cee0450" />

### 4. Save Invoice

<img width="1335" height="613" alt="r3" src="https://github.com/user-attachments/assets/f28ed021-0b5d-4113-8909-79fcedf0600d" />

### 5. Price Analysis

<img width="1351" height="644" alt="p1" src="https://github.com/user-attachments/assets/b088f0e0-a48d-467e-b05d-f4b5dc77aa16" />

### 6. Product Price Comparison

<img width="1333" height="599" alt="p2" src="https://github.com/user-attachments/assets/b64e1aed-86c1-4be3-82f7-1651f66b3fb2" />

### 7. AI Analysis Report

<img width="1322" height="558" alt="p3" src="https://github.com/user-attachments/assets/74d4eafb-f4a9-4cdc-8258-c58f3bd450e6" />

---

# 📈 Results

* **Extraction accuracy** — evaluated against ground truth with Linear Sum Assignment and fuzzy similarity, reaching **95% / 100% / 100%** across the evaluated models, with an **F1 score of 96.95%**.
* **Model selection** — the pipeline started with Gemini 3.5 Flash Lite, experimented with Qwen3-VL-Instruct, and settled on a three-model Gemini setup (3.5 Flash Lite, 3.8 Flash, 4 Hydron) for the best balance of accuracy and cost.
* **Validation** — mathematical validation catches inconsistent totals before anything is written to the database.
* **Price intelligence** — the system flags price increases, decreases, unchanged items, and unmatched items, then summarizes them in a readable report.

---

# 🔮 Future Improvements

* Expand the dataset beyond 40 images and 4 suppliers to improve generalization.
* Add support for multi-page and multi-currency invoices.
* Introduce a confidence score per extracted field with human-in-the-loop review for low-confidence values.
* Add historical price trend charts and supplier-level dashboards.
* Containerize the pipeline (Docker) and expose it as a REST API.
* Add automated tests and CI for the extraction, validation, and evaluation stages.

---

# 📚 About the Challenge

This project was developed as part of the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

[Tips Hindawi](https://www.tipshindawi.com/) is the internships department of [**Edrak for Ai**](https://edrak4ai.com/en), and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official [Tips Hindawi](https://www.tipshindawi.com/) website.

---

# 📄 License

This project is shared for educational and portfolio purposes.
