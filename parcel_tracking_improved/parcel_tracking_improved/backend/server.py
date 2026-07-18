import os
import re
import pandas as pd

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from ocr import extract_text as extract_text_fast
from ocr_handwritten import extract_handwritten
from utils import extract_name, extract_phone, extract_pincode, extract_address, collapse_spaced_digits
from counter_db import init_db, update_counter, get_counts

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

if os.path.exists("parcel_counter.db"):
    os.remove("parcel_counter.db")
init_db()

pin_data = pd.read_csv("pincode_data.csv", encoding="latin-1")
pin_data.columns = pin_data.columns.str.strip()

pincode_col  = next(col for col in pin_data.columns if "pin"      in col.lower())
office_col   = next(col for col in pin_data.columns if "office"   in col.lower())
subdist_col  = next(col for col in pin_data.columns if "sub"      in col.lower())
district_col = next(col for col in pin_data.columns if "district" in col.lower())
state_col    = next(col for col in pin_data.columns if "state"    in col.lower())

pin_data[pincode_col] = pin_data[pincode_col].astype(str).str.strip()


@app.route("/")
def home():
    return send_from_directory("../frontend", "index.html")

@app.route("/dashboard")
@app.route("/dashboard.html")
def dashboard():
    return send_from_directory("../frontend", "dashboard.html")


def get_delivery_center(pincode):
    if pincode == "NOT FOUND" or not pincode:
        return "Pincode Not Found", "", "", "", ""
    match = pin_data[pin_data[pincode_col] == pincode]
    if match.empty:
        return "Pincode Not Found", "", "", "", ""
    row      = match.iloc[0]
    office   = str(row[office_col])
    subdist  = str(row[subdist_col])
    district = str(row[district_col])
    state    = str(row[state_col])
    return f"{office}, {subdist}, {district}, {state}", office, subdist, district, state


@app.route("/upload", methods=["POST"])
def upload_image():
    try:
        if "image" not in request.files:
            return jsonify({"error": "No image uploaded"}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400

        safe_name  = re.sub(r'[^\w.\-]', '_', file.filename)
        image_path = os.path.join(UPLOAD_FOLDER, safe_name)
        file.save(image_path)

        # --- Groq Vision (primary) ---
        text = ""
        try:
            text = extract_handwritten(image_path)
            print("[HAND OCR]:", repr(text))
        except Exception as e:
            print("[HAND OCR ERROR]:", e)

        # --- Tesseract fallback ---
        if not text.strip():
            try:
                text = extract_text_fast(image_path)
                print("[TESSERACT FALLBACK]:", repr(text))
            except Exception as e:
                print("[TESSERACT ERROR]:", e)

        text = collapse_spaced_digits(text)
        print("[FINAL TEXT]:", repr(text))

        name    = extract_name(text)
        phone   = extract_phone(text)
        pincode = extract_pincode(text)
        address = extract_address(text, name, phone, pincode)

        delivery_center, office, subdist, district, state = get_delivery_center(pincode)

        # ✅ Only update counter if a valid delivery center was found
        if delivery_center != "Pincode Not Found":
            update_counter(office, subdist, district, state)

        return jsonify({
            "name":            name,
            "phone":           phone,
            "pincode":         pincode,
            "address":         address,
            "delivery_center": delivery_center,
            "raw_text":        text
        })

    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"error": "Server processing failed: " + str(e)}), 500


@app.route("/lookup-pin", methods=["POST"])
def lookup_pin():
    try:
        data    = request.get_json()
        pincode = str(data.get("pincode", "")).strip()
        name    = data.get("name", "")
        phone   = data.get("phone", "")
        address = data.get("address", "")

        if len(pincode) != 6 or not pincode.isdigit():
            return jsonify({"error": "Please enter a valid 6-digit PIN code"}), 400

        delivery_center, office, subdist, district, state = get_delivery_center(pincode)

        if delivery_center == "Pincode Not Found":
            return jsonify({"error": "PIN code not found in database. Please check and try again."}), 404

        # ✅ Only update counter for valid delivery centers
        update_counter(office, subdist, district, state)

        return jsonify({
            "pincode":         pincode,
            "delivery_center": delivery_center,
            "name":            name,
            "phone":           phone,
            "address":         address
        })

    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"error": "Lookup failed: " + str(e)}), 500


@app.route("/parcel-count", methods=["GET"])
def parcel_count():
    return jsonify(get_counts())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)