import os
import numpy as np
from tensorflow.keras.models import load_model
import uuid

from datetime import datetime
from flask import Flask, request, jsonify
from pymongo import MongoClient, errors
from bson import ObjectId
from dotenv import load_dotenv
from flask_mail import Mail
from DLModelfinctions import preprocess_for_inference
from auth import setup_auth_routes, token_required

# --- Load Environment Variables ---
load_dotenv()
MONGO_URI = os.environ.get("MONGO_URI")
SECRET_KEY = os.environ.get("SECRET_KEY")

# --- Initialize Flask and Flask-Mail ---
app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY

# Mail configuration (reads from .env)
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'True').lower() in ['true', 'on', '1']
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME')

mail = Mail(app) # Initialize Mail with the app

# --- Initialize MongoDB ---
client = MongoClient(MONGO_URI)
db = client[os.environ.get("DATABASE_NAME", "deepblight")]
users_col = db.users
unverified_users_col = db.unverified_users



# ---------------- Load trained model ----------------
model = load_model("DenseNet5d256New.h5")  # update path if needed

# ---------------- Classes ----------------
class_names = ["Early_Blight", "Healthy", "Late_Blight", "Leaf_Roll", "Verticillium_Wilt"]

# Folder to temporarily save uploaded images
UPLOAD_FOLDER = "./uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)



# --- Create Indexes for Collections ---
try:
    users_col.create_index("email", unique=True)
    unverified_users_col.create_index("created_at", expireAfterSeconds=3600)
except errors.OperationFailure as e:
    print(f"Index creation failed (this might be okay if they already exist): {e}")

# --- Setup Authentication Routes ---
setup_auth_routes(app, users_col, unverified_users_col, mail)


# --- API Endpoints ---

@app.route("/")
def home():
    return jsonify({"message": "Flask Auth API running with verification"})


@app.route("/profile", methods=["GET"])
@token_required(users_col, app)
def profile():
    user = request.user
    return jsonify({"message": "profile", "user": user})


# ----------- Endpoint for image upload -----------
@app.route("/upload", methods=["POST"])
@token_required(users_col, app)
def upload_image():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # Strip any client-side path and do a simple sanitize
    filename = os.path.basename(file.filename)           # remove path components
    filename = filename.replace(" ", "_")                # basic sanitization
    if filename == "" or filename.startswith("."):
        return jsonify({"error": "Invalid filename"}), 400

    name, ext = os.path.splitext(filename)
    if ext == "":
        ext = ".jpg"  # fallback extension if none provided

    unique_filename = f"{name}_{uuid.uuid4().hex}{ext}"
    img_path = os.path.join(UPLOAD_FOLDER, unique_filename)

    try:
        # Save the uploaded image temporarily
        file.save(img_path)

        # Process and run inference
        processed_img = preprocess_for_inference(img_path)
        pred_probs = model.predict(processed_img)
        pred_class = np.argmax(pred_probs, axis=1)[0]

        # Print results on server console
        print(f"Predicted class: {class_names[pred_class]}")
        print(f"Class probabilities: {pred_probs[0]}")

        # Prepare JSON response for Android app
        response = {
            "predicted_class": class_names[pred_class],
            "probabilities": pred_probs[0].tolist()
        }

        return jsonify(response), 200
    finally:
        # Clean up temporary file
        try:
            if os.path.exists(img_path):
                os.remove(img_path)
        except Exception:
            pass


if __name__ == "__main__":
    FLASK_HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.environ.get("FLASK_PORT", 5000))
    FLASK_DEBUG = os.environ.get("FLASK_DEBUG", "True").lower() in ['true', 'on', '1']
    
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG, use_reloader=False)

