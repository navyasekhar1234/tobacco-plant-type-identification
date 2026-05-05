from flask import Flask, render_template, request, redirect, session, url_for, jsonify, flash
import mysql.connector
import os
import re
from werkzeug.utils import secure_filename

import numpy as np
import json
import io
from PIL import Image
from functools import lru_cache

import torch
import torch.nn as nn
from torchvision import models, transforms

app = Flask(__name__)
app.secret_key = "germplasm_secret"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# =========================
# IMAGE UPLOAD SETTINGS
# =========================
SUBTYPE_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "subtype_images")
MAINTYPE_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "maintype_images")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app.config["UPLOAD_FOLDER"] = SUBTYPE_UPLOAD_FOLDER
app.config["SUBTYPE_UPLOAD_FOLDER"] = SUBTYPE_UPLOAD_FOLDER
app.config["MAINTYPE_UPLOAD_FOLDER"] = MAINTYPE_UPLOAD_FOLDER

os.makedirs(app.config["SUBTYPE_UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["MAINTYPE_UPLOAD_FOLDER"], exist_ok=True)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def build_image_filename(code_text: str, original_filename: str):
    ext = original_filename.rsplit(".", 1)[1].lower()
    safe_code = re.sub(r"[^A-Za-z0-9._-]", "_", code_text.strip())
    return f"{safe_code}.{ext}"


def build_main_type_filename(name: str, original_filename: str):
    ext = original_filename.rsplit(".", 1)[1].lower()
    safe_name = re.sub(r"[^A-Za-z0-9]+", "_", name.strip()).strip("_")
    return f"{safe_name}.{ext}"


# =========================
# TYPE PREDICTION (PYTORCH MODEL)
# =========================
TORCH_MODEL_PATH = os.path.join(BASE_DIR, "best_tobacco_model.pth")
CLASS_JSON_PATH = os.path.join(BASE_DIR, "class_names.json")

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("✅ Torch device:", DEVICE)

DEFAULT_CLASS_NAMES = ["Bidi", "Burley", "Country Cheroot"]

if os.path.exists(CLASS_JSON_PATH):
    try:
        with open(CLASS_JSON_PATH, "r", encoding="utf-8") as f:
            CLASS_NAMES = json.load(f)
        print(f" Class names loaded ({len(CLASS_NAMES)}): {CLASS_NAMES}")
    except Exception as e:
        CLASS_NAMES = DEFAULT_CLASS_NAMES
        print(f"Failed to read class_names.json, using defaults. Error: {e}")
else:
    CLASS_NAMES = DEFAULT_CLASS_NAMES
    print(f" class_names.json not found, using defaults: {CLASS_NAMES}")

TORCH_MODEL = None
if not os.path.exists(TORCH_MODEL_PATH):
    print(f" PyTorch model not found: {TORCH_MODEL_PATH}")
else:
    if not CLASS_NAMES:
        print(" Cannot build model because CLASS_NAMES is empty.")
    else:
        try:
            TORCH_MODEL = models.resnet18(weights=None)
            TORCH_MODEL.fc = nn.Linear(TORCH_MODEL.fc.in_features, len(CLASS_NAMES))

            state = torch.load(TORCH_MODEL_PATH, map_location=DEVICE)
            TORCH_MODEL.load_state_dict(state)
            TORCH_MODEL.to(DEVICE)
            TORCH_MODEL.eval()
            print(f" PyTorch model loaded: {TORCH_MODEL_PATH}")
        except Exception as e:
            TORCH_MODEL = None
            print(f" Failed to load model: {e}")

TORCH_TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
])


def prepare_torch_tensor(image_bytes: bytes):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    x = TORCH_TRANSFORM(img).unsqueeze(0)
    return x


