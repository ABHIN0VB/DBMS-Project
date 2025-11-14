import customtkinter as ctk
from tkinter import ttk, END, messagebox
import mysql.connector
import datetime

# ------------------ MySQL Connection ------------------ #
def connect_db():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root@123",
            database="library_db"
        )
        return conn
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect:\n{err}")
        return None


# ------------------ Main Application ------------------ #
class LibraryManagementSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 Library Management System v2.5")
        self.root.geometry("1600x900+0+0")
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        header = ctk.CTkFrame(self.root, fg_color="#1E3A8A", height=80, corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="📚 Library Management System",
                     font=("Segoe UI", 34, "bold"), text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        nav_frame = ctk.CTkFrame(self.root, fg_color="#E3F2FD", corner_radius=0, height=60)
        nav_frame.pack(fill="x")
        nav_buttons = [
            ("🏠 Dashboard", self.show_dashboard),
            ("👤 Members", self.show_members),
            ("📘 Books", self.show_books),
            ("💰 Transactions", self.show_transactions),
            ("⏰ Overdue", self.show_overdue),
            ("ℹ About", self.show_about)
        ]
        for i, (text, cmd) in enumerate(nav_buttons):
            ctk.CTkButton(nav_frame, text=text, command=cmd,
                          fg_color="#1E40AF", hover_color="#1E3A8A",
                          font=("Segoe UI", 13, "bold"), width=150, height=40).grid(row=0, column=i, padx=15, pady=10)

        self.main_content = ctk.CTkFrame(self.root, fg_color="#F9FAFB")
        self.main_content.pack(fill="both", expand=True)
        # prepare attributes used by other methods
        self.entries = {}
        self.book_map = {}
        self.member_table = None
        self.book_table = None
        self.transaction_table = None
        self.book_dropdown = None
        self.show_dashboard()

    def clear_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()

    # ------------------ Dashboard ------------------ #
    def show_dashboard(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="📊 Library Overview",
                     font=("Segoe UI", 26, "bold"), text_color="#1E3A8A").pack(pady=20)

        stats_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15)
        stats_frame.pack(pady=10, padx=20, fill="x")

        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM members")
            total_members = cursor.fetchone()[0] or 0
            cursor.execute("SELECT SUM(quantity) FROM books")
            total_books = cursor.fetchone()[0] or 0
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE return_date IS NULL")
            borrowed_books = cursor.fetchone()[0] or 0
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE return_date IS NULL AND borrow_date < CURDATE() - INTERVAL 5 DAY")
            overdue_books = cursor.fetchone()[0] or 0
        except Exception:
            total_members = total_books = borrowed_books = overdue_books = 0
        finally:
            conn.close()

        for i, (label, value) in enumerate([
            ("Total Members", total_members),
            ("Books Available", total_books),
            ("Books Borrowed", borrowed_books),
            ("Overdue Books", overdue_books)
        ]):
            card = ctk.CTkFrame(stats_frame, corner_radius=10, fg_color="#E3F2FD")
            card.grid(row=0, column=i, padx=15, pady=15, ipadx=30, ipady=30)
            ctk.CTkLabel(card, text=str(value), font=("Segoe UI", 26, "bold"), text_color="#1E3A8A").pack()
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 14)).pack()

    # ------------------ Members ------------------ #
    def show_members(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="👤 Member Management",
                     font=("Segoe UI", 24, "bold"), text_color="#1E3A8A").pack(pady=20)

        form_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15)
        form_frame.pack(pady=10, padx=20, fill="x")

        fields = ["Member Type", "PRN No", "First Name", "Last Name", "Address", "Mobile No"]
        self.entries = {}
        for i, field in enumerate(fields):
            ctk.CTkLabel(form_frame, text=field, font=("Segoe UI", 13, "bold")).grid(row=i, column=0, sticky="w", padx=20, pady=10)
            entry = ctk.CTkEntry(form_frame, width=250, placeholder_text=f"Enter {field}")
            entry.grid(row=i, column=1, padx=20, pady=10)
            self.entries[field] = entry

        ctk.CTkLabel(form_frame, text="Select Book", font=("Segoe UI", 13, "bold")).grid(row=len(fields), column=0, sticky="w", padx=20, pady=10)
        self.book_dropdown = ctk.CTkComboBox(form_frame, width=250)
        self.book_dropdown.grid(row=len(fields), column=1, padx=20, pady=10)
        self.load_books()

        button_frame = ctk.CTkFrame(self.main_content, fg_color="#E3F2FD", corner_radius=10)
        button_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkButton(button_frame, text="Add", width=130, fg_color="#1E40AF", command=self.add_member).pack(side="left", padx=15, pady=10)
        ctk.CTkButton(button_frame, text="Update", width=130, fg_color="#0E7490", command=self.update_member).pack(side="left", padx=15, pady=10)
        ctk.CTkButton(button_frame, text="Delete", width=130, fg_color="#DC2626", command=self.delete_member).pack(side="left", padx=15, pady=10)
        ctk.CTkButton(button_frame, text="Return Book", width=150, fg_color="#15803D", command=self.return_book).pack(side="left", padx=15, pady=10)
        ctk.CTkButton(button_frame, text="Show Inactive Members", width=200, fg_color="#6B7280",
                      command=self.show_inactive_members).pack(side="left", padx=15, pady=10)

        table_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15)
        table_frame.pack(fill="both", expand=True, padx=20, pady=20)

        columns = ("ID", "Member Type", "PRN No", "First Name", "Last Name", "Address", "Mobile No", "Book")
        self.member_table = ttk.Treeview(table_frame, columns=columns, show="headings")
        for col in columns:
            self.member_table.heading(col, text=col)
            self.member_table.column(col, width=150, anchor="center")
        self.member_table.pack(fill="both", expand=True)
        self.member_table.bind("<<TreeviewSelect>>", self.on_member_select)
        self.load_members()

    def on_member_select(self, event):
        """Load selected member data into entry boxes for editing"""
        selected = self.member_table.selection()
        if not selected:
            return
        values = self.member_table.item(selected[0])["values"]
        keys = list(self.entries.keys())
        for i in range(6):
            self.entries[keys[i]].delete(0, END)
            self.entries[keys[i]].insert(0, values[i + 1] if len(values) > i + 1 else "")

    def load_books(self):
        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("SELECT id, title FROM books")
        books = cursor.fetchall()
        # Map display string to id
        self.book_map = {f"{title} (ID:{id})": id for id, title in books}
        try:
            self.book_dropdown.configure(values=list(self.book_map.keys()))
        except Exception:
            # In case dropdown is not created yet
            pass
        conn.close()

    def add_member(self):
        data = {f: self.entries[f].get().strip() for f in self.entries}
        book_label = self.book_dropdown.get()
        book_id = self.book_map.get(book_label)

        if not all(data.values()) or not book_id:
            messagebox.showerror("Error", "Please fill all fields and select a book.")
            return

        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO members (member_type, prn_no, first_name, last_name, address, mobile_no, selected_book_id, is_active)
                VALUES (%s,%s,%s,%s,%s,%s,%s, TRUE)
            """, (data["Member Type"], data["PRN No"], data["First Name"], data["Last Name"], data["Address"], data["Mobile No"], book_id))

            member_id = cursor.lastrowid
            borrow_date = datetime.date.today()
            cursor.execute("""
                INSERT INTO transactions (member_id, book_id, borrow_date)
                VALUES (%s,%s,%s)
            """, (member_id, book_id, borrow_date))
            conn.commit()
            messagebox.showinfo("Success", "Member added and transaction recorded.")
            self.load_members()
        except mysql.connector.Error as err:
            messagebox.showerror("Error", str(err))
        finally:
            conn.close()

    def update_member(self):
        selected = self.member_table.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a member to update.")
            return
        member_id = self.member_table.item(selected[0])["values"][0]
        data = {f: self.entries[f].get().strip() for f in self.entries}
        if not all(data.values()):
            messagebox.showerror("Error", "All fields are required.")
            return
        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE members SET member_type=%s, prn_no=%s, first_name=%s,
            last_name=%s, address=%s, mobile_no=%s WHERE id=%s
        """, (data["Member Type"], data["PRN No"], data["First Name"], data["Last Name"], data["Address"], data["Mobile No"], member_id))
        conn.commit()
        conn.close()
        messagebox.showinfo("Updated", "Member record updated.")
        self.load_members()

    def delete_member(self):
        selected = self.member_table.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a member to delete.")
            return
        member_id = self.member_table.item(selected[0])["values"][0]

        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        # Soft delete
        cursor.execute("UPDATE members SET is_active=FALSE WHERE id=%s", (member_id,))
        conn.commit()
        conn.close()
        messagebox.showinfo("Deactivated", "Member marked as inactive (not permanently deleted).")
        self.load_members()

    def load_members(self):
        if self.member_table:
            for row in self.member_table.get_children():
                self.member_table.delete(row)
        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("""
           SELECT m.id, m.member_type, m.prn_no, m.first_name, m.last_name, m.address, m.mobile_no, b.title
           FROM members m
           LEFT JOIN books b ON m.selected_book_id = b.id
           WHERE m.is_active = TRUE
           """)
        for row in cursor.fetchall():
            self.member_table.insert("", END, values=row)
        conn.close()

    def show_inactive_members(self):
        """Display members where is_active = FALSE"""
        if self.member_table:
            for row in self.member_table.get_children():
                self.member_table.delete(row)

        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, m.member_type, m.prn_no, m.first_name, m.last_name, m.address, m.mobile_no, b.title
            FROM members m
            LEFT JOIN books b ON m.selected_book_id = b.id
            WHERE m.is_active = FALSE
        """)
        for row in cursor.fetchall():
            self.member_table.insert("", END, values=row)
        conn.close()
        messagebox.showinfo("Info", "Showing inactive members only.")

    def return_book(self):
        selected = self.member_table.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a member to process return.")
            return
        member_id = self.member_table.item(selected[0])["values"][0]
        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.id, t.book_id, t.borrow_date
            FROM transactions t
            WHERE t.member_id=%s AND t.return_date IS NULL
        """, (member_id,))
        record = cursor.fetchone()
        if not record:
            messagebox.showinfo("Info", "No borrowed book found for this member.")
            conn.close()
            return
        txn_id, book_id, borrow_date = record
        today = datetime.date.today()
        days = (today - borrow_date).days if borrow_date else 0
        fine = 0 if days <= 5 else (days - 5) * 10
        cursor.execute("UPDATE transactions SET return_date=%s WHERE id=%s", (today, txn_id))
        conn.commit()
        conn.close()
        messagebox.showinfo("Returned", f"Book returned successfully.\nFine: ₹{fine}")
        self.load_members()

    # ------------------ Books ------------------ #
    def show_books(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="📘 Book Management",
                     font=("Segoe UI", 24, "bold"), text_color="#1E3A8A").pack(pady=20)

        table_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15)
        table_frame.pack(fill="both", expand=True, padx=20, pady=20)
        columns = ("ID", "Title", "Author", "Genre", "Quantity")
        self.book_table = ttk.Treeview(table_frame, columns=columns, show="headings")
        for col in columns:
            self.book_table.heading(col, text=col)
            self.book_table.column(col, width=150, anchor="center")
        self.book_table.pack(fill="both", expand=True)
        self.load_books_table()

        button_frame = ctk.CTkFrame(self.main_content, fg_color="#E3F2FD")
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Update Book", width=130, fg_color="#0E7490", command=self.update_book).pack(side="left", padx=15, pady=10)
        ctk.CTkButton(button_frame, text="Delete Book", width=130, fg_color="#DC2626", command=self.delete_book).pack(side="left", padx=15, pady=10)

    def load_books_table(self):
        if self.book_table:
            for row in self.book_table.get_children():
                self.book_table.delete(row)
        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books")
        for row in cursor.fetchall():
            self.book_table.insert("", END, values=row)
        conn.close()

    def update_book(self):
        selected = self.book_table.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a book to update.")
            return
        book_id = self.book_table.item(selected[0])["values"][0]
        title = self.book_table.item(selected[0])["values"][1]
        # CustomTkinter's simple input dialog:
        new_title = ctk.CTkInputDialog(text="Enter new title:", title="Update Book").get_input()
        if not new_title:
            return
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE books SET title=%s WHERE id=%s", (new_title, book_id))
        conn.commit()
        conn.close()
        messagebox.showinfo("Updated", f"Book '{title}' updated to '{new_title}'.")
        self.load_books_table()

    def delete_book(self):
        selected = self.book_table.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a book to delete.")
            return
        book_id = self.book_table.item(selected[0])["values"][0]
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM books WHERE id=%s", (book_id,))
        conn.commit()
        conn.close()
        messagebox.showinfo("Deleted", "Book deleted successfully.")
        self.load_books_table()

    def show_transactions(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="💰 Transactions",
                     font=("Segoe UI", 24, "bold"), text_color="#1E3A8A").pack(pady=20)

        table_frame = ctk.CTkFrame(self.main_content, fg_color="white", corner_radius=15)
        table_frame.pack(fill="both", expand=True, padx=20, pady=20)

        columns = ("Transaction ID", "Member Name", "Book Title", "Borrow Date", "Return Date")
        self.transaction_table = ttk.Treeview(table_frame, columns=columns, show="headings")

        for col in columns:
            self.transaction_table.heading(col, text=col)
            self.transaction_table.column(col, width=180, anchor="center")

        self.transaction_table.pack(fill="both", expand=True, padx=10, pady=10)

        conn = connect_db()
        if not conn:
            return
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    t.id, 
                    CONCAT(m.first_name, ' ', m.last_name) AS member_name, 
                    b.title AS book_title, 
                    t.borrow_date, 
                    t.return_date
                FROM transactions t
                JOIN members m ON t.member_id = m.id
                JOIN books b ON t.book_id = b.id
                ORDER BY t.id DESC
            """)
            transactions = cursor.fetchall()
            for row in transactions:
                self.transaction_table.insert("", END, values=row)
            if not transactions:
                ctk.CTkLabel(self.main_content, text="⚠ No transactions recorded yet.",
                             font=("Segoe UI", 16, "bold"), text_color="gray").pack(pady=20)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load transactions:\n{err}")
        finally:
            conn.close()

    def show_overdue(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="⏰ Overdue Section Coming Soon", font=("Segoe UI", 20, "bold")).pack(pady=50)

    def show_about(self):
        self.clear_content()
        ctk.CTkLabel(self.main_content, text="ℹ Library Management System v2.5", font=("Segoe UI", 20, "bold")).pack(pady=50)


# ------------------ Run ------------------ #
if __name__ == "__main__":
    root = ctk.CTk()
    app = LibraryManagementSystem(root)
    root.mainloop()
