import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta
from tabulate import tabulate

class DatabaseConnection:
    """
    This class handles the connection to the MySQL database and provides utilities
    for interacting with the database.
    """

    def __init__(self, host, user, password, database):
        """
        Initialize the DatabaseConnection object.

        :param host: Hostname of the database server.
        :param user: Username for the database.
        :param password: Password for the database.
        :param database: Database name to connect to.
        """
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.connection = None

    def connect(self):
        """
        Establish a connection to the database.
        """
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            if self.connection.is_connected():
                print("Database connection established successfully.")
        except Error as e:
            print(f"Error while connecting to the database: {e}")
            raise

    def close_connection(self):
        """
        Close the database connection.
        """
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Database connection closed.")

    def execute_query(self, query, params=None):
        """
        Execute a query on the database.

        :param query: SQL query to execute.
        :param params: Parameters for the query (optional).
        :return: None
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            self.connection.commit()
            print("Query executed successfully.")
        except Error as e:
            print(f"Error executing query: {e}")
            raise
        finally:
            cursor.close()

    def fetch_data(self, query, params=None):
        """
        Fetch data from the database.

        :param query: SQL query to execute.
        :param params: Parameters for the query (optional).
        :return: Fetched rows.
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return rows
        except Error as e:
            print(f"Error fetching data: {e}")
            raise
        finally:
            cursor.close()

# Example usage (comment out in production):
if __name__ == "__main__":
    db = DatabaseConnection(host="localhost", user="root", password="1234", database="StoreDB")
    try:
        db.connect()

        # Example data retrieval
        select_query = "SHOW TABLES"
        tables = db.fetch_data(select_query)
        print("Available Tables:")
        print(tabulate(tables, headers=["Tables"], tablefmt="grid"))

    finally:
        db.close_connection()
