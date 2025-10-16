from tabulate import tabulate
from datetime import datetime
from decimal import Decimal
from module_0 import DatabaseConnection
class BillingSystem:
    """
    Handles billing operations, including customer management, bill generation, and table views.
    """

    def __init__(self, db_connection):
        """
        Initialize the BillingSystem object.

        :param db_connection: An instance of DatabaseConnection.
        """
        self.db_connection = db_connection

    def generate_bill(self):
        """
        Generate a bill, update product stock, and record sales and billing details.
        """
        try:
            # Customer Selection or Addition
            customer_id = input("Enter Customer ID (or 'new' to add a new customer): ")
            if customer_id.lower() == "new":
                customer_name = input("Enter customer name: ")
                customer_phone = input("Enter customer phone: ")
                customer_email = input("Enter customer email: ")
                customer_query = """
                INSERT INTO customers (customer_name, customer_phone, customer_email)
                VALUES (%s, %s, %s)
                """
                self.db_connection.execute_query(customer_query, (customer_name, customer_phone, customer_email))
                customer_id = self.db_connection.fetch_data("SELECT LAST_INSERT_ID()")[0][0]  # Fixed extraction
                print(f"New customer added successfully. Customer ID: {customer_id}")

            total_bill = Decimal(0)
            products_purchased = []

            while True:
                product_id = input("Enter Product ID (or 'done' to finish): ")
                if product_id.lower() == "done":
                    break

                # Fetch Product Details
                product_query = "SELECT * FROM products WHERE product_id = %s"
                product = self.db_connection.fetch_data(product_query, (product_id,))
                if not product:
                    print("Invalid Product ID. Try again.")
                    continue

                product = product[0]  # Extract tuple
                product_id, product_name, category, per_unit_price, available_quantity, total_price, measures, product_description = product

                print(f"Product Name: {product_name}, Available Quantity: {available_quantity}")

                # Enter Quantity
                try:
                    quantity = Decimal(input("Enter Quantity: "))
                    if quantity <= 0:
                        print("Quantity must be greater than zero. Try again.")
                        continue
                except:
                    print("Invalid quantity. Please enter a number.")
                    continue

                if quantity > Decimal(available_quantity):
                    print("Insufficient stock. Try again.")
                    continue

                # Calculate Prices
                sub_total = quantity * per_unit_price  # ✅ Correct sub_total calculation
                total_bill += sub_total  # ✅ Add to total bill

                # Store Purchased Products
                products_purchased.append({
                    "product_id": product_id,
                    "product_name": product_name,
                    "category": category,
                    "per_unit_price": per_unit_price,
                    "quantity": quantity,
                    "measures": measures,
                    "product_description": product_description,
                    "sub_total": sub_total  # ✅ Store sub_total for billing_details
                })

                # Update Product Stock
                new_quantity = Decimal(available_quantity) - quantity
                new_total_price = Decimal(per_unit_price) * new_quantity
                update_query = """
                UPDATE products
                SET quantity = %s, total_price = %s
                WHERE product_id = %s
                """
                self.db_connection.execute_query(update_query, (new_quantity, new_total_price, product_id))
                print(f"Stock updated for Product ID: {product_id}")

            # Insert Bill
            bill_query = """
            INSERT INTO bills (customer_id, date_time, total_amount)
            VALUES (%s, NOW(), %s)
            """
            self.db_connection.execute_query(bill_query, (customer_id, total_bill))
            bill_id = self.db_connection.fetch_data("SELECT LAST_INSERT_ID()")[0][0]  # Fixed extraction
            print(f"Bill ID: {bill_id} generated successfully!")

            # Insert Sales Data
            for product in products_purchased:
                sales_query = """
                INSERT INTO sales (product_id, product_name, category, per_unit_price, quantity, total_price,
                                measures, product_description, sales_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """
                sales_params = (
                    product["product_id"], product["product_name"], product["category"],
                    product["per_unit_price"], product["quantity"], product["sub_total"],
                    product["measures"], product["product_description"]
                )
                self.db_connection.execute_query(sales_query, sales_params)

            # Add entry to customer_history table
            history_query = "INSERT INTO customer_history (customer_id, bill_id) VALUES (%s, %s)"
            self.db_connection.execute_query(history_query, (customer_id, bill_id))

            # Insert Billing Details
            for product in products_purchased:
                billing_details_query = """
                INSERT INTO billing_details (bill_id, product_id, product_name, category, per_unit_price, quantity,
                                            measures, product_description, sub_total)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                billing_params = (
                    bill_id, product["product_id"], product["product_name"], product["category"],
                    product["per_unit_price"], product["quantity"], product["measures"],
                    product["product_description"], product["sub_total"]  # ✅ Correctly passing sub_total
                )
                self.db_connection.execute_query(billing_details_query, billing_params)

            print("\nBilling complete.")
            print(f"Total Bill Amount: {total_bill:.2f}")

        except Exception as e:
            print(f"Error generating bill: {e}")


    def view_customer_history(self):
        """
        View customer history with grouped bill IDs for each customer.
        """
        try:
            print("\nViewing Options for Customer History:")
            print("1. View a Specific Customer's History")
            print("2. View All Customers' Histories")
            choice = input("Enter your choice: ")

            if choice == '1':
                customer_id = input("Enter Customer ID: ")
                query = """
                SELECT customer_id, GROUP_CONCAT(bill_id ORDER BY bill_id SEPARATOR ', ') AS bill_ids
                FROM customer_history
                WHERE customer_id = %s
                GROUP BY customer_id
                """
                data = self.db_connection.fetch_data(query, (customer_id,))
                print(tabulate(data, headers=["Customer ID", "Bill IDs"], tablefmt="grid"))

            elif choice == '2':
                query = """
                SELECT customer_id, GROUP_CONCAT(bill_id ORDER BY bill_id SEPARATOR ', ') AS bill_ids
                FROM customer_history
                GROUP BY customer_id
                """
                data = self.db_connection.fetch_data(query)
                print(tabulate(data, headers=["Customer ID", "Bill IDs"], tablefmt="grid"))

            else:
                print("Invalid choice. Please try again.")

        except Exception as e:
            print(f"Error viewing customer history: {e}")

    def view_table(self, table_name, date_field=None):
        """
        View records from a specified table with options for specific record, date range, or all records.

        :param table_name: Name of the table to view (bills, sales, customers, customer_history, billing_details).
        :param date_field: Name of the date column for filtering by date range (optional).
        """
        try:
            print(f"\nViewing Options for {table_name.capitalize()}:")
            print("1. View a Specific Record")
            print("2. View Records in a Date Range")
            print("3. View All Records")
            choice = input("Enter your choice: ")

            if choice == '1':
                record_id = input("Enter the ID (e.g., Bill ID, Sales ID): ")
                primary_key = f"{table_name[:-1]}_id"
                query = f"SELECT * FROM {table_name} WHERE {primary_key} = %s"
                data = self.db_connection.fetch_data(query, (record_id,))

            elif choice == '2' and date_field:
                start_date = input("Enter start date (YYYY-MM-DD): ")
                end_date = input("Enter end date (YYYY-MM-DD): ")
                query = f"SELECT * FROM {table_name} WHERE {date_field} BETWEEN %s AND %s"
                data = self.db_connection.fetch_data(query, (start_date, end_date))

            elif choice == '3':
                query = f"SELECT * FROM {table_name}"
                data = self.db_connection.fetch_data(query)

            else:
                print("Invalid choice. Please try again.")
                return

            # Check if data exists
            if not data:
                print(f"No records found in {table_name}.")
                return

            # Fetch column names dynamically
            column_query = f"SHOW COLUMNS FROM {table_name}"
            columns = self.db_connection.fetch_data(column_query)
            column_names = [col[0] for col in columns]

            print(tabulate(data, headers=column_names, tablefmt="grid"))

        except Exception as e:
            print(f"Error viewing {table_name}: {e}")

# Main function for Module_2
def main():
    """
    Entry point for billing and sales management.
    """

    db = DatabaseConnection(host="localhost", user="root", password="1234", database="StoreDB")

    try:
        db.connect()  
        db.cursor = db.connection.cursor(dictionary=True)

        billing_system = BillingSystem(db)

        while True:
            print("\nBilling Menu:")
            print("1. Generate Bill")
            print("2. View Bills")
            print("3. View Sales")
            print("4. View Customers")
            print("5. View Customer History")
            print("6. View Billing Details")
            print("7. Exit")
            choice = input("Enter your choice: ")

            if choice == '1':
                billing_system.generate_bill()
            elif choice == '2':
                billing_system.view_table("bills", date_field="date_time")
            elif choice == '3':
                billing_system.view_table("sales", date_field="sales_date")
            elif choice == '4':
                billing_system.view_table("customers")
            elif choice == '5':
                billing_system.view_customer_history()
            elif choice == '6':
                billing_system.view_table("billing_details")
            elif choice == '7': 
                break 
            else: 
                print("Invalid choice. Please try again.") 

    finally: 
        db.close_connection()

if __name__ == "__main__": 
    main()