# =========================
# IMAGE FINDER - SUBTYPE
# =========================
def find_image_for_subcode(sub_code: str):
    folder = os.path.join(app.static_folder, "subtype_images")
    if not os.path.isdir(folder):
        print("❌ subtype_images folder not found:", folder)
        return None

    sc = (sub_code or "").strip()
    if not sc:
        return None

    if "/" in sc:
        sc = sc.split("/", 1)[1].strip()

    files = os.listdir(folder)

    def match_filename(want: str):
        want_l = want.lower()
        for f in files:
            if f.lower() == want_l:
                return f
        return None

    direct_candidates = [
        f"{sc}.png", f"{sc}.jpg", f"{sc}.jpeg", f"{sc}.webp"
    ]
    for c in direct_candidates:
        hit = match_filename(c)
        if hit:
            return url_for("static", filename=f"subtype_images/{hit}")

    mnum = re.search(r"\d+", sc)
    num = mnum.group(0) if mnum else None
    main_code = re.split(r"[-_\s]+", sc)[0].strip()

    norm_map = {
        "BIDI": "Bidi",
        "Bidi": "Bidi",
        "C.C.": "CC",
        "C.C": "CC",
        "CC": "CC",
        "C.F.": "CF",
        "C.F": "CF",
        "CF": "CF",
        "CW": "CW",
        "TT": "Turkish",
        "Turkish": "Turkish",
        "TURKISH": "Turkish",
        "BURLEY": "BURLEY",
        "Nr": "N.rustica",
        "NR": "N.rustica",
        "N.RUSTICA": "N.rustica",
    }

    prefix = norm_map.get(main_code, main_code)

    candidates = []
    if num:
        candidates += [
            f"{prefix} {num}.png", f"{prefix} {num}.jpg", f"{prefix} {num}.jpeg", f"{prefix} {num}.webp",
            f"{prefix}{num}.png", f"{prefix}{num}.jpg", f"{prefix}{num}.jpeg", f"{prefix}{num}.webp",
            f"{prefix}-{num}.png", f"{prefix}-{num}.jpg", f"{prefix}-{num}.jpeg", f"{prefix}-{num}.webp",
            f"{prefix}_{num}.png", f"{prefix}_{num}.jpg", f"{prefix}_{num}.jpeg", f"{prefix}_{num}.webp",
            f"{main_code} {num}.png", f"{main_code} {num}.jpg", f"{main_code} {num}.jpeg", f"{main_code} {num}.webp",
            f"{main_code}{num}.png", f"{main_code}{num}.jpg", f"{main_code}{num}.jpeg", f"{main_code}{num}.webp",
            f"{main_code}-{num}.png", f"{main_code}-{num}.jpg", f"{main_code}-{num}.jpeg", f"{main_code}-{num}.webp",
            f"{main_code}_{num}.png", f"{main_code}_{num}.jpg", f"{main_code}_{num}.jpeg", f"{main_code}_{num}.webp",
        ]

    candidates += [
        f"{prefix}.png", f"{prefix}.jpg", f"{prefix}.jpeg", f"{prefix}.webp",
        f"{prefix.upper()}.png", f"{prefix.upper()}.jpg", f"{prefix.upper()}.jpeg", f"{prefix.upper()}.webp",
        f"{prefix.lower()}.png", f"{prefix.lower()}.jpg", f"{prefix.lower()}.jpeg", f"{prefix.lower()}.webp",
        f"{main_code}.png", f"{main_code}.jpg", f"{main_code}.jpeg", f"{main_code}.webp",
        f"{main_code.upper()}.png", f"{main_code.upper()}.jpg", f"{main_code.upper()}.jpeg", f"{main_code.upper()}.webp",
    ]

    for c in candidates:
        hit = match_filename(c)
        if hit:
            return url_for("static", filename=f"subtype_images/{hit}")

    return None


# =========================
# IMAGE FINDER - NON FCV MAIN TYPES
# =========================
def find_image_for_maintype(variety_name: str):
    folder = os.path.join(app.static_folder, "maintype_images")
    if not os.path.isdir(folder):
        return None

    files = os.listdir(folder)

    def normalize(text):
        return re.sub(r"[^a-z0-9]", "", text.lower())

    target = normalize(variety_name)

    for f in files:
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            base = os.path.splitext(f)[0]
            if normalize(base) == target:
                return url_for("static", filename=f"maintype_images/{f}")

    return None


# ---------- DB HELPER ----------
def get_db_cursor():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="9959017685",
        database="tobacco_db"
    )
    return db, db.cursor(dictionary=True)


