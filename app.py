import os
import sqlite3
import uuid
from routes.clothing_routes import clothing_bp
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from database.db import get_connection
from datetime import date

app = Flask(__name__)
print("STATIC FOLDER:", app.static_folder)
app.register_blueprint(clothing_bp)



# Image upload settings
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "images")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB


# Check that the uploaded file is an image
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )




# Create the database and clothes table
def create_database():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS clothes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            photo TEXT,
            type TEXT NOT NULL,
            color TEXT NOT NULL,
            occasion TEXT,
            season TEXT,
            size TEXT,
            purchase_date TEXT,
            rating INTEGER DEFAULT 0,
            last_worn TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Get all clothes from the database
@app.route("/get_clothes", methods=["GET"])
def get_clothes():
    connection = get_connection()

    clothes = connection.execute("""
        SELECT *
        FROM clothes
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return jsonify([dict(item) for item in clothes])


# Add a new clothing item
@app.route("/add_clothing", methods=["POST"])
def add_clothing():
    category = request.form.get("type", "").strip()
    color = request.form.get("color", "").strip()

    occasion = request.form.get("occasion", "").strip()
    season = request.form.get("season", "").strip()
    size = request.form.get("size", "").strip()

    purchase_date = request.form.get("purchase_date", "").strip()
    last_worn = request.form.get("last_worn", "").strip()
    today = date.today()

    try:
        purchase = date.fromisoformat(purchase_date) if purchase_date else None
        worn = date.fromisoformat(last_worn) if last_worn else None
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Please enter valid dates."
        }), 400

    if purchase and purchase > today:
        return jsonify({
            "success": False,
            "message": "Purchase Date cannot be in the future."
        }), 400

    if worn and worn > today:
        return jsonify({
            "success": False,
            "message": "Last Worn date cannot be in the future."
        }), 400

    if purchase and worn and worn < purchase:
        return jsonify({
            "success": False,
            "message": "Last Worn date cannot be earlier than Purchase Date."
        }), 400

    try:
        rating = int(request.form.get("rating", 5))
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Rating must be a number."
        }), 400

    if not category or not color:
        return jsonify({
            "success": False,
            "message": "Please enter a category and color."
        }), 400

    if rating < 1 or rating > 5:
        return jsonify({
            "success": False,
            "message": "Rating must be between 1 and 5."
        }), 400

    photo = request.files.get("photo")

    if not photo or photo.filename == "":
        return jsonify({
            "success": False,
            "message": "Please choose a clothing photo."
        }), 400

    if not allowed_file(photo.filename):
        return jsonify({
            "success": False,
            "message": "Please upload a PNG, JPG, JPEG, WEBP, or GIF image."
        }), 400

    # Create a unique filename for the image
    original_filename = secure_filename(photo.filename)
    extension = original_filename.rsplit(".", 1)[1].lower()
    image_filename = f"{uuid.uuid4().hex}.{extension}"

    image_path = os.path.join(UPLOAD_FOLDER, image_filename)

    # Save the uploaded image
    photo.save(image_path)

    try:
        connection = get_connection()

        cursor = connection.execute("""
            INSERT INTO clothes (
                photo,
                type,
                color,
                occasion,
                season,
                size,
                purchase_date,
                rating,
                last_worn
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            image_filename,
            category,
            color,
            occasion,
            season,
            size,
            purchase_date,
            rating,
            last_worn
        ))

        connection.commit()
        new_id = cursor.lastrowid
        connection.close()

        return jsonify({
            "success": True,
            "message": "Clothing item saved successfully!",
            "id": new_id
        })

    except Exception:
        # Remove the image if saving to the database fails
        if os.path.exists(image_path):
            os.remove(image_path)

        return jsonify({
            "success": False,
            "message": "Something went wrong while saving the clothing item."
        }), 500

create_database()
# Run the application
if __name__ == "__main__":
    
    app.run(debug=True, port=8000)
    
