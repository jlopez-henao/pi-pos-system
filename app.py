import csv
import io
import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, Response

app = Flask(__name__)
DB_NAME = "restaurant.db"
MANAGER_PASSWORD = "VivaVenezuela"

def init_db():
    """Sets up database tables and initial sample menu."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Menu table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    ''')

    # Orders table (Estructura original limpia con waiter_name añadido)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_number INTEGER NOT NULL,
            waiter_name TEXT,
            item_id INTEGER NOT NULL,
            notes TEXT,
            status TEXT DEFAULT 'Pending', -- Pending, Ready, Paid
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES menu (id)
        )
    ''')

    # Insert initial sample menu if empty
    cursor.execute("SELECT COUNT(*) FROM menu")
    if cursor.fetchone()[0] == 0:
        products = [
            {'id': 1, 'name': 'Pandebonos', 'category': 'Sides', 'price': 1.00},
            {'id': 2, 'name': 'Sopa', 'category': 'Sides', 'price': 8.00},
            {'id': 23, 'name': 'Media sopa', 'category': 'Sides', 'price': 4.00},
            {'id': 3, 'name': 'Bandeja paisa', 'category': 'Mains', 'price': 23.00},
            {'id': 4, 'name': 'Cochino frito', 'category': 'Mains', 'price': 12.00},
            {'id': 5, 'name': 'Parrilla para 2', 'category': 'Mains', 'price': 28.00},
            {'id': 6, 'name': 'Pollo a la plancha', 'category': 'Mains', 'price': 12.00},
            {'id': 7, 'name': 'Gordon blue pollo', 'category': 'Mains', 'price': 12.00},
            {'id': 8, 'name': 'Hamburguesa de pollo', 'category': 'Mains', 'price': 7.00},
            {'id': 9, 'name': 'Hamburguesa de carne', 'category': 'Mains', 'price': 7.00},
            {'id': 10, 'name': 'Buñuelos', 'category': 'Sides', 'price': 1.00},
            {'id': 11, 'name': 'Arepas de maiz', 'category': 'Sides', 'price': 3.00},
            {'id': 12, 'name': 'Racion de tocineta con tostones', 'category': 'Mains', 'price': 6.00},
            {'id': 13, 'name': 'Agua', 'category': 'Drinks', 'price': 1.00},
            {'id': 14, 'name': 'Jugos naturales', 'category': 'Drinks', 'price': 2.50},
            {'id': 15, 'name': 'Papelon', 'category': 'Drinks', 'price': 2.00},
            {'id': 16, 'name': 'Refrescos', 'category': 'Drinks', 'price': 2.00},
            {'id': 17, 'name': 'Refrescos pequeños', 'category': 'Drinks', 'price': 1.50},
            {'id': 18, 'name': 'Malta', 'category': 'Drinks', 'price': 1.00},
            {'id': 18, 'name': 'Cerveza', 'category': 'Drinks', 'price': 1.00},
            {'id': 19, 'name': 'Caroreña', 'category': 'Drinks', 'price': 2.50},
            {'id': 20, 'name': 'Tiramisu', 'category': 'Dessert', 'price': 3.00},
            {'id': 21, 'name': 'Quesillo', 'category': 'Dessert', 'price': 3.00},
            {'id': 22, 'name': 'Marquesa', 'category': 'Dessert', 'price': 3.00},
            {'id': 24, 'name': 'Extra de arroz', 'category': 'Extras', 'price': 1.00},
            {'id': 25, 'name': 'Extra de ensalada rallada', 'category': 'Extras', 'price': 2.00},
            {'id': 26, 'name': 'Extra de ensalada mixta', 'category': 'Extras', 'price': 2.00},
            {'id': 27, 'name': 'Extra de chorizo', 'category': 'Extras', 'price': 3.00},
            {'id': 28, 'name': 'Extra de aguacate', 'category': 'Extras', 'price': 1.00},
            {'id': 29, 'name': 'Extra de tajada', 'category': 'Extras', 'price': 1.00},
            {'id': 30, 'name': 'Extra de bollo', 'category': 'Extras', 'price': 1.50},
            {'id': 31, 'name': 'Extra de arepa', 'category': 'Extras', 'price': 1.00},
            {'id': 32, 'name': 'Extra de tostones con queso', 'category': 'Extras', 'price': 1.50},
            {'id': 33, 'name': 'Extra de queso', 'category': 'Extras', 'price': 1.50},
        ]
        cursor.executemany("INSERT INTO menu (name, category, price) VALUES (:name, :category, :price)", products)

    conn.commit()
    conn.close()

# Initialize DB on start
init_db()

# --- ROUTES ---
MAIN_SIDE_OPTIONS = ["Arroz", "Tostones", "Tajadas", "Ensalada mixta", "Ensalada rallada", "Racion de queso", "Sin contorno"]

@app.route('/')
def waiter_page():
    """Waitstaff order taking interface."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM menu")
    menu = cursor.fetchall()
    conn.close()
    return render_template('waiter.html', menu=menu, side_options=MAIN_SIDE_OPTIONS)