# ---------- MAIN TYPES ----------
MAIN_TYPES = [
    {"code": "ABL", "name": "Advanced Breeding Lines"},
    {"code": "NRPT", "name": "AINRPT Lines"},
    {"code": "ACCM", "name": "Air Cured Cigarette Material"},
    {"code": "BIDI", "name": "Bidi"},
    {"code": "BLACK", "name": "Black Tobacco"},
    {"code": "BURLEY", "name": "Burley"},
    {"code": "BULG", "name": "Bulgarian Material"},
    {"code": "CHE", "name": "Chewing"},
    {"code": "C.F.", "name": "Cigar Filler"},
    {"code": "CW", "name": "Cigar Wrapper"},
    {"code": "CMS", "name": "CMS Lines"},
    {"code": "C.C.", "name": "Country Cheroot"},
    {"code": "DR", "name": "Disease Resistant"},
    {"code": "EAC", "name": "Exotic Air Cured"},
    {"code": "FCV(EX)", "name": "FCV Exotic"},
    {"code": "FCV(I)", "name": "FCV Indigenous"},
    {"code": "FCT", "name": "Fired Cured Tobacco"},
    {"code": "HB", "name": "High Biomass Lines"},
    {"code": "HSY", "name": "High Seed Yield Lines"},
    {"code": "IPR", "name": "Insect Pest Resistant Lines"},
    {"code": "JAC", "name": "Japan Air Cured"},
    {"code": "JATI", "name": "Jati Tobacco"},
    {"code": "LNL", "name": "Low Nicotine Lines"},
    {"code": "MUT", "name": "Mutants"},
    {"code": "Nr", "name": "N. rustica"},
    {"code": "N.sp.", "name": "Nicotiana Species (Wild)"},
    {"code": "NGP", "name": "New Germplasm"},
    {"code": "NLS", "name": "NLS Breeding Lines"},
    {"code": "Released Var.", "name": "Released / Identified Varieties"},
    {"code": "RKN", "name": "Root Knot Resistant Lines"},
    {"code": "TMVR", "name": "TMVRR"},
    {"code": "TT", "name": "Turkish Tobacco"}
]


# ---------- LANDING PAGE ----------
@app.route("/")
def landing():
    return render_template("landing.html")


# ---------- LOGIN PAGE ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db, cursor = get_db_cursor()
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session["user"] = user["username"]
            session["is_admin"] = True
            return redirect("/home")
        else:
            return render_template("login.html", error="Invalid Username or Password")

    return render_template("login.html")


# ---------- HOME PAGE ----------
@app.route("/home")
def home_page():
    if "user" not in session:
        return redirect("/")
    return render_template("home.html", is_admin=session.get("is_admin", False))


# ---------- TYPE PREDICTION PAGE ----------
@app.route("/type-prediction")
def type_prediction_page():
    if "user" not in session:
        return redirect("/")
    return render_template("type_prediction.html", is_admin=session.get("is_admin", False))


# ---------- PREDICT API ----------
@app.route("/predict", methods=["POST"])
def predict():
    if "user" not in session:
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    if TORCH_MODEL is None:
        return jsonify({
            "success": False,
            "error": f"PyTorch model not loaded / file missing: {TORCH_MODEL_PATH}"
        }), 500

    if "image" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"success": False, "error": "Empty filename"}), 400

    try:
        image_bytes = file.read()
        x = prepare_torch_tensor(image_bytes).to(DEVICE)
    except Exception as e:
        return jsonify({"success": False, "error": f"Invalid image: {repr(e)}"}), 400

    try:
        with torch.no_grad():
            outputs = TORCH_MODEL(x)
            probs = torch.softmax(outputs, dim=1).cpu().numpy()[0]

        sorted_idx = np.argsort(probs)[::-1]
        best_idx = int(sorted_idx[0])
        second_idx = int(sorted_idx[1])

        best_prob = float(probs[best_idx])
        second_prob = float(probs[second_idx])

        predicted_label = CLASS_NAMES[best_idx]

        # -----------------------------
        # UNKNOWN / INVALID IMAGE LOGIC
        # -----------------------------
        UNKNOWN_THRESHOLD = 0.95
        MARGIN_THRESHOLD = 0.25

        # Extra safety:
        # If prediction confidence is low OR
        # best and second probs are too close,
        # treat it as unknown
        is_unknown = (
            best_prob < UNKNOWN_THRESHOLD or
            (best_prob - second_prob) < MARGIN_THRESHOLD
        )

        top3 = []
        for i in sorted_idx[:3]:
            top3.append({
                "label": CLASS_NAMES[int(i)],
                "prob": round(float(probs[int(i)]) * 100, 2)
            })

        print("CLASS_NAMES:", CLASS_NAMES)
        print("RAW PROBS:", probs)
        print("BEST:", CLASS_NAMES[best_idx], best_prob)
        print("SECOND:", CLASS_NAMES[second_idx], second_prob)

        if is_unknown:
            print("FINAL PREDICTION: Type Not Found")
            return jsonify({
                "success": False,
                "error": "Type Not Found",
                "confidence": round(best_prob * 100, 2),
                "top3": top3
            }), 200

        print("FINAL PREDICTION:", predicted_label)
        return jsonify({
            "success": True,
            "predicted": predicted_label,
            "confidence": round(best_prob * 100, 2),
            "top3": top3,
            "image_url": ""
        })

    except Exception as e:
        return jsonify({"success": False, "error": f"Prediction failed: {repr(e)}"}), 500
