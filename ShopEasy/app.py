from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import mysql.connector
import time
import json
from datetime import datetime
 
app = Flask(__name__)
app.secret_key = "shopping_secret_key"
 
# ─────────────────────────────────────────────
# DATABASE CONNECTION
# ─────────────────────────────────────────────
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
       password="Madhuchandan@123",
        database="shopping_db"
    )
 
# ─────────────────────────────────────────────
# SQL PERFORMANCE ANALYZER
# ─────────────────────────────────────────────
def analyze_explain(explain_rows):
    suggestions = []
    for row in explain_rows:
        if row.get("type") == "ALL":
            suggestions.append("⚠️ Full table scan detected. Consider adding an index on the WHERE column.")
        if row.get("key") is None:
            suggestions.append("⚠️ No index is being used. Indexing frequently queried columns will speed up this query.")
        if "filesort" in str(row.get("Extra", "")).lower():
            suggestions.append("⚠️ Filesort detected. Consider adding an index on the ORDER BY column.")
        if "temporary" in str(row.get("Extra", "")).lower():
            suggestions.append("⚠️ Temporary table used. Optimize GROUP BY/DISTINCT with proper indexes.")
        rows_examined = row.get("rows", 0) or 0
        if isinstance(rows_examined, int) and rows_examined > 1000:
            suggestions.append(f"⚠️ Query examines {rows_examined} rows. Consider adding composite indexes.")
    if not suggestions:
        suggestions.append("✅ Query looks well-optimized!")
    return suggestions
 
def run_explain(cursor, query):
    try:
        cursor.execute("EXPLAIN " + query)
        return cursor.fetchall()
    except Exception:
        return []
 
# ─────────────────────────────────────────────
# AI RECOMMENDATION ENGINE
# ─────────────────────────────────────────────
def get_ai_recommendations(customer_id):
    """Simple collaborative filtering based on purchase history."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    # Get categories the customer has bought
    cursor.execute("""
        SELECT DISTINCT p.category, COUNT(*) as cnt
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE o.customer_id = %s
        GROUP BY p.category
        ORDER BY cnt DESC
        LIMIT 3
    """, (customer_id,))
    fav_categories = [r["category"] for r in cursor.fetchall()]
 
    recommendations = []
    if fav_categories:
        fmt = ",".join(["%s"] * len(fav_categories))
        cursor.execute(f"""
            SELECT p.product_id, p.name, p.price, p.category, p.stock_quantity,
                   COALESCE(AVG(r.rating), 0) as avg_rating,
                   COUNT(r.review_id) as review_count
            FROM products p
            LEFT JOIN reviews r ON p.product_id = r.product_id
            WHERE p.category IN ({fmt})
              AND p.product_id NOT IN (
                  SELECT oi.product_id FROM order_items oi
                  JOIN orders o ON oi.order_id = o.order_id
                  WHERE o.customer_id = %s
              )
              AND p.stock_quantity > 0
            GROUP BY p.product_id
            ORDER BY avg_rating DESC, review_count DESC
            LIMIT 6
        """, (*fav_categories, customer_id))
        recommendations = cursor.fetchall()
 
    cursor.close()
    conn.close()
    return recommendations
 
# ─────────────────────────────────────────────
# ROUTES — AUTH
# ─────────────────────────────────────────────
@app.route("/")
def home():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.*, COALESCE(AVG(r.rating),0) as avg_rating
        FROM products p
        LEFT JOIN reviews r ON p.product_id = r.product_id
        WHERE p.stock_quantity > 0
        GROUP BY p.product_id
        ORDER BY avg_rating DESC
        LIMIT 8
    """)
    featured = cursor.fetchall()
    cursor.execute("SELECT DISTINCT category FROM products")
    categories = [r["category"] for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return render_template("index.html", products=featured, categories=categories)
 
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form.get("phone","")
        address = request.form.get("address","")
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO customers(name,email,password,phone,address) VALUES(%s,%s,%s,%s,%s)",
                (name, email, password, phone, address)
            )
            conn.commit()
            return redirect(url_for("login"))
        except mysql.connector.IntegrityError:
            return render_template("register.html", error="Email already registered.")
        finally:
            cursor.close(); conn.close()
    return render_template("register.html")
 
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM customers WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()
        cursor.close(); conn.close()
        if user:
            session["customer_id"] = user["customer_id"]
            session["customer_name"] = user["name"]
            return redirect(url_for("home"))
        return render_template("login.html", error="Invalid credentials.")
    return render_template("login.html")
 
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))
 
