import customtkinter as ctk
from tkinter import messagebox, ttk
from database import get_db_connection
from datetime import datetime
from tkcalendar import DateEntry


class InventoryManager:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()

    def setup_ui(self):
        for widget in self.parent.winfo_children():
            widget.destroy()

        header = ctk.CTkLabel(self.parent, text="Inventory Management",
                              font=ctk.CTkFont(size=24, weight="bold"))
        header.pack(pady=15)

        # Top Bar
        top_frame = ctk.CTkFrame(self.parent)
        top_frame.pack(fill="x", padx=20, pady=10)

        self.search_entry = ctk.CTkEntry(top_frame, placeholder_text="Search by name, category or ID...")
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(top_frame, text="Search", width=100,
                      command=self.load_products).pack(side="left")
        ctk.CTkButton(top_frame, text="+ Add New Product",
                      fg_color="#22C55E", height=40,
                      command=self.add_product_window).pack(side="right", padx=10)

        # Table
        self.tree_frame = ctk.CTkFrame(self.parent)
        self.tree_frame.pack(fill="both", expand=True, padx=20, pady=10)

        columns = ("PID", "Name", "Category", "Stock", "Cost (Ksh)", "Selling (Ksh)", "Expiry")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", height=18)

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=110 if col != "Name" else 200)

        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.load_products()

        # Action Buttons
        btn_frame = ctk.CTkFrame(self.parent)
        btn_frame.pack(pady=10)

        ctk.CTkButton(btn_frame, text="Edit Product", fg_color="#6366F1",
                      command=self.edit_product).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Delete Product", fg_color="#D32F2F",
                      command=self.delete_product).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Refresh",
                      command=self.load_products).pack(side="left", padx=5)

    def load_products(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        conn = get_db_connection()
        search = self.search_entry.get().strip()

        if search:
            rows = conn.execute("""
                SELECT * FROM products
                WHERE name LIKE ? OR category LIKE ? OR product_id LIKE ?
            """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
        else:
            rows = conn.execute("SELECT * FROM products").fetchall()

        conn.close()

        for row in rows:
            self.tree.insert("", "end", values=(
                row['product_id'], row['name'], row['category'],
                row['quantity'], f"{row['cost_price']:.2f}",
                f"{row['selling_price']:.2f}", row['expiry_date']
            ))

    def generate_product_id(self):
        """Auto-generate next Product ID like PRD001, PRD002, ..."""
        conn = get_db_connection()
        rows = conn.execute(
            "SELECT product_id FROM products WHERE product_id LIKE 'PRD%'"
        ).fetchall()
        conn.close()

        max_num = 0
        for row in rows:
            try:
                num = int(row['product_id'].replace('PRD', ''))
                if num > max_num:
                    max_num = num
            except ValueError:
                pass

        return f"PRD{max_num + 1:03d}"

    def add_product_window(self):
        self._product_form_window(title="Add New Product", is_edit=False)

    def edit_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product to edit")
            return

        values = self.tree.item(selected[0])['values']
        pid = values[0]

        conn = get_db_connection()
        product = conn.execute("SELECT * FROM products WHERE product_id = ?", (pid,)).fetchone()
        conn.close()

        if product:
            self._product_form_window(title="Edit Product", is_edit=True, product=product)
        else:
            messagebox.showerror("Error", "Product not found")

    def _product_form_window(self, title, is_edit=False, product=None):
        win = ctk.CTkToplevel()
        win.title(title)
        win.geometry("700x520")
        win.grab_set()
        win.resizable(False, False)

        fields = {}

        left_col = ctk.CTkFrame(win)
        right_col = ctk.CTkFrame(win)

        left_col.pack(side="left", fill="both", expand=True, padx=30, pady=20)
        right_col.pack(side="right", fill="both", expand=True, padx=30, pady=20)

        # Left Column
        for text in ["Product ID*", "Product Name*", "Category*", "Quantity*"]:
            ctk.CTkLabel(left_col, text=text).pack(anchor="w", pady=(12, 2))
            entry = ctk.CTkEntry(left_col, height=38)
            entry.pack(fill="x", pady=2)
            fields[text] = entry

        # Auto-fill Product ID when adding new product
        if not is_edit:
            auto_id = self.generate_product_id()
            fields["Product ID*"].insert(0, auto_id)
            fields["Product ID*"].configure(state="disabled")

        # Right Column
        for text in ["Cost Price*", "Selling Price*"]:
            ctk.CTkLabel(right_col, text=text).pack(anchor="w", pady=(12, 2))
            entry = ctk.CTkEntry(right_col, height=38)
            entry.pack(fill="x", pady=2)
            fields[text] = entry

        # Pre-fill if editing
        if is_edit and product:
            fields["Product ID*"].insert(0, product['product_id'])
            fields["Product ID*"].configure(state="disabled")
            fields["Product Name*"].insert(0, product['name'])
            fields["Category*"].insert(0, product['category'])
            fields["Quantity*"].insert(0, product['quantity'])
            fields["Cost Price*"].insert(0, product['cost_price'])
            fields["Selling Price*"].insert(0, product['selling_price'])

        # Expiry Date
        ctk.CTkLabel(win, text="Expiry Date*").pack(anchor="w", padx=30, pady=(20, 5))

        cal_frame = ctk.CTkFrame(win)
        cal_frame.pack(fill="x", padx=30, pady=5)

        self.cal = DateEntry(cal_frame, date_pattern='yyyy-mm-dd',
                             width=20, height=2, font=("Arial", 12),
                             background="#2B2B2B", foreground="white")
        self.cal.pack(pady=5)

        if is_edit and product and product['expiry_date']:
            try:
                self.cal.set_date(product['expiry_date'])
            except Exception:
                pass

        btn_text = "Update Product" if is_edit else "Save Product"
        ctk.CTkButton(win, text=btn_text, height=50, fg_color="#22C55E",
                      font=ctk.CTkFont(size=16, weight="bold"),
                      command=lambda: self.save_product(
                          win, fields, is_edit,
                          product['product_id'] if is_edit else None
                      )).pack(pady=25, padx=30, fill="x")

    def save_product(self, win, fields, is_edit=False, old_pid=None):
        try:
            conn = get_db_connection()

            if is_edit:
                conn.execute('''
                    UPDATE products SET
                    name=?, category=?, quantity=?, cost_price=?,
                    selling_price=?, expiry_date=?, added_at=?
                    WHERE product_id=?
                ''', (
                    fields["Product Name*"].get().strip(),
                    fields["Category*"].get().strip(),
                    int(fields["Quantity*"].get()),
                    float(fields["Cost Price*"].get()),
                    float(fields["Selling Price*"].get()),
                    self.cal.get_date().strftime('%Y-%m-%d'),
                    datetime.now().isoformat(),
                    old_pid
                ))
                msg = "Product updated successfully!"
            else:
                # Read the auto-generated (disabled) Product ID
                pid_entry = fields["Product ID*"]
                pid_entry.configure(state="normal")
                pid_value = pid_entry.get().strip()
                pid_entry.configure(state="disabled")

                conn.execute('''
                    INSERT INTO products
                    (product_id, name, category, quantity, cost_price, selling_price,
                     expiry_date, added_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    pid_value,
                    fields["Product Name*"].get().strip(),
                    fields["Category*"].get().strip(),
                    int(fields["Quantity*"].get()),
                    float(fields["Cost Price*"].get()),
                    float(fields["Selling Price*"].get()),
                    self.cal.get_date().strftime('%Y-%m-%d'),
                    datetime.now().isoformat()
                ))
                msg = "Product added successfully!"

            conn.commit()
            conn.close()
            messagebox.showinfo("Success", msg)
            win.destroy()
            self.load_products()

        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers for Quantity and Prices")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product")
            return

        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this product?"):
            pid = self.tree.item(selected[0])['values'][0]
            conn = get_db_connection()
            conn.execute("DELETE FROM products WHERE product_id = ?", (pid,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "Product deleted successfully")
            self.load_products()