@app.route('/api/products')
def get_products():
    category = request.args.get('category')
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    if category and category != 'All':
        cursor.execute("SELECT id, name, category, price FROM menu WHERE category = ?", (category,))
    else:
        cursor.execute("SELECT id, name, category, price FROM menu")

    rows = cursor.fetchall()
    conn.close()

    # Convert database rows into dictionaries for JSON
    products_list = [{"id": r[0], "name": r[1], "category": r[2], "price": r[3]} for r in rows]
    return jsonify(products_list)

@app.route('/submit_order', methods=['POST'])
def submit_order():
    """API endpoint to receive order from waiter UI."""
    data = request.json
    table_num = data.get('table_number')
    items = data.get('items', [])
    
    if not table_num or not items:
        return jsonify({"success": False, "message": "Missing table or items"}), 400

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    for item in items:
        cursor.execute(
            "INSERT INTO orders (table_number, item_id, notes) VALUES (?, ?, ?)",
            (table_num, item['id'], item.get('notes', ''))
        )
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/cocina')
def kitchen_page():
    """Kitchen Display System UI."""
    return render_template('cocina.html')

@app.route('/api/kitchen_orders')
def get_kitchen_orders():
    """API endpoint for live kitchen orders."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT orders.id, orders.table_number, menu.name, orders.notes, orders.timestamp 
        FROM orders 
        JOIN menu ON orders.item_id = menu.id 
        WHERE orders.status = 'Pending'
        ORDER BY orders.timestamp ASC
    ''')
    rows = cursor.fetchall()
    conn.close()

    orders = []
    for r in rows:
        orders.append({
            "id": r[0], "table": r[1], "item": r[2], "notes": r[3], "time": r[4]
        })
    return jsonify(orders)

@app.route('/api/complete_order/<int:order_id>', methods=['POST'])
def complete_order(order_id):
    """Marks an item as Ready."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = 'Ready' WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# @app.route('/cuenta/<int:table_num>')
# def bill_page(table_num):
#     """Calculates unpaid total for a table."""
#     conn = sqlite3.connect(DB_NAME)
#     cursor = conn.cursor()
#     cursor.execute('''
#         SELECT menu.name, menu.price, orders.id 
#         FROM orders 
#         JOIN menu ON orders.item_id = menu.id 
#         WHERE orders.table_number = ? AND orders.status != 'Paid'
#     ''', (table_num,))
#     items = cursor.fetchall()

#     total = sum(i[1] for i in items)
#     conn.close()
#     return render_template('cuenta.html', table=table_num, items=items, total=total)

