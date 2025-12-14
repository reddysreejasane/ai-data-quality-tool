from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import os
import pandas as pd
from data_quality.dq_engine import DataQualityEngine
from data_quality.image_quality import ImageQuality
import yaml
import mimetypes

# For PDF processing
try:
    from PyPDF2 import PdfReader
except ImportError:
    PdfReader = None

# ----------------- CONFIG -----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"  # Needed for flash messages

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load config and initialize engines
dq = DataQualityEngine()
cfg = yaml.safe_load(open("config.yaml"))
iq = ImageQuality(cfg)

# ----------------- ROUTES -----------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "dataset" not in request.files:
            flash("No file part")
            return redirect(request.url)
        
        file = request.files["dataset"]
        if file.filename == "":
            flash("No selected file")
            return redirect(request.url)

        # Save uploaded file
        path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(path)

        # Detect MIME type
        mime_type, _ = mimetypes.guess_type(path)

        # ----------------- PROCESS FILE BASED ON TYPE -----------------
        df = None
        preview = ""
        report = {}

        # ---------- CSV / Excel ----------
        if mime_type in ["text/csv", "application/vnd.ms-excel"] or file.filename.endswith((".csv", ".xls", ".xlsx")):
            try:
                if file.filename.endswith(".csv"):
                    df = pd.read_csv(path, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(path, encoding="latin1", engine="python", on_bad_lines="skip")
            except pd.errors.ParserError:
                df = pd.read_csv(path, encoding="latin1", engine="python", on_bad_lines="skip")
            except Exception as e:
                flash(f"Error reading file: {str(e)}")
                return redirect(request.url)

            # Handle missing 'label' column
            if "label" not in df.columns:
                df["label"] = "neutral"

            # Run data quality engine
            cleaned, report = dq.run(df)
            cleaned_file = "cleaned.csv"
            cleaned.to_csv(cleaned_file, index=False)
            preview = cleaned.head().to_html(classes="table table-striped", index=False)

        # ---------- PDF ----------
        elif mime_type == "application/pdf" or file.filename.endswith(".pdf"):
            if PdfReader is None:
                flash("PyPDF2 not installed. Cannot process PDF files.")
                return redirect(request.url)
            try:
                reader = PdfReader(path)
                text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
                df = pd.DataFrame({"text": text.splitlines()})
                if "label" not in df.columns:
                    df["label"] = "neutral"
                cleaned, report = dq.run(df)
                cleaned_file = "cleaned.csv"
                cleaned.to_csv(cleaned_file, index=False)
                preview = cleaned.head().to_html(classes="table table-striped", index=False)
            except Exception as e:
                flash(f"Error processing PDF: {str(e)}")
                return redirect(request.url)

        # ---------- Images ----------
        elif mime_type and mime_type.startswith("image/"):
            try:
                report = iq.run(path)  # Use ImageQuality engine
                preview = f"<p>Image processed: {file.filename}</p>"
            except Exception as e:
                flash(f"Error processing image: {str(e)}")
                return redirect(request.url)

        # ---------- Other / Unknown ----------
        else:
            flash("Unsupported file type. Attempting raw text processing.")
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
                df = pd.DataFrame({"text": text.splitlines()})
                if "label" not in df.columns:
                    df["label"] = "neutral"
                cleaned, report = dq.run(df)
                cleaned_file = "cleaned.csv"
                cleaned.to_csv(cleaned_file, index=False)
                preview = cleaned.head().to_html(classes="table table-striped", index=False)
            except Exception as e:
                flash(f"Cannot process this file: {str(e)}")
                return redirect(request.url)

        # Render results
        return render_template("results.html", report=report, preview=preview)

    return render_template("index.html")


@app.route("/download")
def download():
    cleaned_file = "cleaned.csv"
    if os.path.exists(cleaned_file):
        return send_file(cleaned_file, as_attachment=True)
    else:
        flash("No cleaned file available to download.")
        return redirect(url_for("index"))


# ----------------- RUN APP -----------------
if __name__ == "__main__":
    app.run(debug=True)
