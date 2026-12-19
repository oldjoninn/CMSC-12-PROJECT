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

def borrow_book(Book_Dict, Logbook, Borrow_List): # Function to borrow a book
    name = input('Enter your name: ') # Get the name of the borrower
    date = valid_date() # Get the date of borrowing
    time = valid_time() # Get the date and time of borrowing
    purpose = 'borrow' # Set the purpose of the log entry
    Log_ID = "L" + str(len(Logbook) + 1) # Create a log ID
    borrow_title = input('Enter the title of the book you want to borrow: ') # Get the title of the book to borrow
    borrow_author = input('Enter the author of the book you want to borrow: ') # Get the author of the book to borrow
    return_date = valid_return_date() # Get the return date of the book
    for book_id, book_info in Book_Dict.items(): # Loop through the book dictionary
        if borrow_title == book_info[0] and borrow_author == book_info[1]: # Check if the book is found
            if book_info[3] == 'Available': # Check if the book is available
                book_info[3] = 'Unavailable' # Set the book status to unavailable
                Borrow_ID = "B" + str(len(Borrow_List) + 1) # Create a borrow ID
                book_info[4].append(Borrow_ID) # Add the borrow ID to the book
                Borrow_List[Borrow_ID] = [book_id, Log_ID, return_date] # Add the borrow entry to the borrow list 
                Logbook[Log_ID] = [name, date, time, purpose] # Add the log entry to the logbook
                print(f'{borrow_title} has been borrowed by {name}!') # Print a success message
            else:
                print('Book is currently unavailable.')
            break
    else:
        print('Book not found.')
    

def return_book(Book_Dict, Logbook, Borrow_List): # Function to return a book
    name = input('Enter your name: ') # Get the name of the borrower
    date = valid_date() # Get the date of return
    time = valid_time() # Get the time of return
    purpose = 'return' # Set the purpose of the log entry
    Log_ID = "L" + str(len(Logbook) + 1) # Create a log ID
    return_title = input('Enter the title of the book you want to return: ') # Get the title of the book to return
    return_author = input('Enter the author of the book you want to return: ') # Get the author of the book to return
    for book_id, book_info in Book_Dict.items():    # Loop through the book dictionary
        if return_title == book_info[0] and return_author == book_info[1]: # Check if the book is found
            if book_info[3] == 'Unavailable': # Check if the book is unavailable
                book_info[3] = 'Available'
                if book_info[4]: # Check if the borrow list is not empty
                    Borrow_ID = book_info[4][-1] # Use the last borrow ID from the book's borrow list
                book_info[4].remove(Borrow_ID) # Remove the borrow ID from the book
                Logbook[Log_ID] = [name, date, time, purpose]
                print(f'{return_title} has been returned by {name}!') # Print a success message
            else:
                print('Book is currently available.') # Print an error message
            break
    else:
        print('Book not found.') # Print an error message

def view_all_entries(Book_Dict, Logbook, Borrow_List): # Function to view all log entries
    for borrow_id, borrow_info in Borrow_List.items(): # Loop through the borrow list
        book_info = Book_Dict[borrow_info[0]] # Get the book information
        log_info = Logbook[borrow_info[1]] # Get the log information
        print(f"Borrow ID: {borrow_id}") 
        print(f"Title: {book_info[0]}")
        print(f"Author: {book_info[1]}")
        print(f"Date Published: {book_info[2]}")
        print(f"Return Date: {borrow_info[2]}")
        print(f"Borrower: {log_info[0]}")

def view_expected_returns(Book_Dict, Logbook, Borrow_List): # Function to view all expected returns
    return_date = valid_return_date() # Get the return date
    for borrow_id, borrow_info in Borrow_List.items(): # Loop through the borrow list
        if borrow_info[2] == return_date: # Check if the return date matches
            book_id = borrow_info[0] # Get the book ID
            log_id = borrow_info[1] # Get the log ID
            book_info = Book_Dict[book_id] # Get the book information
            log_info = Logbook[log_id] # Get the log information
            print(f"Borrow ID: {borrow_id}")
            print(f"Title: {book_info[0]}")
            print(f"Author: {book_info[1]}")
            print(f"Date Published: {book_info[2]}")
            print(f"Status: {book_info[4]}")
            print(f"Borrower: {log_info[0]}")