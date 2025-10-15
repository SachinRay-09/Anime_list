import mysql.connector
from mysql.connector import errorcode
import os

# MySQL connection details
DB_NAME = 'Anime'
TABLE_NAME = 'anime_info'
USER = 'root'
PASSWORD = '11111111'
HOST = 'localhost'

# Table creation SQL
TABLES = {}
TABLES[TABLE_NAME] = (
    f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        Name VARCHAR(255) UNIQUE,
        Rating FLOAT CHECK (Rating >= 0 AND Rating <= 10),
        Episodes INT,
        Seasons INT,
        Anime_Status VARCHAR(100),
        Upcoming_seasons VARCHAR(100),
        Category VARCHAR(100)
    )
    """
)

# Connect to MySQL server
try:
    cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST)
    cursor = cnx.cursor()
    print("Connected to MySQL server.")
except mysql.connector.Error as err:
    print(f"Error: {err}")
    exit(1)

# Create database if not exists
def create_database(cursor):
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    except mysql.connector.Error as err:
        print(f"Failed creating database: {err}")
        exit(1)

create_database(cursor)

# Close initial connection and reconnect to the Anime database
cursor.close()
cnx.close()
try:
    cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST, database=DB_NAME)
    cursor = cnx.cursor()
    print(f"Connected to database '{DB_NAME}'.")
except mysql.connector.Error as err:
    print(f"Database {DB_NAME} does not exist or cannot connect: {err}")
    exit(1)

# Create table if not exists
for table_name in TABLES:
    table_description = TABLES[table_name]
    try:
        cursor.execute(table_description)
        print(f"Table '{table_name}' is ready.")
    except mysql.connector.Error as err:
        print(f"Failed creating table: {err}")
        exit(1)

# Read anime names from file
file_path = os.path.join(os.path.dirname(__file__), 'Completed_aniinfo.txt')
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, 'r', encoding='utf-8') as f:
    anime_names = [line.strip() for line in f if line.strip()]

# Function to check if anime already exists
def anime_exists(name):
    cursor.execute(f"SELECT 1 FROM {TABLE_NAME} WHERE Name = %s", (name,))
    return cursor.fetchone() is not None

# Function to insert anime data
def insert_anime(data):
    sql = f"""
    INSERT INTO {TABLE_NAME} (Name, Rating, Episodes, Seasons, Anime_Status, Upcoming_seasons, Category)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(sql, data)
    cnx.commit()

# Find the first anime name not in the table
start_index = 0
for idx, name in enumerate(anime_names):
    if not anime_exists(name):
        start_index = idx
        break
else:
    print("All anime names in the file are already in the database.")
    cursor.close()
    cnx.close()
    exit(0)

# Main data entry loop, starting from the first missing anime
for name in anime_names[start_index:]:
    if anime_exists(name):
        print(f"Skipping '{name}' (already in database).")
        continue
    print(f"\nEnter details for anime: {name}")
    while True:
        try:
            rating = float(input("  Rating (0-10): "))
            if 0 <= rating <= 10:
                break
            else:
                print("  Rating must be between 0 and 10.")
        except ValueError:
            print("  Please enter a valid number.")
    while True:
        try:
            episodes = int(input("  Episodes: "))
            break
        except ValueError:
            print("  Please enter a valid integer.")
    while True:
        try:
            seasons = int(input("  Seasons: "))
            break
        except ValueError:
            print("  Please enter a valid integer.")
    anime_status = input("  Anime Status: ")
    upcoming_seasons = input("  Upcoming seasons: ")
    category = input("  Category: ")
    data = (name, rating, episodes, seasons, anime_status, upcoming_seasons, category)
    try:
        insert_anime(data)
        print(f"  '{name}' added to database.")
    except mysql.connector.Error as err:
        print(f"  Failed to insert '{name}': {err}")

print("\nAll entries processed.")
cursor.close()
cnx.close()

# Example: How to run a SELECT query
# Uncomment below to see all entries
#
# try:
#     cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST, database=DB_NAME)
#     cursor = cnx.cursor()
#     cursor.execute(f"SELECT * FROM {TABLE_NAME}")
#     for row in cursor.fetchall():
#         print(row)
#     cursor.close()
#     cnx.close()
# except Exception as e:
#     print(e)