# ─────────────────────────────────────────────
# ROUTES — PRODUCTS
# ─────────────────────────────────────────────
@app.route("/products")
def products():
    category = request.args.get("category","")
    search   = request.args.get("search","")
    sort     = request.args.get("sort","name")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT p.*, COALESCE(AVG(r.rating),0) as avg_rating
        FROM products p
        LEFT JOIN reviews r ON p.product_id = r.product_id
        WHERE p.stock_quantity > 0
    """
    params = []
    if category:
        query += " AND p.category = %s"; params.append(category)
    if search:
        query += " AND p.name LIKE %s"; params.append(f"%{search}%")
    query += " GROUP BY p.product_id"
    if sort == "price_asc":  query += " ORDER BY p.price ASC"
    elif sort == "price_desc": query += " ORDER BY p.price DESC"
    elif sort == "rating":   query += " ORDER BY avg_rating DESC"
    else:                    query += " ORDER BY p.name ASC"
 
    start = time.time()
    cursor.execute(query, params)
    items = cursor.fetchall()
    exec_time = round(time.time() - start, 4)
 
    explain_data = run_explain(cursor, query.replace("%s", "''") if not params else query % tuple(f"'{p}'" for p in params))
    suggestions = analyze_explain(explain_data)
 
    cursor.execute("SELECT DISTINCT category FROM products")
    categories = [r["category"] for r in cursor.fetchall()]
    cursor.close(); conn.close()
    return render_template("products.html", products=items, categories=categories,
                           selected_category=category, search=search, sort=sort,
                           exec_time=exec_time, suggestions=suggestions)
 
@app.route("/product/<int:pid>")
def product_detail(pid):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.*, COALESCE(AVG(r.rating),0) as avg_rating, COUNT(r.review_id) as review_count
        FROM products p LEFT JOIN reviews r ON p.product_id = r.product_id
        WHERE p.product_id = %s GROUP BY p.product_id
    """, (pid,))
    product = cursor.fetchone()
    cursor.execute("SELECT r.*, c.name as customer_name FROM reviews r JOIN customers c ON r.customer_id=c.customer_id WHERE r.product_id=%s ORDER BY r.created_at DESC", (pid,))
    reviews = cursor.fetchall()
    cursor.close(); conn.close()
    return render_template("product_detail.html", product=product, reviews=reviews)
 
# ─────────────────────────────────────────────
# ROUTES — CART
# ─────────────────────────────────────────────
@app.route("/cart")
def cart():
    cart_items = session.get("cart", {})
    if not cart_items:
        return render_template("cart.html", items=[], total=0)
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    ids = list(cart_items.keys())
    fmt = ",".join(["%s"]*len(ids))
    cursor.execute(f"SELECT * FROM products WHERE product_id IN ({fmt})", ids)
    products_in_cart = cursor.fetchall()
    cursor.close(); conn.close()
    items = []
    total = 0
    for p in products_in_cart:
        qty = cart_items[str(p["product_id"])]
        subtotal = p["price"] * qty
        total += subtotal
        items.append({**p, "quantity": qty, "subtotal": subtotal})
    return render_template("cart.html", items=items, total=round(total,2))
 
@app.route("/cart/add/<int:pid>", methods=["POST"])
def add_to_cart(pid):
    qty = int(request.form.get("quantity", 1))
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + qty
    session["cart"] = cart
    return redirect(url_for("cart"))
 
@app.route("/cart/remove/<int:pid>")
def remove_from_cart(pid):
    cart = session.get("cart", {})
    cart.pop(str(pid), None)
    session["cart"] = cart
    return redirect(url_for("cart"))
 
# ─────────────────────────────────────────────
# ROUTES — ORDERS
# ─────────────────────────────────────────────
@app.route("/checkout", methods=["GET","POST"])
def checkout():
    if "customer_id" not in session:
        return redirect(url_for("login"))
    cart_items = session.get("cart", {})
    if not cart_items:
        return redirect(url_for("cart"))
    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        total = 0
        product_details = {}
        ids = list(cart_items.keys())
        fmt = ",".join(["%s"]*len(ids))
        cursor.execute(f"SELECT * FROM products WHERE product_id IN ({fmt})", ids)
        for p in cursor.fetchall():
            product_details[str(p["product_id"])] = p
            total += p["price"] * cart_items[str(p["product_id"])]
        cursor2 = conn.cursor()
        cursor2.execute(
            "INSERT INTO orders(customer_id, total_amount, status, shipping_address) VALUES(%s,%s,%s,%s)",
            (session["customer_id"], round(total,2), "Pending", request.form.get("address",""))
        )
        order_id = cursor2.lastrowid
        for pid, qty in cart_items.items():
            p = product_details.get(pid)
            if p:
                cursor2.execute(
                    "INSERT INTO order_items(order_id,product_id,quantity,price) VALUES(%s,%s,%s,%s)",
                    (order_id, pid, qty, p["price"])
                )
                cursor2.execute("UPDATE products SET stock_quantity=stock_quantity-%s WHERE product_id=%s", (qty, pid))
        conn.commit()
        cursor.close(); cursor2.close(); conn.close()
        session["cart"] = {}
        return render_template("order_success.html", order_id=order_id)
    return render_template("checkout.html")
 
