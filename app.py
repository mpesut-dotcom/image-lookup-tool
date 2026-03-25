import os
import re
import io
import zipfile
from flask import Flask, render_template, request, send_from_directory, send_file, jsonify

app = Flask(__name__)

SLIKE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slike")


def extract_code(filename):
    """Extract the number code from a filename.
    - IdeaCard_512x768_72dpi_107.jpg -> '107'
    - 1 Palm Tree_LR.jpg -> '1'
    """
    name = os.path.splitext(filename)[0]

    # IdeaCard format: last segment after underscore
    idea_match = re.match(r"IdeaCard_.*_(\d+)$", name)
    if idea_match:
        return idea_match.group(1)

    # Other format: leading number before space
    other_match = re.match(r"^(\d+)\s", name)
    if other_match:
        return other_match.group(1)

    return None


def build_index():
    """Build a mapping of code -> list of (filename, code_as_stored)."""
    index = {}
    for fname in os.listdir(SLIKE_FOLDER):
        if not fname.lower().endswith((".jpg", ".jpeg")):
            continue
        code = extract_code(fname)
        if code is not None:
            index.setdefault(code, []).append(fname)
    return index


def find_images(query_code, index):
    """Find images matching a query code.
    - If query has leading zeros (e.g. '001'), only exact match.
    - If query has no leading zeros (e.g. '1'), also match zero-padded versions.
    Returns (matches, warnings).
    """
    query_code = query_code.strip()
    if not query_code:
        return [], []

    matches = []
    warnings = []

    has_leading_zeros = len(query_code) > 1 and query_code.startswith("0")

    if has_leading_zeros:
        # Exact match only
        if query_code in index:
            matches.extend(index[query_code])
    else:
        # Exact match
        if query_code in index:
            matches.extend(index[query_code])

        # Also try zero-padded versions
        numeric_val = int(query_code)
        fuzzy_matches = []
        for stored_code, files in index.items():
            if stored_code == query_code:
                continue  # already added
            try:
                if int(stored_code) == numeric_val and stored_code != query_code:
                    fuzzy_matches.extend(files)
            except ValueError:
                continue

        if fuzzy_matches:
            matches.extend(fuzzy_matches)
            # Only warn if there are genuinely multiple images (exact + padded)
            if query_code in index:
                padded_codes = [
                    extract_code(f) for f in fuzzy_matches
                ]
                warnings.append(
                    f"Code '{query_code}' also matched zero-padded version(s): "
                    f"{', '.join(set(padded_codes))}. "
                    f"Specify the padded code (e.g. '{padded_codes[0]}') to get only that match."
                )

    return matches, warnings


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/search", methods=["POST"])
def search():
    data = request.get_json()
    codes_raw = data.get("codes", "")
    codes = [c.strip() for c in codes_raw.split(",") if c.strip()]

    index = build_index()
    results = []
    all_warnings = []

    for code in codes:
        files, warnings = find_images(code, index)
        all_warnings.extend(warnings)
        for f in files:
            actual_code = extract_code(f) or code
            results.append({"filename": f, "code": actual_code})

    # Deduplicate while preserving order
    seen = set()
    unique_results = []
    for r in results:
        if r["filename"] not in seen:
            seen.add(r["filename"])
            unique_results.append(r)

    return jsonify({"results": unique_results, "warnings": all_warnings})


@app.route("/images/<path:filename>")
def serve_image(filename):
    return send_from_directory(SLIKE_FOLDER, filename)


@app.route("/download/<path:filename>")
def download_image(filename):
    return send_from_directory(SLIKE_FOLDER, filename, as_attachment=True)


@app.route("/download_zip", methods=["POST"])
def download_zip():
    data = request.get_json()
    filenames = data.get("filenames", [])
    group_name = data.get("group_name", "images")

    # Sanitize group name for zip filename
    safe_name = re.sub(r'[^\w\-]', '_', group_name)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in filenames:
            # Prevent path traversal
            safe_fname = os.path.basename(fname)
            filepath = os.path.join(SLIKE_FOLDER, safe_fname)
            if os.path.isfile(filepath):
                zf.write(filepath, safe_fname)
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{safe_name}.zip",
    )


if __name__ == "__main__":
    import sys
    debug = "--debug" in sys.argv
    app.run(debug=debug, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
