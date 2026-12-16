from storage import upload_image, delete_image, get_image_url
from routes.clothing_routes import clothing_bp
from flask import Flask, render_template, request, jsonify
import json
from database.db import get_connection
from datetime import date



app = Flask(__name__)
print("STATIC FOLDER:", app.static_folder)
app.register_blueprint(clothing_bp)



# Image upload settings


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}


app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB


# Check that the uploaded file is an image
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )




def create_database():


    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS clothes (
            id BIGSERIAL PRIMARY KEY,
            photo TEXT,
            type TEXT NOT NULL,
            color TEXT NOT NULL,
            occasion TEXT,
            season TEXT,
            size TEXT,
            purchase_date TEXT,
            rating INTEGER DEFAULT 0,
            last_worn TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.execute("""
            CREATE TABLE IF NOT EXISTS saved_outfits (
            id BIGSERIAL PRIMARY KEY,
            occasion TEXT NOT NULL,
            season TEXT NOT NULL,
            items JSONB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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

    result = []

    for item in clothes:
        clothing = dict(item)
        clothing["photo_url"] = get_image_url(clothing["photo"])
        result.append(clothing)

    return jsonify(result)


@app.route("/save_outfit", methods=["POST"])
def save_outfit():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data."
        }), 400

    occasion = data.get("occasion")
    season = data.get("season")
    items = data.get("items")

    if not isinstance(occasion, str) or not occasion.strip():
        return jsonify({
            "success": False,
            "message": "Please select an occasion."
        }), 400

    if not isinstance(season, str) or not season.strip():
        return jsonify({
            "success": False,
            "message": "Please select a season."
        }), 400

    if not isinstance(items, list) or not items:
        return jsonify({
            "success": False,
            "message": "There is no outfit to save."
        }), 400

    item_ids = []

    for value in items:
        if isinstance(value, bool):
            return jsonify({
                "success": False,
                "message": "Invalid clothing item."
            }), 400

        try:
            item_id = int(value)
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "Invalid clothing item."
            }), 400

        if item_id <= 0:
            return jsonify({
                "success": False,
                "message": "Invalid clothing item."
            }), 400

        item_ids.append(item_id)

    item_ids = list(dict.fromkeys(item_ids))

    connection = None

    try:
        connection = get_connection()

        rows = connection.execute(
            "SELECT id FROM clothes WHERE id = ANY(%s)",
            (item_ids,)
        ).fetchall()

        existing_ids = {row["id"] for row in rows}

        if existing_ids != set(item_ids):
            connection.close()
            return jsonify({
                "success": False,
                "message": "Some clothing items no longer exist."
            }), 400

        cursor = connection.execute("""
            INSERT INTO saved_outfits (occasion, season, items)
            VALUES (%s, %s, %s::jsonb)
            RETURNING id
        """, (
            occasion.strip(),
            season.strip(),
            json.dumps(item_ids)
        ))

        outfit_id = cursor.fetchone()["id"]
        connection.commit()
        connection.close()

        return jsonify({
            "success": True,
            "message": "Outfit saved successfully!",
            "id": outfit_id
        })

    except Exception as e:
        if connection is not None:
            connection.rollback()
            connection.close()

        print("Save outfit error:", e)

        return jsonify({
            "success": False,
            "message": "Could not save outfit."
        }), 500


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


    try:
        image_filename = upload_image(photo, photo.mimetype)
    except Exception as e:
        print("Image upload error:", e)
        return jsonify({"success": False, "message": "Image upload failed."}), 500
    connection = None

    try:
        connection = get_connection()

        cursor = connection.execute("""
            INSERT INTO clothes (
                photo, type, color, occasion, season, size,
                purchase_date, rating, last_worn
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            image_filename, category, color, occasion, season, size,
            purchase_date, rating, last_worn
        ))

        new_id = cursor.fetchone()["id"]
        connection.commit()

    except Exception as e:
        if connection is not None:
            connection.rollback()
            connection.close()

        try:
            delete_image(image_filename)
        except Exception as cleanup_error:
            print("Image cleanup error:", cleanup_error)

        print("Database save error:", e)

        return jsonify({
            "success": False,
            "message": "Something went wrong while saving the clothing item."
        }), 500

    else:
        connection.close()
        return jsonify({
            "success": True,
            "message": "Clothing item saved successfully!",
            "id": new_id
        })
create_database()
# Run the application
if __name__ == "__main__":

    app.run(debug=False, port=8000)

