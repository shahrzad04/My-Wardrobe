from flask import Blueprint, request, jsonify
import sqlite3
import os
from database.db import get_connection
from datetime import date
clothing_bp = Blueprint("clothing", __name__)
@clothing_bp.route("/edit_clothing/<int:clothing_id>", methods=["PUT"])
def edit_clothing(clothing_id):

    data = request.get_json()

    color = data.get("color", "").strip()
    purchase_date = data.get("purchase_date", "").strip()
    last_worn = data.get("last_worn", "").strip()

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
        SET color = ?, purchase_date = ?, last_worn = ?
        WHERE id = ?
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
        query += " AND type = ?"
        values.append(category)

    if color:
        query += " AND color = ?"
        values.append(color)

    if season:
        query += " AND season = ?"
        values.append(season)

    if occasion:
        query += " AND occasion = ?"
        values.append(occasion)

    query += " ORDER BY id DESC"

    clothes = connection.execute(query, values).fetchall()

    connection.close()

    return jsonify([dict(item) for item in clothes])
