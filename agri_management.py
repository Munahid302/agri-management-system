import mysql.connector
from mysql.connector import Error
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_password",  # Local MySQL password
    "database": "agri_management"
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def initialize_database():
    # Connect without DB name to create it if missing
    setup_config = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    conn = None
    try:
        conn = mysql.connector.connect(**setup_config)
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

        # Deleting a farm also deletes its crop records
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
        # Close DB resources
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
        # Parameterized query prevents SQL injection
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


def record_crop_production():
    # Exit if no farms exist yet
    if not list_farms():
        return

    print("\n--- Record Cultivated Area & Harvest ---")
    try:
        farm_id = int(input("Enter Farm ID: "))
        # Title Case keeps crop grouping consistent
        crop_name = input("Crop Name: ").strip().title()
        area_acres = float(input("Cultivated Land Area (acres): "))
        harvest_kg = float(input("Harvested Quantity (kg): "))
        cost_per_acre = float(input("Production Cost per Acre ($): "))
        price_per_kg = float(input("Selling Price per kg ($): "))

        # Reject empty names, non-positive area, or negative numbers
        if not crop_name or area_acres <= 0 or harvest_kg < 0 or cost_per_acre < 0 or price_per_kg < 0:
            print("Error: Invalid input values.")
            return
    except ValueError:
        print("Error: Please enter valid numeric values.")
        return

    # Financial & yield calculations
    total_cost = area_acres * cost_per_acre      # Total farming cost
    total_revenue = harvest_kg * price_per_kg    # Gross harvest earnings
    net_profit = total_revenue - total_cost      # Profit (negative = loss)
    yield_per_acre = harvest_kg / area_acres     # Output per acre
    # Avoid divide-by-zero when revenue is 0
    profit_margin_pct = (net_profit / total_revenue * 100) if total_revenue > 0 else 0.0

    # Format to 2 decimal places with commas
    print("\n--- Calculated Financial Summary ---")
    print(f"Yield per Acre : {yield_per_acre:,.2f} kg/acre")
    print(f"Total Cost     : ${total_cost:,.2f}")
    print(f"Total Revenue  : ${total_revenue:,.2f}")
    print(f"Net Profit/Loss: ${net_profit:,.2f}")
    print(f"Profit Margin  : {profit_margin_pct:.2f}%")

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Parameterized insert
        query = """
            INSERT INTO crop_records (
                farm_id, crop_name, cultivated_area_acres, harvested_qty_kg,
                cost_per_acre, price_per_kg, total_cost, total_revenue,
                net_profit, profit_margin_pct
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        # Round values to match SQL DECIMAL(x, 2)
        values = (
            farm_id,
            crop_name,
            area_acres,
            harvest_kg,
            cost_per_acre,
            price_per_kg,
            round(total_cost, 2),
            round(total_revenue, 2),
            round(net_profit, 2),
            round(profit_margin_pct, 2)
        )
        cursor.execute(query, values)
        conn.commit()
        print(f"Success: Record saved with ID {cursor.lastrowid}.")
    except Error as err:
        print(f"Database error: Ensure Farm ID {farm_id} exists. Details: {err}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def display_crop_summary():
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Aggregate per crop, sorted by highest profit
        query = """
            SELECT
                crop_name,
                COUNT(*) AS total_records,
                SUM(cultivated_area_acres) AS total_area,
                SUM(harvested_qty_kg) AS total_harvest,
                SUM(total_cost) AS sum_cost,
                SUM(total_revenue) AS sum_revenue,
                SUM(net_profit) AS sum_profit
            FROM crop_records
            GROUP BY crop_name
            ORDER BY sum_profit DESC
        """
        cursor.execute(query)
        rows = cursor.fetchall()

        if not rows:
            print("\nNo crop production records found.")
            return

        print("\n--- Crop-Wise Production Summary ---")
        print(f"{'Crop':<14} {'Recs':<5} {'Area (ac)':<11} {'Harvest (kg)':<13} {'Cost ($)':<12} {'Revenue ($)':<13} {'Net Profit ($)':<14}")
        print("-" * 88)
        for row in rows:
            print(
                f"{row[0]:<14} {row[1]:<5} {row[2]:<11.2f} {row[3]:<13.2f} "
                f"{row[4]:<12.2f} {row[5]:<13.2f} {row[6]:<14.2f}"
            )
    except Error as err:
        print(f"Database error: {err}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()
            
def predict_crop_production():
    print("\n--- AI Crop Production Estimator (Linear Regression) ---")
    crop_name = input("Enter Crop Name to analyze (e.g., Wheat): ").strip().title()
    if not crop_name:
        print("Error: Crop name cannot be empty.")
        return

    # Pull historical records from MySQL for the selected crop
    conn = None
    rows = []
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            SELECT cultivated_area_acres, harvested_qty_kg
            FROM crop_records
            WHERE crop_name = %s
        """
        cursor.execute(query, (crop_name,))
        rows = cursor.fetchall()
    except Error as err:
        print(f"Database error: {err}")
        return
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

    # Use DB records if at least 2 exist; otherwise fall back to sample data
    if len(rows) >= 2:
        X = np.array([[float(r[0])] for r in rows])
        y = np.array([float(r[1]) for r in rows])
        data_source = f"MySQL database ({len(rows)} records)"
    else:
        print("Fewer than 2 DB records found — using sample historical data.")
        X = np.array([[2], [4], [5], [8], [10], [12], [15], [20]])   # Acres
        y = np.array([3800, 7900, 9600, 16200, 19800, 24100, 29500, 40200])  # kg
        data_source = "Sample historical data (8 records)"

    # Train Simple Linear Regression model (1 input variable: area -> harvest)
    model = LinearRegression()
    model.fit(X, y)

    try:
        target_area = float(input(f"Enter cultivated area (acres) to predict {crop_name} yield: "))
        if target_area <= 0:
            print("Error: Area must be greater than 0.")
            return
    except ValueError:
        print("Error: Please enter a valid number.")
        return

    # Predict production for the entered land area
    predicted_kg = model.predict([[target_area]])[0]
    r2_score = model.score(X, y)

    print("\n--- Prediction Result ---")
    print(f"Data Source         : {data_source}")
    print(f"Estimated Production: {predicted_kg:,.2f} kg")
    print(f"Model Formula       : y = {model.coef_[0]:.2f}x + {model.intercept_:.2f}")
    print(f"R² Score (fit)      : {r2_score:.4f}")

    # Plot historical points, regression line, and the new prediction
    x_line = np.linspace(X.min(), max(X.max(), target_area), 100).reshape(-1, 1)
    y_line = model.predict(x_line)

    plt.figure(figsize=(8, 5))
    plt.scatter(X, y, color="black", label="Historical Records")
    plt.plot(x_line, y_line, color="gray", linestyle="-", linewidth=2, label="Regression Line")
    plt.scatter([[target_area]], [predicted_kg], color="red", s=90, zorder=5, label=f"Prediction ({target_area} ac)")

    plt.title(f"Simple Linear Regression: {crop_name} Production Estimator")
    plt.xlabel("Cultivated Land Area (acres)")
    plt.ylabel("Harvested Quantity (kg)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()            


def main():
    initialize_database()

    while True:
        print("\n=== Agricultural Management System ===")
        print("1. Register New Farm")
        print("2. List Registered Farms")
        print("3. Record Cultivated Area & Harvest")
        print("4. Display Crop-Wise Production Summary")
        print("5. Predict Crop Production (AI Linear Regression)")
        print("6. Exit")

        choice = input("Select an option (1-6): ").strip()

        if choice == "1":
            register_farm()
        elif choice == "2":
            list_farms()
        elif choice == "3":
            record_crop_production()
        elif choice == "4":
            display_crop_summary()
        elif choice == "5":
            predict_crop_production()
        elif choice == "6":
            print("Exiting Agricultural Management System. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 6.")


if __name__ == "__main__":
    main()
    