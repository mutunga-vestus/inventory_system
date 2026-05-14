import customtkinter as ctk
from tkinter import messagebox, ttk
from database import get_db_connection
from utils import generate_sale_id
from datetime import datetime
from fpdf import FPDF
import os
import sys
import subprocess
import platform
from pathlib import Path


class SalesWindow:
    def __init__(self, parent, user, logout_callback):
        self.parent = parent
        self.user = user
        self.logout_callback = logout_callback
        self.cart = []
        self.setup_ui()

    def setup_ui(self):
        for widget in self.parent.winfo_children():
            widget.destroy()

        main_container = ctk.CTkFrame(self.parent)
        main_container.pack(fill="both", expand=True, padx=10, pady=10)

        header = ctk.CTkLabel(main_container, text="💰 Point of Sale (POS)",
                              font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(pady=10)

        # Search Bar
        search_frame = ctk.CTkFrame(main_container)
        search_frame.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(search_frame, text="Search Product:").pack(side="left", padx=5)
        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(search_frame, textvariable=self.search_var, width=300)
        self.search_entry.pack(side="left", padx=5, fill="x", expand=True)
        self.search_entry.bind("<Return>", lambda e: self.load_all_products())
        ctk.CTkButton(search_frame, text="Search",
                      command=self.load_all_products).pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="Clear", fg_color="gray",
                      command=self.clear_search).pack(side="left", padx=5)

        # Products Table
        prod_frame = ctk.CTkFrame(main_container)
        prod_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.tree = ttk.Treeview(prod_frame,
                                  columns=("ID", "Name", "Stock", "Price"),
                                  show="headings", height=10)
        self.tree.heading("ID", text="ID")
        self.tree.heading("Name", text="Product Name")
        self.tree.heading("Stock", text="Stock")
        self.tree.heading("Price", text="Selling Price")
        self.tree.column("ID", width=100)
        self.tree.column("Name", width=250)
        self.tree.column("Stock", width=80)
        self.tree.column("Price", width=120)

        vsb = ttk.Scrollbar(prod_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self.add_to_cart())

        # Cart Section
        cart_label_frame = ctk.CTkFrame(main_container)
        cart_label_frame.pack(fill="x", padx=10, pady=(8, 2))
        ctk.CTkLabel(cart_label_frame, text="🛒 Cart",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left", pady=5)

        cart_frame = ctk.CTkFrame(main_container)
        cart_frame.pack(fill="x", padx=10, pady=2)

        self.cart_tree = ttk.Treeview(cart_frame,
                                       columns=("Name", "Qty", "Price", "Total"),
                                       show="headings", height=6)
        for col in ("Name", "Qty", "Price", "Total"):
            self.cart_tree.heading(col, text=col)
            self.cart_tree.column(col, width=150)
        self.cart_tree.pack(fill="x", pady=5)

        # Bottom Bar
        bottom_frame = ctk.CTkFrame(main_container)
        bottom_frame.pack(fill="x", pady=10, padx=10)

        self.total_label = ctk.CTkLabel(bottom_frame, text="Total: Ksh 0.00",
                                        font=ctk.CTkFont(size=22, weight="bold"))
        self.total_label.pack(side="left", padx=20)

        btn_frame = ctk.CTkFrame(bottom_frame)
        btn_frame.pack(side="right")

        ctk.CTkButton(btn_frame, text="➕ Add to Cart", fg_color="#22C55E",
                      command=self.add_to_cart).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="✏️ Edit Qty", fg_color="#F59E0B",
                      command=self.edit_cart_item).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑 Remove Item", fg_color="#EF4444",
                      command=self.remove_from_cart).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🧹 Clear Cart", fg_color="#6B7280",
                      command=self.clear_cart).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🧾 Generate Bill (PDF)", fg_color="#6366F1",
                      command=self.generate_bill).pack(side="left", padx=5)

        self.load_all_products()

    def clear_search(self):
        self.search_var.set("")
        self.load_all_products()

    def load_all_products(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        conn = get_db_connection()
        search = self.search_var.get().strip()
        if search:
            products = conn.execute("""
                SELECT * FROM products WHERE quantity > 0
                AND (name LIKE ? OR product_id LIKE ? OR category LIKE ?)
            """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
        else:
            products = conn.execute(
                "SELECT * FROM products WHERE quantity > 0"
            ).fetchall()
        conn.close()

        for p in products:
            self.tree.insert("", "end", values=(
                p['product_id'], p['name'], p['quantity'],
                f"Ksh {p['selling_price']:.2f}"
            ))

    def add_to_cart(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product")
            return

        values = self.tree.item(selected[0])['values']
        available_stock = int(values[2])

        qty_win = ctk.CTkToplevel()
        qty_win.title("Enter Quantity")
        qty_win.geometry("300x200")
        qty_win.grab_set()
        qty_win.resizable(False, False)

        ctk.CTkLabel(qty_win, text=f"Product: {values[1]}",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)
        ctk.CTkLabel(qty_win, text=f"Available Stock: {available_stock}",
                     text_color="gray").pack()

        qty_entry = ctk.CTkEntry(qty_win, placeholder_text="Enter quantity")
        qty_entry.insert(0, "1")
        qty_entry.pack(pady=10, padx=30, fill="x")
        qty_entry.focus()

        def confirm_add(event=None):
            try:
                qty = int(qty_entry.get())
                if qty <= 0:
                    raise ValueError("Quantity must be positive")
                if qty > available_stock:
                    messagebox.showerror("Error", f"Only {available_stock} in stock!")
                    return

                price = float(str(values[3]).replace("Ksh ", ""))

                for item in self.cart:
                    if item['product_id'] == values[0]:
                        item['qty'] += qty
                        item['total'] = item['qty'] * item['price']
                        self.update_cart_display()
                        qty_win.destroy()
                        return

                self.cart.append({
                    'product_id': values[0],
                    'name': values[1],
                    'qty': qty,
                    'price': price,
                    'total': qty * price
                })
                self.update_cart_display()
                qty_win.destroy()
            except ValueError as ve:
                messagebox.showerror("Error", f"Invalid quantity: {ve}")

        qty_entry.bind("<Return>", confirm_add)
        ctk.CTkButton(qty_win, text="Add to Cart", command=confirm_add).pack(pady=10)

    def edit_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a cart item to edit")
            return

        index = self.cart_tree.index(selected[0])
        item = self.cart[index]

        edit_win = ctk.CTkToplevel()
        edit_win.title("Edit Quantity")
        edit_win.geometry("300x180")
        edit_win.grab_set()
        edit_win.resizable(False, False)

        ctk.CTkLabel(edit_win, text=f"Product: {item['name']}",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)

        qty_entry = ctk.CTkEntry(edit_win, placeholder_text="New quantity")
        qty_entry.insert(0, str(item['qty']))
        qty_entry.pack(pady=10, padx=30, fill="x")
        qty_entry.focus()

        def confirm_edit(event=None):
            try:
                new_qty = int(qty_entry.get())
                if new_qty <= 0:
                    raise ValueError
                self.cart[index]['qty'] = new_qty
                self.cart[index]['total'] = new_qty * item['price']
                self.update_cart_display()
                edit_win.destroy()
            except ValueError:
                messagebox.showerror("Error", "Please enter a valid quantity!")

        qty_entry.bind("<Return>", confirm_edit)
        ctk.CTkButton(edit_win, text="Update", command=confirm_edit).pack(pady=10)

    def update_cart_display(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)

        total = 0
        for item in self.cart:
            self.cart_tree.insert("", "end", values=(
                item['name'], item['qty'],
                f"Ksh {item['price']:.2f}", f"Ksh {item['total']:.2f}"
            ))
            total += item['total']

        self.total_label.configure(text=f"Total: Ksh {total:.2f}")

    def remove_from_cart(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a cart item to remove")
            return
        index = self.cart_tree.index(selected[0])
        del self.cart[index]
        self.update_cart_display()

    def clear_cart(self):
        if self.cart and messagebox.askyesno("Confirm", "Clear all items from cart?"):
            self.cart.clear()
            self.update_cart_display()

    def generate_bill(self):
        if not self.cart:
            messagebox.showwarning("Empty", "Cart is empty!")
            return

        sale_id = generate_sale_id()
        conn = get_db_connection()
        cursor = conn.cursor()
        total_profit = 0

        for item in self.cart:
            prod = cursor.execute(
                "SELECT cost_price, quantity FROM products WHERE product_id=?",
                (item['product_id'],)
            ).fetchone()
            cost = prod['cost_price'] if prod else 0
            stock = prod['quantity'] if prod else 0

            if item['qty'] > stock:
                messagebox.showerror(
                    "Stock Error",
                    f"'{item['name']}' only has {stock} in stock but cart has {item['qty']}!"
                )
                conn.close()
                return

            profit = (item['price'] - cost) * item['qty']
            total_profit += profit

            cursor.execute('''
                INSERT INTO sales (sale_id, product_id, product_name, quantity,
                                   selling_price, total, profit, sold_by, sold_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (sale_id, item['product_id'], item['name'], item['qty'],
                  item['price'], item['total'], profit,
                  self.user['username'], datetime.now().isoformat()))

            cursor.execute(
                "UPDATE products SET quantity = quantity - ? WHERE product_id = ?",
                (item['qty'], item['product_id'])
            )

        conn.commit()
        conn.close()

        bill_path = self.create_pdf_bill(sale_id, total_profit)

        self.cart.clear()
        self.update_cart_display()
        self.load_all_products()

        self._bill_options_dialog(sale_id, bill_path)

    def get_downloads_folder(self):
        """Return the user's Downloads folder path cross-platform."""
        if platform.system() == "Windows":
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as key:
                    downloads = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")[0]
                    return Path(downloads)
            except Exception:
                return Path.home() / "Downloads"
        else:
            return Path.home() / "Downloads"

    def create_pdf_bill(self, sale_id, total_profit=0):
        downloads = self.get_downloads_folder()
        downloads.mkdir(parents=True, exist_ok=True)
        filename = downloads / f"bill_{sale_id}.pdf"

        pdf = FPDF()
        pdf.add_page()

        # Header
        pdf.set_font("Arial", "B", 18)
        pdf.cell(190, 12, txt="INVENTORY PRO", ln=1, align='C')
        pdf.set_font("Arial", "B", 13)
        pdf.cell(190, 8, txt="Official Receipt", ln=1, align='C')
        pdf.set_font("Arial", size=10)
        pdf.cell(190, 6, txt="-" * 80, ln=1, align='C')

        # Bill info
        pdf.set_font("Arial", size=11)
        pdf.cell(95, 8, txt=f"Sale ID: {sale_id}", ln=0)
        pdf.cell(95, 8, txt=f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=1, align='R')
        pdf.cell(190, 8,
                 txt=f"Served By: {self.user.get('full_name', self.user['username'])}",
                 ln=1)
        pdf.cell(190, 4, txt="", ln=1)

        # Table header
        pdf.set_fill_color(50, 50, 80)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", "B", 11)
        pdf.cell(80, 9, "Product", border=1, fill=True)
        pdf.cell(20, 9, "Qty", border=1, align='C', fill=True)
        pdf.cell(45, 9, "Unit Price (Ksh)", border=1, align='C', fill=True)
        pdf.cell(45, 9, "Total (Ksh)", border=1, align='C', fill=True)
        pdf.ln()

        # Table rows
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", size=11)
        grand_total = 0
        fill = False
        for item in self.cart:
            pdf.set_fill_color(240, 240, 255) if fill else pdf.set_fill_color(255, 255, 255)
            pdf.cell(80, 8, item['name'][:30], border=1, fill=True)
            pdf.cell(20, 8, str(item['qty']), border=1, align='C', fill=True)
            pdf.cell(45, 8, f"{item['price']:.2f}", border=1, align='R', fill=True)
            pdf.cell(45, 8, f"{item['total']:.2f}", border=1, align='R', fill=True)
            pdf.ln()
            grand_total += item['total']
            fill = not fill

        # Grand total
        pdf.set_font("Arial", "B", 12)
        pdf.cell(145, 9, "GRAND TOTAL", border=1, align='R')
        pdf.cell(45, 9, f"Ksh {grand_total:.2f}", border=1, align='R')
        pdf.ln()

        # Footer
        pdf.set_font("Arial", "I", 10)
        pdf.cell(190, 10, txt="", ln=1)
        pdf.cell(190, 8, txt="Thank you for your purchase!", ln=1, align='C')
        pdf.cell(190, 6, txt="Powered by Inventory Pro", ln=1, align='C')

        pdf.output(str(filename))
        return str(filename)

    def _bill_options_dialog(self, sale_id, bill_path):
        """Show dialog with bill options: open folder, open PDF, print."""
        win = ctk.CTkToplevel()
        win.title("Bill Generated ✅")
        win.geometry("420x300")
        win.grab_set()
        win.resizable(False, False)

        ctk.CTkLabel(win, text="✅ Bill Generated Successfully!",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#22C55E").pack(pady=20)

        ctk.CTkLabel(win, text=f"Sale ID: {sale_id}",
                     font=ctk.CTkFont(size=13)).pack()
        ctk.CTkLabel(win, text=f"Saved to: Downloads",
                     font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(2, 15))

        btn_frame = ctk.CTkFrame(win, fg_color="transparent")
        btn_frame.pack(pady=5, padx=30, fill="x")

        def open_pdf():
            try:
                if platform.system() == "Windows":
                    os.startfile(bill_path)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.Popen(["open", bill_path])
                else:  # Linux
                    subprocess.Popen(["xdg-open", bill_path])
            except Exception as e:
                messagebox.showerror("Error", f"Could not open PDF:\n{e}")

        def open_folder():
            try:
                folder = str(Path(bill_path).parent)
                if platform.system() == "Windows":
                    subprocess.Popen(f'explorer /select,"{bill_path}"')
                elif platform.system() == "Darwin":
                    subprocess.Popen(["open", "-R", bill_path])
                else:
                    subprocess.Popen(["xdg-open", folder])
            except Exception as e:
                messagebox.showerror("Error", f"Could not open folder:\n{e}")

        def print_pdf():
            try:
                if platform.system() == "Windows":
                    os.startfile(bill_path, "print")
                elif platform.system() == "Darwin":
                    subprocess.Popen(["lpr", bill_path])
                else:
                    # Linux: try lpr, fallback to evince --preview
                    result = subprocess.run(["which", "lpr"], capture_output=True)
                    if result.returncode == 0:
                        subprocess.Popen(["lpr", bill_path])
                        messagebox.showinfo("Print", "Bill sent to printer!")
                    else:
                        subprocess.Popen(["xdg-open", bill_path])
                        messagebox.showinfo("Print", "Please use your PDF viewer to print.")
                if platform.system() != "Linux":
                    messagebox.showinfo("Print", "Bill sent to printer!")
            except Exception as e:
                messagebox.showerror("Error", f"Could not print:\n{e}")

        ctk.CTkButton(btn_frame, text="📄 Open PDF", height=42,
                      fg_color="#6366F1", command=open_pdf).pack(fill="x", pady=5)

        ctk.CTkButton(btn_frame, text="📁 Open Downloads Folder", height=42,
                      fg_color="#0EA5E9", command=open_folder).pack(fill="x", pady=5)

        ctk.CTkButton(btn_frame, text="🖨️ Print Bill", height=42,
                      fg_color="#22C55E", command=print_pdf).pack(fill="x", pady=5)

        ctk.CTkButton(btn_frame, text="Close", height=38,
                      fg_color="#6B7280", command=win.destroy).pack(fill="x", pady=5)