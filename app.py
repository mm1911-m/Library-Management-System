import streamlit as st
import pyodbc
import pandas as pd
from datetime import date

# --- CONFIGURATION ---
SERVER_NAME = '.\SQLEXPRESS'  # <-- Change this to your SQL Server Name (e.g., DESKTOP-XXXX\SQLEXPRESS)
DATABASE_NAME = 'LibraryDB'

def get_connection():
    conn_str = (
        f'DRIVER={{SQL Server}};'
        f'SERVER={SERVER_NAME};'
        f'DATABASE={DATABASE_NAME};'
        f'Trusted_Connection=yes;'
    )
    return pyodbc.connect(conn_str)

st.set_page_config(page_title="Library System", layout="wide")
st.title("📚 Library Management System ")

# --- SIDEBAR NAVIGATION ---
menu = ["Books Inventory", "Manage Readers", "Manage Staff", "Borrowing System", "Reports"]
choice = st.sidebar.selectbox("Main Menu", menu)

# --- 1. BOOKS SECTION ---
if choice == "Books Inventory":
    st.subheader("Book List")
    try:
        conn = get_connection()
        query = """
        SELECT b.ISBN, b.Title, b.Category, b.Price, b.YearOfPublication, 
               p.Name as Publisher, a.Name as Author 
        FROM Books b
        LEFT JOIN Publishers p ON b.Publisher_ID = p.Publisher_ID
        LEFT JOIN Authors a ON b.Author_ID = a.Author_ID
        """
        df = pd.read_sql(query, conn)
        st.dataframe(df, use_container_width=True)
        conn.close()
    except Exception as e:
        st.error(f"Error: {e}")

# --- 2. READERS SECTION ---
elif choice == "Manage Readers":
    tab1, tab2 = st.tabs(["View All Readers", "Add New Reader"])
    
    with tab1:
        st.subheader("Registered Readers")
        try:
            conn = get_connection()
            df = pd.read_sql("SELECT * FROM Readers", conn)
            st.dataframe(df, use_container_width=True)
            conn.close()
        except Exception as e:
            st.error(f"Error: {e}")

    with tab2:
        st.subheader("Register New Reader")
        with st.form("reader_form"):
            f_name = st.text_input("First Name")
            l_name = st.text_input("Last Name")
            email = st.text_input("Email")
            address = st.text_input("Address")
            submit_reader = st.form_submit_button("Add Reader")
            
            if submit_reader:
                try:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO Readers (FirstName, LastName, Email, Address) VALUES (?, ?, ?, ?)", 
                                   (f_name, l_name, email, address))
                    conn.commit()
                    st.success("Reader added successfully!")
                    conn.close()
                except Exception as e:
                    st.error(f"Error: {e}")