@app.route("/orders")
def orders():
    if "customer_id" not in session:
        return redirect(url_for("login"))
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT o.*, COUNT(oi.item_id) as item_count
        FROM orders o LEFT JOIN order_items oi ON o.order_id=oi.order_id
        WHERE o.customer_id=%s GROUP BY o.order_id ORDER BY o.order_date DESC
    """, (session["customer_id"],))
    user_orders = cursor.fetchall()
    cursor.close(); conn.close()
    return render_template("orders.html", orders=user_orders)
 
# ─────────────────────────────────────────────
# ROUTES — RECOMMENDATIONS
# ─────────────────────────────────────────────
@app.route("/recommendations")
def recommendations():
    if "customer_id" not in session:
        return redirect(url_for("login"))
    recs = get_ai_recommendations(session["customer_id"])
    return render_template("recommendations.html", products=recs)
 
# ─────────────────────────────────────────────
# ROUTES — ADMIN DASHBOARD
# ─────────────────────────────────────────────
@app.route("/admin")
def admin_dashboard():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as total FROM customers")
    total_customers = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) as total FROM orders")
    total_orders = cursor.fetchone()["total"]
    cursor.execute("SELECT COALESCE(SUM(total_amount),0) as revenue FROM orders WHERE status='Delivered'")
    revenue = cursor.fetchone()["revenue"]
    cursor.execute("SELECT COUNT(*) as total FROM products WHERE stock_quantity=0")
    out_of_stock = cursor.fetchone()["total"]
    cursor.execute("""
        SELECT p.name, SUM(oi.quantity) as total_sold
        FROM order_items oi JOIN products p ON oi.product_id=p.product_id
        GROUP BY p.product_id ORDER BY total_sold DESC LIMIT 5
    """)
    top_products = cursor.fetchall()
    cursor.execute("""
        SELECT DATE_FORMAT(order_date,'%Y-%m') as month, SUM(total_amount) as monthly_revenue
        FROM orders WHERE status='Delivered'
        GROUP BY month ORDER BY month DESC LIMIT 6
    """)
    monthly_data = cursor.fetchall()
    cursor.execute("""
        SELECT o.order_id, c.name, o.total_amount, o.status, o.order_date
        FROM orders o JOIN customers c ON o.customer_id=c.customer_id
        ORDER BY o.order_date DESC LIMIT 10
    """)
    recent_orders = cursor.fetchall()
    cursor.close(); conn.close()
    return render_template("admin_dashboard.html",
        total_customers=total_customers, total_orders=total_orders,
        revenue=revenue, out_of_stock=out_of_stock,
        top_products=top_products, monthly_data=json.dumps(monthly_data, default=str),
        recent_orders=recent_orders)
 
# ─────────────────────────────────────────────
# ROUTES — SQL PERFORMANCE ANALYZER
# ─────────────────────────────────────────────
@app.route("/analyzer", methods=["GET","POST"])
def analyzer():
    result = explain_data = suggestions = None
    if request.method == "POST":
        query = request.form["query"].strip()
        try:
            conn = get_connection()
            # Execute the actual query
            cursor1 = conn.cursor(dictionary=True)
            start = time.time()
            cursor1.execute(query)
            cursor1.fetchall()
            exec_time = round(time.time() - start, 4)
            cursor1.close()
            # Execute EXPLAIN separately
            cursor2 = conn.cursor(dictionary=True)
            cursor2.execute("EXPLAIN " + query)
            explain_data = cursor2.fetchall()
            cursor2.close()
            conn.close()
            suggestions = analyze_explain(explain_data)
            result = {"query": query, "time": exec_time}
        except Exception as e:
            result = {"query": query, "time": 0}
            explain_data = []
            suggestions = [f"Error: {str(e)}"]
    return render_template("analyzer.html", result=result, explain_data=explain_data, suggestions=suggestions)
 
# ─────────────────────────────────────────────
# ROUTES — REVIEWS
# ─────────────────────────────────────────────
@app.route("/review/<int:pid>", methods=["POST"])
def add_review(pid):
    if "customer_id" not in session:
        return redirect(url_for("login"))
    rating  = int(request.form["rating"])
    comment = request.form.get("comment","")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reviews(product_id,customer_id,rating,comment) VALUES(%s,%s,%s,%s)",
        (pid, session["customer_id"], rating, comment)
    )
    conn.commit()
    cursor.close(); conn.close()
    return redirect(url_for("product_detail", pid=pid))
 
if __name__ == "__main__":
    app.run(debug=True, port=5080)