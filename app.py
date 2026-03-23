import os
import io
import csv
import logging

from flask import Flask, request, render_template, send_file, flash, redirect, url_for
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

app = Flask(__name__)
# SECRET_KEY must be set in production via an environment variable to keep
# flash messages valid across server restarts.
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))

ALLOWED_EXTENSIONS = {"csv"}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


def allowed_file(filename: str) -> bool:
    return (
        "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def csv_to_excel(file_stream, original_filename: str) -> io.BytesIO:
    """Convert a CSV file stream to a formatted Excel workbook."""
    # Read CSV content
    content = file_stream.read()

    # Detect encoding: try UTF-8 with BOM first, then UTF-8, then latin-1
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("Could not decode the CSV file. Please check its encoding.")

    # Parse CSV (try semicolons and commas as possible delimiters)
    sample = text.strip()
    if not sample:
        raise ValueError("The CSV file is empty.")

    try:
        dialect = csv.Sniffer().sniff(sample[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel  # fall back to comma delimiter
    reader = csv.reader(io.StringIO(text), dialect)
    rows = list(reader)

    if not rows:
        raise ValueError("The CSV file is empty.")

    # Create workbook
    wb = Workbook()
    ws = wb.active
    sheet_name = os.path.splitext(original_filename)[0][:31]  # Excel limit: 31 chars
    ws.title = sheet_name if sheet_name else "Data"

    # Styles
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=12)
    header_fill = PatternFill(fill_type="solid", fgColor="2E75B6")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    data_font = Font(name="Calibri", size=11)
    alt_fill = PatternFill(fill_type="solid", fgColor="DCE6F1")  # Light blue for alternate rows

    thin_side = Side(style="thin", color="BFBFBF")
    thin_border = Border(
        left=thin_side, right=thin_side, top=thin_side, bottom=thin_side
    )

    # Write header row
    header_row = rows[0]
    for col_idx, header_value in enumerate(header_row, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header_value.strip())
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    # Write data rows
    for row_idx, row in enumerate(rows[1:], start=2):
        for col_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value.strip())
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")
            if row_idx % 2 == 0:
                cell.fill = alt_fill

    # Auto-fit column widths
    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_length = 0
        for cell in col_cells:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        adjusted_width = min(max_length + 4, 60)
        ws.column_dimensions[get_column_letter(col_idx)].width = adjusted_width

    # Freeze header row
    ws.freeze_panes = "A2"

    # Auto-filter on header row
    if header_row:
        ws.auto_filter.ref = ws.dimensions

    # Row height for header
    ws.row_dimensions[1].height = 30

    # Save to BytesIO
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        flash("No se seleccionó ningún archivo.", "error")
        return redirect(url_for("index"))

    file = request.files["file"]

    if file.filename == "":
        flash("No se seleccionó ningún archivo.", "error")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("Solo se permiten archivos con extensión .CSV.", "error")
        return redirect(url_for("index"))

    try:
        excel_stream = csv_to_excel(file.stream, file.filename)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    except Exception:
        app.logger.exception("Unexpected error while converting file '%s'", file.filename)
        flash("Ocurrió un error al convertir el archivo. Verifique que sea un CSV válido.", "error")
        return redirect(url_for("index"))

    base_name = os.path.splitext(file.filename)[0]
    download_name = f"{base_name}.xlsx"

    return send_file(
        excel_stream,
        as_attachment=True,
        download_name=download_name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(debug=False)
