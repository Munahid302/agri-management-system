import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_password",
    "database": "agri_management"
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def initialize_database():
    conn = None
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"]
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        cursor.execute(f"USE {DB_CONFIG['database']}")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS farms (
                farm_id INT AUTO_INCREMENT PRIMARY KEY,
                farm_name VARCHAR(100) NOT NULL,
                owner_name VARCHAR(100) NOT NULL,
                location VARCHAR(150) NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crop_records (
                record_id INT AUTO_INCREMENT PRIMARY KEY,
                farm_id INT NOT NULL,
                crop_name VARCHAR(100) NOT NULL,
                cultivated_area_acres DECIMAL(10, 2) NOT NULL,
                harvested_qty_kg DECIMAL(10, 2) NOT NULL,
                cost_per_acre DECIMAL(10, 2) NOT NULL,
                price_per_kg DECIMAL(10, 2) NOT NULL,
                total_cost DECIMAL(12, 2) NOT NULL,
                total_revenue DECIMAL(12, 2) NOT NULL,
                net_profit DECIMAL(12, 2) NOT NULL,
                profit_margin_pct DECIMAL(6, 2) NOT NULL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
                    ON DELETE CASCADE
            )
        """)
        conn.commit()
    except Error as err:
        print(f"Database initialization error: {err}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()
def register_farm():
    print("\n--- Register New Farm ---")
    farm_name = input("Farm Name: ").strip()
    owner_name = input("Owner Name: ").strip()
    location = input("Location: ").strip()

    if not farm_name or not owner_name or not location:
        print("Error: All fields are required.")
        return

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO farms (farm_name, owner_name, location)
            VALUES (%s, %s, %s)
        """
        cursor.execute(query, (farm_name, owner_name, location))
        conn.commit()
        print(f"Success: Farm '{farm_name}' registered with ID {cursor.lastrowid}.")
    except Error as err:
        print(f"Database error: {err}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()      
def list_farms():
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT farm_id, farm_name, owner_name, location FROM farms ORDER BY farm_id")
        rows = cursor.fetchall()

        if not rows:
            print("\nNo farms registered yet.")
            return False

        print("\n--- Registered Farms ---")
        print(f"{'ID':<5} {'Farm Name':<22} {'Owner':<20} {'Location':<20}")
        print("-" * 70)
        for row in rows:
            print(f"{row[0]:<5} {row[1]:<22} {row[2]:<20} {row[3]:<20}")
        return True
    except Error as err:
        print(f"Database error: {err}")
        return False
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()                  