# Module_4: Central Hub to Access Other Modules

# Function to call functionalities from Module_1
def use_module1():
    """
    Access Inventory Management (Module_1) functionalities.
    """
    import module_1
    print("\nAccessing Module 1: Inventory Management\n")
    module_1.main()

# Function to call functionalities from Module_2
def use_module2():
    """
    Access Billing Logic (Module_2) functionalities.
    """
    import module_2
    print("\nAccessing Module 2: Billing Logic\n")
    module_2.main()

# Function to call functionalities from Module_3
def use_module3():
    """
    Access Analysis and Reporting (Module_3) functionalities.
    """
    import module_3
    print("\nAccessing Module 3: Analytics and Reporting\n")
    module_3.main()

# Function to exit the program
def ending_program():
    """
    Exit the program.
    """
    print("\nExiting the program. Goodbye!")
    exit()

# Main function to interact with the user
def main():
    """
    Main menu to navigate between modules.
    """
    while True:
        print("\n******** Main Menu ********")
        print("1. Module 1: Inventory Management")
        print("2. Module 2: Billing Logic")
        print("3. Module 3: Analytics and Reporting")
        print("4. Exit")
        print("****************************")

        choice = input("Enter your choice: ")

        if choice == '1':
            use_module1()
        elif choice == '2':
            use_module2()
        elif choice == '3':
            use_module3()
        elif choice == '4':
            ending_program()
        else:
            print("\nInvalid choice. Please try again.")

# Optional: Password protection
def pswd():
    """
    Password protection for Module_4 access.
    """
    password = input("Enter Password: ")
    if password == "Hare Krishn":
        print("\nAccess Granted!")
        main()
    else:
        print("\nWrong Password! Try Again.")
        pswd()

# Uncomment the following line to enable password protection
pswd()

# Uncomment the following line to run without password protection
# main()
