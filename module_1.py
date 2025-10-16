from module_0 import DatabaseConnection
from tabulate import tabulate

class InventoryManagement:
    """
    This class provides methods to manage inventory using the database.
    It includes adding data and viewing stocks for purchase, products, product_details, and sales tables.
    """

    def __init__(self, db_connection):
        """
        Initialize the InventoryManagement object.

        :param db_connection: An instance of DatabaseConnection.
        """
        self.db_connection = db_connection

    def add_inventory(self):
        """
        Add data to the products, purchase, and product_details tables based on user input.
        """
        try:
            product_name = input("Enter product name: ")
            category = input("Enter product category: ")
            per_unit_price = float(input("Enter price per unit: "))
            quantity = float(input("Enter quantity: "))
            measures = input("Enter measurement units: ")
            product_description = input("Enter product description: ")
            total_price = per_unit_price * quantity

            # Insert into products table
            product_query = """
            INSERT INTO products (product_name, category, per_unit_price, quantity, total_price, measures, product_description)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
            quantity = quantity + VALUES(quantity), 
            total_price = total_price + VALUES(total_price)
            """
            product_params = (product_name, category, per_unit_price, quantity, total_price, measures, product_description)
            self.db_connection.execute_query(product_query, product_params)

            # Retrieve the product_id for purchase table insertion
            product_id_query = "SELECT product_id FROM products WHERE product_name = %s"
            product_id = self.db_connection.fetch_data(product_id_query, (product_name,))[0][0]

            # Insert into purchase table
            purchase_query = """
            INSERT INTO purchase (product_id, product_name, category, per_unit_price, quantity, total_price, measures, product_description, purchase_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """
            purchase_params = (product_id, product_name, category, per_unit_price, quantity, total_price, measures, product_description)
            self.db_connection.execute_query(purchase_query, purchase_params)

            # Insert into product_details table
            product_details_query = """
            INSERT INTO product_details (product_id, product_name, category, product_description)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
            product_name = VALUES(product_name), 
            category = VALUES(category), 
            product_description = VALUES(product_description)
            """
            product_details_params = (product_id, product_name, category, product_description)
            self.db_connection.execute_query(product_details_query, product_details_params)

            print("Inventory added successfully.")
        except Exception as e:
            print(f"Error adding inventory: {e}")

    def view_table(self, table_name):
        """
        View data from a specific table with options for individual stock, category-wise, or all stock.

        :param table_name: Name of the table to view (purchase, products, product_details, sales).
        """
        try:
            print("\nView Options:")
            print("1. Individual Stock")
            print("2. Category-wise Stock")
            print("3. All Stock")
            choice = input("Enter your choice: ")

            if choice == '1':
                product_id = input("Enter product ID: ")
                query = f"SELECT * FROM {table_name} WHERE product_id = %s"
                data = self.db_connection.fetch_data(query, (product_id,))
        
            elif choice == '2':
                category = input("Enter category: ")
                query = f"SELECT * FROM {table_name} WHERE category = %s"
                data = self.db_connection.fetch_data(query, (category,))
        
            elif choice == '3':
                query = f"SELECT * FROM {table_name}"
                data = self.db_connection.fetch_data(query)
        
            else:
                print("Invalid choice. Please try again.")
                self.view_table(table_name)
                return

            if not data:
                print("No records found.")
                return

            # Fetch column names dynamically
            column_query = f"SHOW COLUMNS FROM {table_name}"
            columns = self.db_connection.fetch_data(column_query)
            column_names = [col[0] for col in columns]

            print(tabulate(data, headers=column_names, tablefmt="grid"))

        except Exception as e:
            print(f"Error viewing table {table_name}: {e}")

# Example usage (remove in production):
def main():
    """
    Entry point for inventory management.
    """
    db = DatabaseConnection(host="localhost", user="root", password="1234", database="StoreDB")
    try:
        db.connect()

        inventory = InventoryManagement(db)

        while True:
            print("\nMain Menu:")
            print("1. Add Inventory")
            print("2. View Purchase Table")
            print("3. View Products Table")
            print("4. View Product Details Table")
            print("5. View Sales Table")
            print("6. Exit")
            menu_choice = input("Enter your choice: ")

            if menu_choice == '1':
                inventory.add_inventory()
            elif menu_choice == '2':
                inventory.view_table("purchase")
            elif menu_choice == '3':
                inventory.view_table("products")
            elif menu_choice == '4':
                inventory.view_table("product_details")
            elif menu_choice == '5':
                inventory.view_table("sales")
            elif menu_choice == '6':
                break
            else:
                print("Invalid choice. Please try again.")
    finally:
        db.close_connection()

if __name__ == "__main__":
    main()
