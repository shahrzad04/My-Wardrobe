import os
import sqlite3

# Find the main project folder
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Set the database path
DATABASE = os.path.join(BASE_DIR, "wardrobe.db")


# Connect to the database
def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection