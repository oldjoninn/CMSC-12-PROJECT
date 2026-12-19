def valid_date():
    while True:
        date_input = input("Enter a date (e.g., 9 Jan 2024): ") # Split the input into parts
        parts = date_input.split()
        
        # Validate the format
        if len(parts) == 3:
            day, month, year = parts
            # Check if the day is a number and valid
            if day.isdigit() and 1 <= int(day) <= 31:
                # Check if the month is a valid abbreviated name
                valid_months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
                if month in valid_months:
                    # Check if the year is a number
                    if year.isdigit():
                        return f"{day} {month} {year}"
        
        # If validation fails, print an error and ask again
        print("Invalid format. Please enter the date in the format '9 Jan 2024'.")

def valid_return_date():
    while True:
        date_input = input("Enter a return date (e.g., 9 Jan 2024): ") # Split the input into parts
        parts = date_input.split()
        
        # Validate the format
        if len(parts) == 3:
            day, month, year = parts
            # Check if the day is a number and valid
            if day.isdigit() and 1 <= int(day) <= 31:
                # Check if the month is a valid abbreviated name
                valid_months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
                if month in valid_months:
                    # Check if the year is a number
                    if year.isdigit():
                        return f"{day} {month} {year}"
        
        # If validation fails, print an error and ask again
        print("Invalid format. Please enter the date in the format '9 Jan 2024'.")

def valid_time():
    while True:
        time_input = input("Enter a time (e.g., 08:30AM): ")
        # Split the input into time and period
        time_part = time_input[:-2]
        period = time_input[-2:]
        
        # Check if the period is valid (AM or PM)
        if period in ["AM", "PM"]:
            # Split the time into hours and minutes
            time_parts = time_part.split(":")
            if len(time_parts) == 2:
                hours, minutes = time_parts
                # Validate hours and minutes
                if (hours.isdigit() and 1 <= int(hours) <= 12 and
                    minutes.isdigit() and 0 <= int(minutes) < 60):
                    return f"{time_part}{period}"
                
        print("Invalid format. Please enter the time in the format '08:30AM'.") # If validation fails, print an error and ask again

def visit_lib(Book_Dict, Logbook, Borrow_List): # Function to visit the library
    print('Welcome to the library :DD') # Print a welcome message
    name = input('Enter your name: ') # Get the name of the visitor
    date = valid_date() # Get the date of the visit
    time = valid_time() # Get the time of the visit
    purpose = 'visit'
    Log_ID = "L" + str(len(Logbook) + 1) # Create a log ID
    Logbook[Log_ID] = [name, date, time, purpose] # Add the log entry to the logbook
    print(f'Log entry created with ID: {Log_ID}') # Print the log ID

def view_all_entries(Book_Dict, Logbook, Borrow_List): # Function to view all log entries
    for log_id, log_info in Logbook.items(): # Iterate over the logbook
        print(f"Log ID: {log_id}") 
        print(f"Person Name: {log_info[0]}")
        print(f"Date: {log_info[1]}")
        print(f"Time: {log_info[2]}")
        print(f"Purpose: {log_info[3]}")
        print('---')

def view_transactions_per_day(Book_Dict, Logbook, Borrow_List): # Function to view transactions per day
    search_date = valid_date() # Get the date to search for
    for log_id, log_info in Logbook.items(): # Iterate over the logbook
        if log_info[1] == search_date: # Check if the date matches
            print(f"Log ID: {log_id}") 
            print(f"Person Name: {log_info[0]}")
            print(f"Date: {log_info[1]}")
            print(f"Time: {log_info[2]}")
            print(f"Purpose: {log_info[3]}")
            print('---')