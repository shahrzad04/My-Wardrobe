from flask import Blueprint, request, jsonify
from database.db import get_connection
from datetime import date
from storage import delete_image, get_image_url

clothing_bp = Blueprint("clothing", __name__)
@clothing_bp.route("/edit_clothing/<int:clothing_id>", methods=["PUT"])
def edit_clothing(clothing_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
             "success": False,
             "message": "Invalid request data."
        }), 400

    color = data.get("color", "")
    purchase_date = data.get("purchase_date", "")
    last_worn = data.get("last_worn", "")

    if not all(isinstance(value, str) for value in
              [color, purchase_date, last_worn]):
        return jsonify({
             "success": False,
             "message": "Invalid field values."
        }), 400

    color = color.strip()
    purchase_date = purchase_date.strip()

    last_worn = last_worn.strip()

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

    if not color:
        return jsonify({
            "success": False,
            "message": "Color is required."
        }), 400

    connection = get_connection()

    cursor = connection.execute("""
        UPDATE clothes
        SET color = %s, purchase_date = %s, last_worn = %s
        WHERE id = %s
    """, (
        color,
        purchase_date,
        last_worn,
        clothing_id
    ))

    connection.commit()
    updated = cursor.rowcount > 0
    connection.close()

    if not updated:
        return jsonify({
            "success": False,
            "message": "Clothing item not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "Clothing item updated successfully!"
    })
@clothing_bp.route("/filter_clothes", methods=["GET"])
def filter_clothes():

    category = request.args.get("type", "").strip()
    color = request.args.get("color", "").strip()
    season = request.args.get("season", "").strip()
    occasion = request.args.get("occasion", "").strip()

    connection = get_connection()

    query = "SELECT * FROM clothes WHERE 1=1"
    values = []

    if category:
        query += " AND type = %s"
        values.append(category)

    if color:
        query += " AND color = %s"
        values.append(color)

    if season:
        query += " AND season = %s"
        values.append(season)

    if occasion:
        query += " AND occasion = %s"
        values.append(occasion)

    query += " ORDER BY id DESC"

    clothes = connection.execute(query, values).fetchall()

    connection.close()

    result = []

    for item in clothes:
        clothing = dict(item)
        clothing["photo_url"] = get_image_url(clothing["photo"])
        result.append(clothing)

    return jsonify(result)
@clothing_bp.route("/delete_clothing/<int:clothing_id>", methods=["DELETE"])
def delete_clothing(clothing_id):
    connection = get_connection()

    row = connection.execute(
        "SELECT photo FROM clothes WHERE id = %s",
        (clothing_id,)
    ).fetchone()

    if not row:
        connection.close()
        return jsonify({"success": False, "message": "Clothing item not found."}), 404

    connection.execute(
        "DELETE FROM clothes WHERE id = %s",
        (clothing_id,)
    )
    connection.commit()
    connection.close()

    try:
        delete_image(row["photo"])
    except Exception as e:
        print("Image deletion error:", e)
        return jsonify({
            "success": True,
            "message": "Clothing item deleted, but its image could not be deleted."
        })

    return jsonify({
        "success": True,
        "message": "Clothing item deleted successfully!"
    })