def valid_date(): #Function that validates the date input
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

def add_book(Book_Dict, delcounter): #Function that adds books
    title = input('Enter the title of the book: ') #input for book title
    author = input('Enter the author of the book: ') #input for book author
    date = valid_date() #input for date published
    Book_ID = "B" + str(len(Book_Dict) + 1 + delcounter) #generating a unique ID for the book # MAGLAGAY NG DELETE COUNTER TAPOS ADD MO NA LANG JIC
    Status = 'Available'
    Borrowers = []
    Book_Dict[Book_ID] = [title, author, date, Status, Borrowers] #adding the book to the dictionary
    print(f'Added {title} into the library!') #print statement to confirm the addition of the book

def delete_book(Book_Dict,delcounter): #Function that deletes books
    del_title= input('Enter the title of the book you want to delete: ') #input for book title
    del_author= input('Enter the author of the book you want to delete: ') #input for book author
    for book_id, book_info in Book_Dict.items():
        if del_title == book_info[0] and del_author == book_info[1]:
            del Book_Dict[book_id]
            delcounter += 1
            print(f'{del_title} by {del_author} has been deleted from the library!')
            break #breaks the loop if the book is found
    else:
        print('Book not found.')
    return Book_Dict,delcounter #returns the updated dictionary and delete counter

def delete_all_books(Book_Dict): #Function that deletes all books
    delall = input('Are you sure you want to delete all books? (y/n): ') #input for confirmation
    if delall.lower() == 'y': #if the user confirms the deletion
        Book_Dict.clear() #clears the dictionary
        print('All books have been deleted from the library!') #print statement to confirm deletion
    elif delall.lower() == 'n': #if the user cancels the deletion
        print('No books were deleted.') #print statement if the user cancels the deletion
    else: #if the user inputs an invalid response
        print('Invalid input.')
    return

def view_book(Book_Dict): #Function that views a book
    view_title = input('Enter the title of the book you want to view: ') #input for book title
    for book_id, book_info in Book_Dict.items(): #iterates through the dictionary
        if view_title == book_info[0]: #if the input title matches the title in the dictionary
            print(f"Title: {book_info[0]}") 
            print(f"Author: {book_info[1]}")
            print(f"Date Published: {book_info[2]}")
            print(f"Status: {book_info[3]}")
            print(f"Borrowers: {book_info[4]}")
            break
    else:
        return 'Book not found.'

def edit_book(Book_Dict): #Function that edits a book
    view_title = input('Enter the title of the book you want to edit: ') #input for book title
    for book_id, book_info in Book_Dict.items(): #iterates through the dictionary
        if view_title == book_info[0]: #if the input title matches the title in the dictionary
            print(f"Title: {book_info[0]}")
            print(f"Author: {book_info[1]}")
            print(f"Date Published: {book_info[2]}")
            new_title = input('Enter the new title: ') #input for new title
            new_author = input('Enter the new author: ') #input for new author
            new_date = valid_date() #input for new date published
            book_info[0] = new_title #updates the title
            book_info[1] = new_author #updates the author
            book_info[2] = new_date #updates the date published
            print('Book has been updated!')
        else: #if the input title does not match any title in the dictionary
            print('Invalid book.')
        break

def view_pending_books(Book_Dict): #Function that views all pending books
    for book_id, book_info in Book_Dict.items(): #iterates through the dictionary
        if book_info[3] == 'Unavailable': #if the book status is 'Unavailable'
            print(f"Title: {book_info[0]}") #print the book
            print(f"Author: {book_info[1]}")
            print(f"Date Published: {book_info[2]}")
            print(f"Status: {book_info[3]}")
            print(f"Borrowers: {book_info[4]}")
    return