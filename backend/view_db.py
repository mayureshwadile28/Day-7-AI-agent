import sqlite3
import tkinter as tk
from tkinter import ttk
import os

def fetch_data(query):
    db_path = "grocery.db"
    if not os.path.exists(db_path):
        return []
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        rows = [dict(row) for row in cursor.fetchall()]
        return rows
    except:
        return []
    finally:
        conn.close()

def create_view():
    root = tk.Tk()
    root.title("Grocery Database Viewer")
    root.geometry("1000x600")

    # Style
    style = ttk.Style()
    style.theme_use('clam')

    # Notebook (Tabs)
    notebook = ttk.Notebook(root)
    notebook.pack(fill='both', expand=True, padx=10, pady=10)

    # --- Tab 1: Products ---
    tab_products = ttk.Frame(notebook)
    notebook.add(tab_products, text='Products')

    # Title
    lbl_title_prod = ttk.Label(tab_products, text="📦 Product Catalog & Stock", font=('Helvetica', 14, 'bold'))
    lbl_title_prod.pack(pady=(10, 10))
    
    # Treeview Products
    tree_prod = ttk.Treeview(tab_products, columns=('ID', 'Name', 'Category', 'Price', 'Stock'), show='headings')
    tree_prod.heading('ID', text='ID')
    tree_prod.heading('Name', text='Name')
    tree_prod.heading('Category', text='Category')
    tree_prod.heading('Price', text='Price')
    tree_prod.heading('Stock', text='Stock')
    
    tree_prod.column('ID', width=100)
    tree_prod.column('Name', width=250)
    tree_prod.column('Category', width=120)
    tree_prod.column('Price', width=80)
    tree_prod.column('Stock', width=80)
    
    scrollbar_prod = ttk.Scrollbar(tab_products, orient=tk.VERTICAL, command=tree_prod.yview)
    tree_prod.configure(yscroll=scrollbar_prod.set)
    tree_prod.pack(side=tk.LEFT, fill='both', expand=True)
    scrollbar_prod.pack(side=tk.RIGHT, fill='y')

    # Tags for coloring
    tree_prod.tag_configure('out_stock', background='#ffcccc') # Light red
    tree_prod.tag_configure('low_stock', background='#fff4cc') # Light yellow


    # --- Tab 2: Orders ---
    tab_orders = ttk.Frame(notebook)
    notebook.add(tab_orders, text='Orders')

    # Title
    lbl_title_orders = ttk.Label(tab_orders, text="🛒 Customer Orders", font=('Helvetica', 14, 'bold'))
    lbl_title_orders.pack(pady=(10, 10))

    # Treeview Orders
    # Columns: Order ID, Customer, Items (Summary), Total, Status, Time
    tree_orders = ttk.Treeview(tab_orders, columns=('ID', 'Customer', 'Items', 'Total', 'Status', 'Time'), show='headings')
    tree_orders.heading('ID', text='Order ID')
    tree_orders.heading('Customer', text='Customer')
    tree_orders.heading('Items', text='Items Ordered')
    tree_orders.heading('Total', text='Total')
    tree_orders.heading('Status', text='Status')
    tree_orders.heading('Time', text='Time')

    tree_orders.column('ID', width=80)
    tree_orders.column('Customer', width=120)
    tree_orders.column('Items', width=350)
    tree_orders.column('Total', width=80)
    tree_orders.column('Status', width=100)
    tree_orders.column('Time', width=150)

    scrollbar_orders = ttk.Scrollbar(tab_orders, orient=tk.VERTICAL, command=tree_orders.yview)
    tree_orders.configure(yscroll=scrollbar_orders.set)
    tree_orders.pack(side=tk.LEFT, fill='both', expand=True)
    scrollbar_orders.pack(side=tk.RIGHT, fill='y')


    # --- Refresh Logic ---
    def refresh():
        # 1. Refresh Products
        for i in tree_prod.get_children(): tree_prod.delete(i)
        products = fetch_data("SELECT id, name, category, price, stock FROM products")
        for p in products:
            tags = ()
            if p['stock'] == 0: tags = ('out_stock',)
            elif p['stock'] < 5: tags = ('low_stock',)
            tree_prod.insert('', tk.END, values=(p['id'], p['name'], p['category'], f"₹{p['price']}", p['stock']), tags=tags)

        # 2. Refresh Orders
        for i in tree_orders.get_children(): tree_orders.delete(i)
        # Try to fetch items_summary if it exists, otherwise fallback
        try:
            orders = fetch_data("SELECT order_id, customer_name, items_summary, total_price, status, timestamp FROM orders ORDER BY timestamp DESC")
        except:
            # Fallback if column doesn't exist yet (though we added it)
            orders = fetch_data("SELECT order_id, customer_name, total_price, status, timestamp FROM orders ORDER BY timestamp DESC")
        
        for o in orders:
            items = o.get('items_summary', '')
            # If items_summary is empty/None (old records), we could try to fetch from order_items, but for now just show empty or "View Details"
            if not items:
                items = "(No summary)"
            
            tree_orders.insert('', tk.END, values=(
                o['order_id'], 
                o['customer_name'], 
                items, 
                f"₹{o['total_price']:.2f}", 
                o['status'], 
                o['timestamp'][:16].replace('T', ' ')
            ))

    btn_refresh = ttk.Button(root, text="🔄 Refresh Data", command=refresh)
    btn_refresh.pack(pady=10)

    # Initial Load
    refresh()

    root.mainloop()

if __name__ == "__main__":
    create_view()