@app.route("/model-status")
def model_status():
    return jsonify({
        "model_path": TORCH_MODEL_PATH,
        "model_exists": os.path.exists(TORCH_MODEL_PATH),
        "class_names": CLASS_NAMES,
        "device": str(DEVICE),
        "model_loaded": TORCH_MODEL is not None
    })


# ---------- CATALOG MENU ----------
@app.route("/catalog-menu")
def catalog_menu():
    if "user" not in session:
        return redirect("/")
    return render_template("catalog_menu.html")


# ---------- FCV ----------
@app.route("/fcv")
def fcv_page():
    if "user" not in session:
        return redirect("/")
    return render_template("fcv.html")


# ---------- NON-FCV ----------
@app.route("/non-fcv")
def non_fcv_page():
    if "user" not in session:
        return redirect("/")

    return render_template("non_fcv.html")


# ---------- NON-FCV VARIETIES ----------
@app.route("/non-fcv/varieties")
def non_fcv_varieties():
    if "user" not in session:
        return redirect("/")

    NON_FCV_VARIETIES = [
        "Bidi",
        "Burley",
        "Chewing",
        "Cigar Filler",
        "Cigar Wrapper",
        "Country Cheroot",
        "Jati",
        "Motihari",
        "Natu",
        "Lanka",
        "Oriental",
        "Rustica",
        "Turkish tobacco",
        "Bulgaria Tobacco",
        "Black tobacco",
        "Wild Nicotiana Species",
    ]

    items = []
    for name in NON_FCV_VARIETIES:
        img_url = find_image_for_maintype(name) or ""
        items.append({"name": name, "img": img_url})

    return render_template(
        "non_fcv_varieties.html",
        items=items,
        is_admin=session.get("is_admin", False)
    )


# ---------- ADMIN UPLOAD NON-FCV MAIN TYPE IMAGE ----------
@app.route("/admin/upload-maintype-image/<path:variety_name>", methods=["GET", "POST"])
def admin_upload_maintype_image(variety_name):
    if "user" not in session or not session.get("is_admin"):
        return redirect("/login")

    current_img = find_image_for_maintype(variety_name)

    if request.method == "POST":
        if "image" not in request.files:
            flash("No file selected", "error")
            return redirect(url_for("admin_upload_maintype_image", variety_name=variety_name))

        file = request.files["image"]

        if file.filename == "":
            flash("Please choose an image", "error")
            return redirect(url_for("admin_upload_maintype_image", variety_name=variety_name))

        if not allowed_file(file.filename):
            flash("Only png, jpg, jpeg, webp files are allowed", "error")
            return redirect(url_for("admin_upload_maintype_image", variety_name=variety_name))

        filename = build_main_type_filename(variety_name, secure_filename(file.filename))
        save_path = os.path.join(app.config["MAINTYPE_UPLOAD_FOLDER"], filename)

        try:
            file.save(save_path)
            flash("Main type image uploaded successfully", "success")
        except Exception as e:
            flash(f"Failed to save image: {str(e)}", "error")
            return redirect(url_for("admin_upload_maintype_image", variety_name=variety_name))

        return redirect(url_for("non_fcv_varieties"))

    return render_template(
        "admin_upload_image.html",
        variety_name=variety_name,
        current_img=current_img
    )


# ---------- GERMPLASM CLICK -> DASHBOARD ----------
@app.route("/germplasm")
def germplasm_page():
    if "user" not in session:
        return redirect("/")
    return redirect(url_for("dashboard"))


# ---------- DASHBOARD ----------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect("/")

    main_types_list = MAIN_TYPES.copy()
    search_query = ""
    filtered_types = main_types_list

    if request.method == "POST":
        search_query = request.form.get("search", "").strip()
        if search_query:
            filtered_types = [
                t for t in main_types_list
                if search_query.lower() in t["name"].lower()
                or search_query.lower() in t["code"].lower()
            ]

    return render_template(
        "dashboard.html",
        main_types=filtered_types,
        search_query=search_query,
        is_admin=session.get("is_admin", False)
    )