@app.route('/cuenta/<int:table_num>')
def bill_page(table_num):
    """Calculates unpaid total for a table, grouping identical items."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT menu.name, menu.price, COUNT(orders.id) AS qty, SUM(menu.price) AS line_total
        FROM orders 
        JOIN menu ON orders.item_id = menu.id 
        WHERE orders.table_number = ? AND orders.status != 'Paid'
        GROUP BY menu.name, menu.price
        ORDER BY MIN(orders.id) ASC
    ''', (table_num,))
    items = cursor.fetchall()

    total = sum(i[3] for i in items)
    conn.close()
    return render_template('cuenta.html', table=table_num, items=items, total=total)

@app.route('/pay_bill/<int:table>', methods=['POST'])
def pay_bill(table):
    """Actualiza las órdenes de la mesa a 'Paid' y asigna el mesero."""
    waiter_name = request.form.get('waiter_name')

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Actualizamos las órdenes pendientes de esta mesa colocándolas como 'Paid' y guardando el mesero
    cursor.execute(
        "UPDATE orders SET status = 'Paid', waiter_name = ? WHERE table_number = ? AND status != 'Paid'",
        (waiter_name, table)
    )
    conn.commit()
    conn.close()

    return redirect(url_for('waiter_page'))

@app.route('/gerente')
def manager_page():
    """Manager Dashboard showing total sales and paid orders history."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT SUM(menu.price)
        FROM orders
        JOIN menu ON orders.item_id = menu.id
        WHERE orders.status = 'Paid'
    ''')
    total_sales = cursor.fetchone()[0]
    total_sales = total_sales if total_sales is not None else 0.0

    cursor.execute('''
        SELECT orders.table_number, menu.name, menu.price, orders.timestamp
        FROM orders
        JOIN menu ON orders.item_id = menu.id
        WHERE orders.status = 'Paid'
        ORDER BY orders.timestamp DESC
    ''')
    paid_orders = cursor.fetchall()

    conn.close()
    return render_template(
        'gerente.html',
        total_sales=total_sales,
        paid_orders=paid_orders,
        msg=request.args.get('msg'),
        error=request.args.get('error')
    )

@app.route('/close_day', methods=['POST'])
def close_day():
    """Exports all paid sales to a CSV file, archives it on disk, and clears orders for the next day."""
    password = request.form.get('password', '')

    if password != MANAGER_PASSWORD:
        return redirect(url_for('manager_page', error='Contraseña incorrecta. No se cerró el día.'))

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Fetch paid orders details
    cursor.execute('''
        SELECT orders.table_number, menu.name, menu.price, COALESCE(orders.waiter_name, 'Sin asignar'), orders.notes, orders.timestamp
        FROM orders
        JOIN menu ON orders.item_id = menu.id
        WHERE orders.status = 'Paid'
        ORDER BY orders.timestamp ASC
    ''')
    paid_rows = cursor.fetchall()

    if not paid_rows:
        conn.close()
        return redirect(url_for('manager_page', error='No hay ventas pagadas para cerrar el día.'))

    total_sold = sum(row[2] for row in paid_rows)

    # Fetch sales breakdown by waiter
    cursor.execute('''
        SELECT COALESCE(orders.waiter_name, 'Sin asignar'), SUM(menu.price), COUNT(orders.id)
        FROM orders
        JOIN menu ON orders.item_id = menu.id
        WHERE orders.status = 'Paid'
        GROUP BY COALESCE(orders.waiter_name, 'Sin asignar')
    ''')
    waiter_rows = cursor.fetchall()

    # Build CSV in memory
    now_str = datetime.now().strftime('%Y-%m-%d_%H-%M')
    display_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    filename = f"cierre_ventas_{now_str}.csv"

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(['REPORTE DE CIERRE DIARIO - RANCHO LOS PITUFOS'])
    writer.writerow(['Fecha y Hora de Cierre', display_date])
    writer.writerow(['TOTAL VENDIDO', f"${total_sold:.2f}"])
    writer.writerow(['Total de Articulos Vendidos', len(paid_rows)])
    writer.writerow([])

    writer.writerow(['RESUMEN POR MESERO'])
    writer.writerow(['Mesero', 'Articulos', 'Total Vendido'])
    for w_name, w_total, w_count in waiter_rows:
        writer.writerow([w_name, w_count, f"${w_total:.2f}"])
    writer.writerow([])

    writer.writerow(['DETALLE DE ORDENES PAGADAS'])
    writer.writerow(['Mesa', 'Producto', 'Precio', 'Mesero', 'Notas / Contornos', 'Fecha y Hora'])
    for row in paid_rows:
        writer.writerow([row[0], row[1], f"${row[2]:.2f}", row[3], row[4] or '', row[5]])

    csv_content = output.getvalue()

    # Archive a copy on the EC2 server inside cierres_diarios/
    os.makedirs('cierres_diarios', exist_ok=True)
    with open(os.path.join('cierres_diarios', filename), 'w', encoding='utf-8-sig', newline='') as f:
        f.write(csv_content)

    # Clear orders table to prepare for the next business day
    cursor.execute("DELETE FROM orders")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name='orders'")
    conn.commit()
    conn.close()

    # Return CSV file download (with UTF-8 BOM so Excel opens Spanish accents cleanly)
    return Response(
        '\ufeff' + csv_content,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )

@app.route('/reset_sales', methods=['POST'])
def reset_sales():
    """Clears all recorded orders after verifying the manager password."""
    password = request.form.get('password', '')

    if password != MANAGER_PASSWORD:
        return redirect(url_for('manager_page', error='Contraseña incorrecta. No se borraron las ventas.'))

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM orders")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name='orders'")
    conn.commit()
    conn.close()

    return redirect(url_for('manager_page', msg='Todas las ventas han sido reiniciadas a $0.00.'))

@app.route('/reporte-mesoneros')
def reporte_meseros():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Calculamos el total de ventas por mesero sumando el precio de los items pagados por él
    cursor.execute('''
        SELECT orders.waiter_name, SUM(menu.price) as total_ventas, COUNT(orders.id) as total_ordenes 
        FROM orders 
        JOIN menu ON orders.item_id = menu.id
        WHERE orders.status = 'Paid' AND orders.waiter_name IS NOT NULL 
        GROUP BY orders.waiter_name
    ''')
    reporte = cursor.fetchall()
    conn.close()

    return render_template('reporte_meseros.html', reporte=reporte)

if __name__ == '__main__':
    # Borramos la base de datos vieja con errores para que se cree limpia con la estructura correcta
    import os
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)

    init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
