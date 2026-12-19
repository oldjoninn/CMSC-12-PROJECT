
# Ralph Benedict V. Crisostomo
#Y6L
# Making a library inventory system in python

# Import the Fernet module from the cryptography package type: pip install cryptography
from cryptography.fernet import Fernet # type: ignore 

import A_bookmodule as Book # Import the Book class from the A_bookmodule file
import A_borrowmodule as Borrow # Import the Borrow class from the A_borrowmodule file
import A_logbookmodule as Log # Import the Logbook class from the A_logbookmodule file

# Function to add a book to the library
Book_Dict = {} #B1, B2, B3
Logbook = {} #L1, L2, L3
Borrow_List = {} #BL1, BL2, BL3
delcounter = 0

def load_key(): # Load the key from the file
    with open('filekey.key', 'rb') as filekey: # Open the file
        key = filekey.read() # Read the file
    return key # Return the key

def save_library(Book_Dict, Logbook, Borrow_List): # Function to save the library
    try:
        with open('savefiles.dat', 'w') as fileHandle: #open file
            for book_id, book_info in Book_Dict.items(): #loop through the dictionary
                fileHandle.write(f'{book_id},{book_info[0]},{book_info[1]},{book_info[2]},{book_info[3]},{book_info[4]}\n') #write to file
            for log_id, log_info in Logbook.items(): #loop through the dictionary
                fileHandle.write(f'{log_id},{log_info[0]},{log_info[1]},{log_info[2]},{log_info[3]}\n') #write to file
            for borrow_id, borrow_info in Borrow_List.items(): #loop through the dictionary
                fileHandle.write(f'{borrow_id},{borrow_info[0]},{borrow_info[1]},{borrow_info[2]}\n') #write to file
        print('Library saved!')

        key = load_key() # Load the key
        fernet = Fernet(key) 

        with open('savefiles.dat', 'rb') as file: # Open the file
            original = file.read() # Read the file

        encrypted = fernet.encrypt(original) # Encrypt the file
        
        with open('savefiles.dat', 'wb') as file: # Open the file
            file.write(encrypted) # Write the file

    except IOError as e: #catch error
        print(f'Error saving library: {e}')

def load_library(Book_Dict, Logbook, Borrow_List): # Function to load the library
    try:
        # Decrypt the file
        key = load_key() # Load the key
        fernet = Fernet(key)

        with open('savefiles.dat', 'rb') as fileHandle: # Open the file
            encrypted_data = fileHandle.read() # Read the file

        decrypted_data = fernet.decrypt(encrypted_data) # Decrypt the file

        
        with open('savefiles.dat', 'wb') as fileHandle: # Open the file
            fileHandle.write(decrypted_data) # Write the file

        # Load data into dictionaries
        with open('savefiles.dat', 'r') as fileHandle: # Open the file
            for line in fileHandle: # Loop through the file
                parts = line.strip().split(',') # Split the line into parts
                if len(parts) == 6: # Check the length of the parts and if its 6 then its part of book dict
                    book_id, title, author, date, status, borrowers = parts # Assign the parts to variables
                    borrowers_list = borrowers.strip('[]').split(';') if borrowers else [] # Convert borrowers to list
                    Book_Dict[book_id] = [title, author, date, status, borrowers_list] # Add the book to the dictionary
                elif len(parts) == 5: # Check the length of the parts and if its 5 then its part of logbook
                    log_id, name, date, time, purpose = parts
                    Logbook[log_id] = [name, date, time, purpose]
                elif len(parts) == 4: # Check the length of the parts and if its 4 then its part of borrow list
                    borrow_id, book_id, log_id, return_date = parts
                    Borrow_List[borrow_id] = [book_id, log_id, return_date]

    
    except IOError as e: #catch error
        print('')
    except Exception as e: #catch error
        print('')
    except: #catch error
        print('Error loading library.')
    
def main():
    load_library(Book_Dict, Logbook, Borrow_List) # Load the library
    Log.visit_lib(Book_Dict, Logbook, Borrow_List)
    while True:
        print("\nLibrary Inventory System")
        print("1. Add Book")
        print("2. Delete Book")
        print("3. Delete All Books")
        print("4. View Book")
        print("5. Edit Book")
        print("6. View Pending Books")
        print('----------------------')
        print("7. Borrow Book")
        print("8. Return Book")
        print("9. View All Entries")
        print("10. View Expected Returns")
        print('----------------------')
        print("11. View All Log Entries")
        print("12. View Transactions Per Day")
        print("13. Exit and Save")
        
        choice = input("Enter your choice: ")
        
        if choice == '1':
            Book.add_book(Book_Dict, delcounter)
        elif choice == '2':
            Book.delete_book(Book_Dict, delcounter)
        elif choice == '3':
            Book.delete_all_books(Book_Dict)
        elif choice == '4':
            print(Book.view_book(Book_Dict))
        elif choice == '5':
            Book.edit_book(Book_Dict)
        elif choice == '6':
            Book.view_pending_books(Book_Dict)
        elif choice == '7':
            Borrow.borrow_book(Book_Dict, Logbook, Borrow_List)
        elif choice == '8':
            Borrow.return_book(Book_Dict, Logbook, Borrow_List)
        elif choice == '9':
            Borrow.view_all_entries(Book_Dict, Logbook, Borrow_List)
        elif choice == '10':
            Borrow.view_expected_returns(Book_Dict, Logbook, Borrow_List)
        elif choice == '11':
            Log.view_all_entries(Book_Dict, Logbook, Borrow_List)
        elif choice == '12':
            Log.view_transactions_per_day(Book_Dict, Logbook, Borrow_List)
        elif choice == '13':
            save_library(Book_Dict, Logbook, Borrow_List)
            print("Saving and exiting the system.")
            break
        else:
            print("Invalid choice. Please try again.")

main()