# ---------- ACCESSIONS ----------
@app.route("/accessions/<main_type>", methods=["GET", "POST"])
def accessions(main_type):
    if "user" not in session:
        return redirect("/")

    db, cursor = get_db_cursor()
    search_query = request.form.get("search", "").strip() if request.method == "POST" else ""

    if search_query:
        cursor.execute("""
            SELECT DISTINCT accession_code, accession_name
            FROM germplasm
            WHERE accession_code LIKE %s
              AND (accession_code LIKE %s OR accession_name LIKE %s)
            ORDER BY CAST(SUBSTRING_INDEX(accession_code,'-',-1) AS UNSIGNED)
        """, (main_type + '%', f'%{search_query}%', f'%{search_query}%'))
    else:
        cursor.execute("""
            SELECT DISTINCT accession_code, accession_name
            FROM germplasm
            WHERE accession_code LIKE %s
            ORDER BY CAST(SUBSTRING_INDEX(accession_code,'-',-1) AS UNSIGNED)
        """, (main_type + '%',))

    raw_accessions = cursor.fetchall()
    cursor.close()
    db.close()

    # ✅ FORMAT FUNCTION
    def format_text(text):
        if not text:
            return text
        return str(text).strip().title()

    # ✅ APPLY FORMATTING (ONLY NAME CHANGE, CODE SAME)
    accessions = []
    for a in raw_accessions:
        accessions.append({
            "accession_code": a["accession_code"],  # 👈 NO CHANGE
            "accession_name": format_text(a["accession_name"])  # 👈 FIXED
        })

    main_type_full_name = next(
        (mt["name"] for mt in MAIN_TYPES if mt["code"] == main_type),
        main_type
    )

    return render_template(
        "accessions.html",
        main_type=main_type,
        main_type_full_name=main_type_full_name,
        accessions=accessions,
        search_query=search_query,
        is_admin=session.get("is_admin", False)
    )

# ---------- SUBTYPE DETAILS ----------
@app.route("/subtype/<sub_code>")
def subtype_details(sub_code):
    if "user" not in session:
        return redirect("/")

    db, cursor = get_db_cursor()

    cursor.execute("""
        SELECT 
            TRIM(f.feature_name) AS feature_name,
            TRIM(f.feature_value) AS feature_value,
            d.feature_full_name,
            d.description
        FROM features f
        LEFT JOIN feature_decoder d
          ON TRIM(f.feature_name) = TRIM(d.feature_name)
         AND TRIM(f.feature_value) = TRIM(d.code)
        WHERE TRIM(f.sub_code) = %s
        ORDER BY f.feature_name
    """, (sub_code,))

    rows = cursor.fetchall()
    cursor.close()
    db.close()

    # ✅ FORMAT FUNCTION (NEW)
    def format_text(text):
        if not text:
            return text
        return str(text).strip().title()   # 👈 THIS LINE FIXES CAPS ISSUE

    clean_data = []

    for r in rows:
        feature_name = r["feature_full_name"] or r["feature_name"]

        # CASE 1: description exists
        if r["description"] and not str(r["description"]).lower().startswith("value"):
            display_value = r["description"]

        # CASE 2: fallback
        else:
            raw_val = str(r["feature_value"]).strip()

            if raw_val.isdigit():
                continue

            if raw_val.lower().startswith("value"):
                continue

            display_value = raw_val

        clean_data.append({
            "feature_name": format_text(feature_name),   # 👈 UPDATED
            "display_value": format_text(display_value)  # 👈 UPDATED
        })

    img_url = find_image_for_subcode(sub_code)

    return render_template(
        "features.html",
        data=clean_data,
        sub_code=format_text(sub_code),   # 👈 optional (nice UI)
        img_url=img_url,
        is_admin=session.get("is_admin", False)
    )
