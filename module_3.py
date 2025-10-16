from tabulate import tabulate
from datetime import datetime
from decimal import Decimal
import matplotlib.pyplot as plt
from fpdf import FPDF
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
from prophet import Prophet

class AnalyticsSystem:
    """
    Provides advanced analytics, reporting, and PDF generation for sales, customers, and inventory.
    Provides advanced analytics, AI-based recommendations, and demand forecasting.
    """
    def __init__(self, db_connection):
        self.db_connection = db_connection
        self.report_data = [] # To store data for the PDF report

    def recommend_products(self, customer_id):
        """
        AI-based product recommendations using collaborative filtering.
        """
        try:
            # Updated query to join bills, billing_details, and products
            query = """
            SELECT c.customer_id, p.product_name, SUM(bd.quantity) AS total_quantity
            FROM billing_details bd
            JOIN bills b ON bd.bill_id = b.bill_id
            JOIN customers c ON b.customer_id = c.customer_id
            JOIN products p ON bd.product_id = p.product_id
            GROUP BY c.customer_id, p.product_name
            """
            data = self.db_connection.fetch_data(query)

            df = pd.DataFrame(data, columns=["customer_id", "product_name", "total_quantity"])
            df["customer_id"] = df["customer_id"].astype(int)  # Ensure ID is integer
            pivot_table = df.pivot_table(index="customer_id", columns="product_name", values="total_quantity", fill_value=0)

            scaler = StandardScaler()
            normalized_data = scaler.fit_transform(pivot_table)

            customer_id = int(customer_id)  # Convert input to integer
            if customer_id not in pivot_table.index:
                print(f"Customer ID {customer_id} not found in data.")
                return

            similarity_matrix = cosine_similarity(normalized_data)
            customer_index = list(pivot_table.index).index(customer_id)

            similar_customers = np.argsort(similarity_matrix[customer_index])[-5:]

            recommended_products = set()
            for similar_cust in similar_customers:
                customer_products = pivot_table.iloc[similar_cust]
                top_products = customer_products[customer_products > 0].index.tolist()
                recommended_products.update(top_products)

            print(f"\nRecommended products for Customer ID {customer_id}:")
            print(", ".join(recommended_products))

            return recommended_products
        except Exception as e:
            print(f"Error generating recommendations: {e}")


    def forecast_demand(self, product_name, periods=30):
        """
        AI-based demand forecasting using Prophet.
        """
        try:
            query = """
            SELECT DATE(sales_date) AS date, SUM(quantity) AS total_sold
            FROM sales
            WHERE product_name = %s
            GROUP BY date
            ORDER BY date
            """
            data = self.db_connection.fetch_data(query, (product_name,))

            # Convert the data into a DataFrame
            df = pd.DataFrame(data, columns=["ds", "y"])

            # **Check if there's enough data**
            if df.empty:
                print(f"No sales data found for '{product_name}'. Unable to generate forecast.")
                return

            if len(df) < 2:
                print(f"Not enough data points for '{product_name}'. At least 2 data points are required.")
                return

            # Train the model
            model = Prophet()
            model.fit(df)

            # Generate future dates & forecast
            future = model.make_future_dataframe(periods=periods)
            forecast = model.predict(future)

            # Plot forecast and set title properly
            fig = model.plot(forecast)
            fig.suptitle(f"Demand Forecast for {product_name}", fontsize=14)  # Use suptitle instead of plt.title()
            
            # Adjust layout to ensure the title is visible
            plt.tight_layout(rect=[0, 0, 1, 0.95])  # Leaves space at the top for the title

            # Save the plot
            plt.savefig(f"{product_name}_demand_forecast.png", bbox_inches="tight")

            # Display the plot
            plt.show()

            return forecast[["ds", "yhat"]].tail(periods)

        except Exception as e:
            print(f"Error in demand forecasting: {e}")


    def generate_sales_graph(self, data, title, filename, x_key="product_name", y_key="total_sales"):
        """
        Generates a bar chart from given data and saves it as an image.
        """
        try:
            if not data:
                print("No data available for graph.")
                return

            x_values = [item[x_key] for item in data]
            y_values = [item[y_key] for item in data]

            plt.figure(figsize=(6, 4))
            plt.barh(x_values, y_values, color='blue')
            plt.xlabel(y_key.replace("_", " ").title())
            plt.ylabel(x_key.replace("_", " ").title())
            plt.title(title)
            plt.gca().invert_yaxis()
            plt.tight_layout()
            plt.savefig(filename)
            plt.close()

        except Exception as e:
            print(f"Error generating sales graph: {e}")


    def sales_analysis(self):
        """
        Analyze sales data and generate a graph.
        """
        try:
            start_date = input("Enter start date (YYYY-MM-DD): ")
            end_date = input("Enter end date (YYYY-MM-DD): ")

            query = """
            SELECT product_name, SUM(quantity) AS total_quantity, SUM(total_price) AS total_sales
            FROM sales
            WHERE DATE(sales_date) BETWEEN %s AND %s
            GROUP BY product_name
            ORDER BY total_sales DESC
            """
            data = self.db_connection.fetch_data(query, (start_date, end_date))

            if not data:
                print("No sales data found for the selected period.")
                return

            # Convert data to a list of dictionaries for tabulate
            formatted_data = [{"product_name": row[0], "total_quantity": row[1], "total_sales": row[2]} for row in data]

            # Display data
            print(tabulate(formatted_data, headers="keys", tablefmt="grid"))

            # Save graph for PDF
            self.generate_sales_graph(formatted_data, "Sales Analysis", "sales_graph.png", x_key="product_name", y_key="total_sales")
            self.report_data.append(("Sales Analysis", formatted_data, "sales_graph.png"))

        except Exception as e:
            print(f"Error analyzing sales: {e}")


    def customer_insights(self):
        """
        Analyze customer data and generate insights.
        """
        try:
            query = """
            SELECT c.customer_name, COUNT(b.bill_id) AS total_bills, SUM(b.total_amount) AS total_spent
            FROM customers c
            JOIN bills b ON c.customer_id = b.customer_id
            GROUP BY c.customer_name
            ORDER BY total_spent DESC
            """
            data = self.db_connection.fetch_data(query)

            if not data:
                print("No customer insights available.")
                return

            # Display data
            print(tabulate(data, headers=["Customer Name", "Total Bills", "Total Spent"], tablefmt="grid"))

            # Save data for the PDF
            self.report_data.append(("Customer Insights", data, None))

        except Exception as e:
            print(f"Error analyzing customer insights: {e}")

    def stock_insights(self):
        """
        Provide stock insights and generate a graph for low-stock items.
        """
        try:
            threshold = int(input("Enter low-stock threshold: "))
            query = """
            SELECT product_name, category, quantity, measures
            FROM products
            WHERE quantity < %s
            ORDER BY quantity ASC
            """
            raw_data = self.db_connection.fetch_data(query, (threshold,))

            # Convert raw_data (list of tuples) into list of dictionaries
            data = [
                {"product_name": row[0], "category": row[1], "quantity": row[2], "measures": row[3]}
                for row in raw_data
            ]

            # Display data correctly
            print(tabulate(data, headers="keys", tablefmt="grid"))

            # Adjusting the data for generating the correct graph
            graph_data = [{"product_name": item["product_name"], "quantity": item["quantity"]} for item in data]

            # Save graph for PDF
            self.generate_sales_graph(graph_data, "Low Stock Items", "stock_graph.png", x_key="product_name", y_key="quantity")
            self.report_data.append(("Stock Insights (Low Stock)", data, "stock_graph.png"))

        except Exception as e:
            print(f"Error analyzing stock insights: {e}")


    def generate_summary(self, pdf):
        """
        Generate a properly aligned summary of key insights.
        """
        total_sales = sum(
            item["total_sales"]
            for title, data, _ in self.report_data
            if "Sales Analysis" in title
            for item in data
        )
        top_product = max(
            (item for title, data, _ in self.report_data if "Sales Analysis" in title for item in data),
            key=lambda x: x["total_sales"],
            default=None,
        )

        total_customers = sum(
            1 for title, data, _ in self.report_data if "Customer Insights" in title for item in data
        )
        top_customer = max(
            (item for title, data, _ in self.report_data if "Customer Insights" in title for item in data),
            key=lambda x: x[2],
            default=None,
        )

        low_stock_products = sum(
            1 for title, data, _ in self.report_data if "Stock Insights" in title for item in data if item["quantity"] < 10
        )

        # Set font and title
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Store Analytics Summary", ln=True, align="C")
        pdf.ln(5)

        # Summary Details
        details = [
            ("Total Sales Revenue", f"Rs. {total_sales:.2f}"),
            ("Top Selling Product", f"{top_product['product_name']} (Rs {top_product['total_sales']:.2f})" if top_product else "N/A"),
            ("Total Customers Analyzed", f"{total_customers}"),
            ("Top Spending Customer", f"{top_customer[0]} (Rs {top_customer[2]:.2f})" if top_customer else "N/A"),
            ("Low Stock Products", f"{low_stock_products} items below threshold"),
        ]

        # Align details in a structured format
        pdf.set_font("Arial", "", 11)
        col_width = 70  # Adjust column width for better alignment
        for label, value in details:
            pdf.cell(col_width, 8, label, border=0)
            pdf.cell(0, 8, f": {value}", ln=True)

        pdf.ln(5)

        # **Key Insights & Suggestions**
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Key Insights & Suggestions:", ln=True)
        pdf.set_font("Arial", "", 11)
        insights = []
        
        if top_product:
            insights.append(f"- Stock up on popular products like {top_product['product_name']} to meet demand.")
        if top_customer:
            insights.append(f"- Offer discounts or membership programs to encourage high-spending customers like {top_customer[0]}.")
        insights.append("- Monitor and restock low-quantity products to avoid shortages.")

        for insight in insights:
            pdf.multi_cell(0, 7, insight)

        pdf.ln(5)

        # **Advantages & Disadvantages**
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Advantages:", ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 7, "- Helps store managers optimize stock and pricing.\n- Identifies key customers for targeted promotions.")
        pdf.ln(5)

        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Disadvantages:", ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 7, "- Data accuracy depends on proper database entries.\n- Might not account for seasonal sales fluctuations.")


    def generate_pdf_report(self):
        """
        Generate a PDF report with all analytics data, including a summary on the first page.
        """
        try:
            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)

            # Add a title page with summary
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(200, 10, "Analytics Report", ln=True, align="C")
            pdf.ln(10)

            pdf.set_font("Arial", "B", 12)
            pdf.cell(200, 10, "Summary of Key Insights", ln=True, align="C")
            pdf.ln(10)

            # Generate summary based on collected data
            self.generate_summary(pdf)
            pdf.set_font("Arial", size=10)
            pdf.ln(10)

            # Add each section to the PDF
            for title, data, graph in self.report_data:
                pdf.add_page()
                pdf.set_font("Arial", "B", 14)
                pdf.cell(200, 10, title, ln=True, align="C")
                pdf.ln(10)

                if data:
                    # Convert tuples to structured data
                    if isinstance(data, list) and all(isinstance(item, tuple) for item in data):
                        headers = self.get_table_headers(title)  # Fetch correct headers
                        rows = [list(item) for item in data]
                    elif isinstance(data, list) and all(isinstance(item, dict) for item in data):
                        headers = list(data[0].keys()) if data else []
                        rows = [list(item.values()) for item in data]
                    else:
                        headers, rows = [], []

                    if headers and rows:
                        pdf.set_font("Courier", size=9)  # Monospace font for better table alignment
                        table = tabulate(rows, headers=headers, tablefmt="grid")  # Use "grid" for better readability
                        pdf.multi_cell(0, 6, table)  # Adjust cell height for better spacing
                        pdf.ln(10)
                    else:
                        pdf.set_font("Arial", size=10)
                        pdf.multi_cell(0, 7, "No valid data available.")
                        pdf.ln(10)

                if graph:
                    pdf.image(graph, x=10, y=None, w=180)

            # Save the PDF
            pdf.output("Analytics_Report.pdf")
            print("PDF report generated as 'Analytics_Report.pdf'")

        except Exception as e:
            print(f"Error generating PDF report: {e}")

    def get_table_headers(self, title):
        """
        Returns appropriate column names based on the report section.
        """
        if title == "Customer Insights":
            return ["Customer Name", "Total Bills", "Total Spent"]
        elif title == "Sales Analysis":
            return ["Product Name", "Total Quantity Sold", "Total Sales"]
        elif title == "Stock Insights":
            return ["Product Name", "Category", "Available Stock"]
        else:
            return ["Column 1", "Column 2", "Column 3"]  # Default headers




# Main function for Module_3
def main():
    from module_0 import DatabaseConnection

    db = DatabaseConnection(host="localhost", user="root", password="1234", database="StoreDB")
    try:
        db.connect()
        analytics_system = AnalyticsSystem(db)

        while True:
            print("\nAnalytics Menu:")
            print("1. Sales Analysis")
            print("2. Customer Insights")
            print("3. Stock Insights")
            print("4. Generate PDF Report")
            print("5. Forecast Demand")
            print("6. Recommend Products")
            print("7. Exit")
            choice = input("Enter your choice: ")

            if choice == '1':
                analytics_system.sales_analysis()
            elif choice == '2':
                analytics_system.customer_insights()
            elif choice == '3':
                analytics_system.stock_insights()
            elif choice == '4':
                analytics_system.generate_pdf_report()
            elif choice == '5':
                product_name = input("Enter product name for demand forecasting: ")
                analytics_system.forecast_demand(product_name)
            elif choice == '6':
                customer_id = input("Enter customer id for recommanding product: ")
                analytics_system.recommend_products(customer_id)
            elif choice == '7':
                break
            else:
                print("Invalid choice. Please try again.")
    finally:
        db.close_connection()

if __name__ == "__main__":
    main()