# --- 3. STAFF SECTION ---
elif choice == "Manage Staff":
    tab1, tab2 = st.tabs(["View Staff", "Add New Staff"])
    
    with tab1:
        st.subheader("Staff Directory")
        try:
            conn = get_connection()
            # Not showing password for security
            df = pd.read_sql("SELECT Staff_ID, FirstName, LastName, Email, Login_Username FROM Staff", conn)
            st.dataframe(df, use_container_width=True)
            conn.close()
        except Exception as e:
            st.error(f"Error: {e}")

    with tab2:
        st.subheader("Register New Staff Member")
        with st.form("staff_form"):
            s_fname = st.text_input("First Name")
            s_lname = st.text_input("Last Name")
            s_email = st.text_input("Email")
            s_user = st.text_input("Username")
            s_pass = st.text_input("Password", type="password")
            submit_staff = st.form_submit_button("Create Account")
            
            if submit_staff:
                try:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO Staff (FirstName, LastName, Email, Login_Username, Login_Password_Hash) 
                        VALUES (?, ?, ?, ?, ?)""", 
                        (s_fname, s_lname, s_email, s_user, s_pass))
                    conn.commit()
                    st.success("Staff member created!")
                    conn.close()
                except Exception as e:
                    st.error(f"Error: {e}")

# --- 4. BORROWING SECTION ---
elif choice == "Borrowing System":
    tab1, tab2 = st.tabs(["Issue Book (Borrow)", "View Transactions"])
    
    conn = get_connection()
    
    with tab1:
        st.subheader("Issue a Book")
        
        # Get Lists for Dropdowns
        readers_df = pd.read_sql("SELECT User_ID, FirstName, LastName FROM Readers", conn)
        books_df = pd.read_sql("SELECT ISBN, Title FROM Books", conn)
        
        # Create formatted lists for display
        readers_list = [f"{row.User_ID} - {row.FirstName} {row.LastName}" for index, row in readers_df.iterrows()]
        books_list = [f"{row.ISBN} - {row.Title}" for index, row in books_df.iterrows()]
        
        with st.form("borrow_form"):
            selected_reader = st.selectbox("Select Reader", readers_list)
            selected_book = st.selectbox("Select Book", books_list)
            due_date = st.date_input("Due Date")
            submit_borrow = st.form_submit_button("Confirm Issue")
            
            if submit_borrow:
                try:
                    # Extract ID and ISBN from string
                    r_id = selected_reader.split(" - ")[0]
                    b_isbn = selected_book.split(" - ")[0]
                    
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO Borrowing_Transactions (User_ID, Book_ISBN, DueDate) 
                        VALUES (?, ?, ?)""", 
                        (r_id, b_isbn, due_date))
                    conn.commit()
                    st.success(f"Book issued to Reader ID {r_id}")
                except Exception as e:
                    st.error(f"Error: {e}")

    with tab2:
        st.subheader("Active Borrowing Records")
        query_trans = """
        SELECT t.Transaction_ID, r.FirstName + ' ' + r.LastName as Reader, 
               b.Title, t.ReserveDate, t.DueDate, t.ReturnDate
        FROM Borrowing_Transactions t
        JOIN Readers r ON t.User_ID = r.User_ID
        JOIN Books b ON t.Book_ISBN = b.ISBN
        ORDER BY t.Transaction_ID DESC
        """
        df_trans = pd.read_sql(query_trans, conn)
        st.dataframe(df_trans, use_container_width=True)
    
    conn.close()

# --- 5. REPORTS SECTION ---
elif choice == "Reports":
    tab1, tab2 = st.tabs(["View Reports", "Create Report"])
    
    with tab1:
        st.subheader("System Reports")
        try:
            conn = get_connection()
            # Show Staff Name instead of ID
            query_rep = """
            SELECT r.Reg_No, r.Details, r.Report_Date, s.Login_Username as Created_By
            FROM Reports r
            LEFT JOIN Staff s ON r.Staff_ID = s.Staff_ID
            """
            df = pd.read_sql(query_rep, conn)
            st.dataframe(df, use_container_width=True)
            conn.close()
        except Exception as e:
            st.error(f"Error: {e}")

    with tab2:
        st.subheader("Create New Report")
        conn = get_connection()
        staff_df = pd.read_sql("SELECT Staff_ID, Login_Username FROM Staff", conn)
        staff_list = [f"{row.Staff_ID} - {row.Login_Username}" for index, row in staff_df.iterrows()]
        
        with st.form("report_form"):
            reg_no = st.text_input("Registration No (Reg_No)")
            details = st.text_area("Report Details")
            selected_staff = st.selectbox("Created By (Staff)", staff_list)
            submit_report = st.form_submit_button("Save Report")
            
            if submit_report:
                try:
                    s_id = selected_staff.split(" - ")[0]
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO Reports (Reg_No, Details, Staff_ID) VALUES (?, ?, ?)", 
                                   (reg_no, details, s_id))
                    conn.commit()
                    st.success("Report saved!")
                except Exception as e:
                    st.error(f"Error: {e}")
        conn.close()