# ---------- ADMIN IMAGE UPLOAD FOR SUBTYPE ----------
@app.route("/admin/upload-image/<sub_code>", methods=["GET", "POST"])
def admin_upload_image(sub_code):
    if "user" not in session or not session.get("is_admin"):
        return redirect("/login")

    current_img = find_image_for_subcode(sub_code)

    if request.method == "POST":
        if "image" not in request.files:
            flash("No file selected", "error")
            return redirect(url_for("admin_upload_image", sub_code=sub_code))

        file = request.files["image"]

        if file.filename == "":
            flash("Please choose an image", "error")
            return redirect(url_for("admin_upload_image", sub_code=sub_code))

        if not allowed_file(file.filename):
            flash("Only png, jpg, jpeg, webp files are allowed", "error")
            return redirect(url_for("admin_upload_image", sub_code=sub_code))

        filename = build_image_filename(sub_code, secure_filename(file.filename))
        save_path = os.path.join(app.config["SUBTYPE_UPLOAD_FOLDER"], filename)

        try:
            file.save(save_path)
            flash("Image uploaded successfully", "success")
        except Exception as e:
            flash(f"Failed to save image: {str(e)}", "error")
            return redirect(url_for("admin_upload_image", sub_code=sub_code))

        return redirect(url_for("subtype_details", sub_code=sub_code))

    return render_template(
        "admin_upload_image.html",
        sub_code=sub_code,
        current_img=current_img
    )


# ---------- ADMIN EDIT CHARACTERISTICS ----------
@app.route("/admin/edit-characteristics/<sub_code>", methods=["GET", "POST"])
def edit_characteristics(sub_code):
    if "user" not in session or not session.get("is_admin"):
        return redirect("/login")

    db, cursor = get_db_cursor()

    if request.method == "POST":
        cursor.execute("""
            SELECT DISTINCT TRIM(feature_name) AS feature_name
            FROM features
            WHERE TRIM(sub_code) = %s
            ORDER BY feature_name
        """, (sub_code,))
        rows = cursor.fetchall()

        update_cursor = db.cursor()
        for row in rows:
            feature_name = row["feature_name"]
            new_value = request.form.get(feature_name, "").strip()

            if new_value != "":
                update_cursor.execute("""
                    UPDATE features
                    SET feature_value = %s
                    WHERE TRIM(sub_code) = %s
                      AND TRIM(feature_name) = %s
                """, (new_value, sub_code, feature_name))

        update_cursor.close()
        db.commit()
        cursor.close()
        db.close()

        flash("Characteristics updated successfully", "success")
        return redirect(url_for("subtype_details", sub_code=sub_code))

    cursor.execute("""
        SELECT DISTINCT
            TRIM(f.feature_name) AS feature_name,
            TRIM(f.feature_value) AS feature_value,
            COALESCE(
                (
                    SELECT d.feature_full_name
                    FROM feature_decoder d
                    WHERE TRIM(d.feature_name) = TRIM(f.feature_name)
                      AND TRIM(d.code) = TRIM(f.feature_value)
                    LIMIT 1
                ),
                TRIM(f.feature_name)
            ) AS feature_full_name
        FROM features f
        WHERE TRIM(f.sub_code) = %s
        ORDER BY TRIM(f.feature_name)
    """, (sub_code,))
    features = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "edit_characteristics.html",
        sub_code=sub_code,
        features=features
    )


# ---------- ADMIN ADD FEATURE ----------
@app.route("/admin/add-feature/<sub_code>", methods=["POST"])
def add_feature(sub_code):
    if "user" not in session or not session.get("is_admin"):
        return redirect("/login")

    feature_name = request.form.get("feature_name", "").strip()
    feature_value = request.form.get("feature_value", "").strip()

    if not feature_name or not feature_value:
        flash("Feature name and value are required", "error")
        return redirect(url_for("edit_characteristics", sub_code=sub_code))

    db, cursor = get_db_cursor()
    try:
        insert_cursor = db.cursor()
        insert_cursor.execute("""
            INSERT INTO features (sub_code, feature_name, feature_value)
            VALUES (%s, %s, %s)
        """, (sub_code, feature_name, feature_value))
        db.commit()
        insert_cursor.close()
        flash("New feature added successfully", "success")
    except mysql.connector.Error:
        flash("Feature already exists or could not be added", "error")

    cursor.close()
    db.close()
    return redirect(url_for("edit_characteristics", sub_code=sub_code))


# ---------- ADMIN DELETE FEATURE ----------
@app.route("/admin/delete-feature/<sub_code>/<feature_name>")
def delete_feature(sub_code, feature_name):
    if "user" not in session or not session.get("is_admin"):
        return redirect("/login")

    db, cursor = get_db_cursor()
    delete_cursor = db.cursor()
    delete_cursor.execute("""
        DELETE FROM features
        WHERE TRIM(sub_code) = %s AND feature_name = %s
    """, (sub_code, feature_name))
    db.commit()
    delete_cursor.close()
    cursor.close()
    db.close()

    flash("Feature deleted successfully", "success")
    return redirect(url_for("edit_characteristics", sub_code=sub_code))


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, port=5001)