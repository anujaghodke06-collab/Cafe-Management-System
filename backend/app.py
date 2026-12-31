
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from functools import wraps
from hmac import compare_digest

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session
)

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
load_dotenv(BASE_DIR / '.env')

from database.db import get_connection

# APPLICATION CONFIGURATION
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "frontend"),
    static_folder=str(BASE_DIR / "frontend"),
    static_url_path=""
)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

if not app.secret_key or not ADMIN_USERNAME or not ADMIN_PASSWORD:
    raise RuntimeError(
        "Set FLASK_SECRET_KEY, ADMIN_USERNAME and ADMIN_PASSWORD "
        "environment variables before starting the application."
    )


# ADMIN AUTHENTICATION DECORATOR
def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            if request.path.startswith("/admin/") and request.method != "GET":
                return jsonify({
                    "success": False,
                    "message": "Please log in as administrator."
                }), 401

            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return wrapper


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# CAFÃ‰ MENU
@app.route("/menu")
def menu():
    connection = get_connection()

    try:
        menu_items = connection.execute(
            "SELECT * FROM menu ORDER BY item_id"
        ).fetchall()

        return render_template("menu.html", menu_items=menu_items)

    finally:
        connection.close()


# CUSTOMER ORDER PLACEMENT
@app.route("/place-order", methods=["POST"])
def place_order():
    data = request.get_json(silent=True) or {}

    customer_name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    email = data.get("email", "").strip()
    items = data.get("items", [])

    if not customer_name or not phone:
        return jsonify({
            "success": False,
            "message": "Customer name and phone are required."
        }), 400

    if not isinstance(items, list) or not items:
        return jsonify({
            "success": False,
            "message": "Your cart is empty."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()
        order_items = []
        total_amount = 0

        for item in items:
            item_id = item.get("item_id")
            quantity = item.get("quantity")

            if (
                isinstance(item_id, bool)
                or not isinstance(item_id, int)
                or isinstance(quantity, bool)
                or not isinstance(quantity, int)
                or quantity <= 0
            ):
                raise ValueError("Invalid item or quantity.")

            menu_item = cursor.execute(
                "SELECT price FROM menu WHERE item_id = ?",
                (item_id,)
            ).fetchone()

            if menu_item is None:
                raise ValueError("A selected menu item was not found.")

            subtotal = menu_item["price"] * quantity
            total_amount += subtotal

            order_items.append((item_id, quantity, subtotal))

        cursor.execute("""
            INSERT INTO customers (customer_name, phone, email)
            VALUES (?, ?, ?)
        """, (customer_name, phone, email or None))

        customer_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO orders (customer_id, total_amount)
            VALUES (?, ?)
        """, (customer_id, total_amount))

        order_id = cursor.lastrowid

        for item_id, quantity, subtotal in order_items:
            cursor.execute("""
                INSERT INTO order_items
                (order_id, item_id, quantity, subtotal)
                VALUES (?, ?, ?, ?)
            """, (order_id, item_id, quantity, subtotal))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Your order has been placed successfully!",
            "order_id": order_id,
            "total_amount": total_amount
        })

    except ValueError as error:
        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        connection.rollback()
        app.logger.exception("Order placement failed")

        return jsonify({
            "success": False,
            "message": "Something went wrong. Please try again."
        }), 500

    finally:
        connection.close()


# ADMIN LOGIN PAGE
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        username_valid = compare_digest(
            username,
            ADMIN_USERNAME
        )

        password_valid = compare_digest(
            password,
            ADMIN_PASSWORD
        )

        if username_valid and password_valid:
            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = ADMIN_USERNAME

            return redirect(url_for("admin"))

        return """
        <script>
            alert("Invalid username or password. Please try again.");
            window.location.href = "/admin/login";
        </script>
        """

    return render_template("login.html")


# ADMIN LOGOUT
@app.route("/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


# ADMIN DASHBOARD
@app.route("/admin")
@admin_required
def admin():
    connection = get_connection()

    try:
        total_orders = connection.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        total_revenue = connection.execute(
            "SELECT COALESCE(SUM(total_amount), 0) FROM orders"
        ).fetchone()[0]

        total_customers = connection.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        daily_sales = connection.execute("""
            SELECT
                DATE(order_date) AS sale_date,
                COUNT(*) AS total_orders,
                SUM(total_amount) AS revenue
            FROM orders
            GROUP BY DATE(order_date)
            ORDER BY sale_date DESC
        """).fetchall()

        best_selling_items = connection.execute("""
            SELECT
                menu.item_name,
                SUM(order_items.quantity) AS quantity_sold,
                SUM(order_items.subtotal) AS total_sales
            FROM order_items
            JOIN menu
                ON order_items.item_id = menu.item_id
            GROUP BY menu.item_id, menu.item_name
            ORDER BY quantity_sold DESC
        """).fetchall()

        total_items_sold = connection.execute("""
            SELECT COALESCE(SUM(quantity), 0)
            FROM order_items
        """).fetchone()[0]

        orders = connection.execute("""
            SELECT
                orders.order_id,
                customers.customer_name,
                customers.phone,
                orders.total_amount,
                orders.order_status,
                orders.order_date
            FROM orders
            LEFT JOIN customers
                ON orders.customer_id = customers.customer_id
            ORDER BY orders.order_id DESC
        """).fetchall()

        return render_template(
            "admin.html",
            total_orders=total_orders,
            total_revenue=total_revenue,
            total_customers=total_customers,
            daily_sales=daily_sales,
            best_selling_items=best_selling_items,
            total_items_sold=total_items_sold,
            orders=orders
        )

    finally:
        connection.close()


# UPDATE ORDER STATUS
@app.route("/update-order-status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    allowed_statuses = [
        "Pending",
        "Preparing",
        "Ready",
        "Completed"
    ]

    if new_status not in allowed_statuses:
        return jsonify({
            "success": False,
            "message": "Invalid order status."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE orders
            SET order_status = ?
            WHERE order_id = ?
        """, (new_status, order_id))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Order not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Order status updated successfully!"
        })

    finally:
        connection.close()


# GET ALL MENU ITEMS
@app.route("/admin/menu-items", methods=["GET"])
@admin_required
def get_menu_items():
    connection = get_connection()

    try:
        items = connection.execute("""
            SELECT * FROM menu ORDER BY item_id
        """).fetchall()

        return jsonify({
            "success": True,
            "items": [dict(item) for item in items]
        })

    finally:
        connection.close()


# ADD NEW MENU ITEM
@app.route("/admin/add-menu-item", methods=["POST"])
@admin_required
def add_menu_item():
    data = request.get_json(silent=True) or {}

    item_name = data.get("item_name", "")
    category = data.get("category", "")
    price = data.get("price")

    if not isinstance(item_name, str) or not item_name.strip():
        return jsonify({
            "success": False,
            "message": "Enter a valid item name."
        }), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "success": False,
            "message": "Enter a valid category."
        }), 400

    try:
        price = float(price)

        if not 0 < price < 1000000:
            raise ValueError

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Enter a valid positive price."
        }), 400

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO menu (item_name, price, category)
            VALUES (?, ?, ?)
        """, (item_name.strip(), price, category.strip()))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Menu item added successfully!"
        }), 201

    finally:
        connection.close()


# EDIT EXISTING MENU ITEM
@app.route("/admin/update-menu-item/<int:item_id>", methods=["PUT"])
@admin_required
def update_menu_item(item_id):
    data = request.get_json(silent=True) or {}

    item_name = data.get("item_name", "")
    category = data.get("category", "")
    price = data.get("price")

    if not isinstance(item_name, str) or not item_name.strip():
        return jsonify({
            "success": False,
            "message": "Enter a valid item name."
        }), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "success": False,
            "message": "Enter a valid category."
        }), 400

    try:
        price = float(price)

        if not 0 < price < 1000000:
            raise ValueError

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Enter a valid positive price."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE menu
            SET item_name = ?, price = ?, category = ?
            WHERE item_id = ?
        """, (item_name.strip(), price, category.strip(), item_id))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Menu item not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Menu item updated successfully!"
        })

    finally:
        connection.close()


# DELETE MENU ITEM
@app.route("/admin/delete-menu-item/<int:item_id>", methods=["DELETE"])
@admin_required
def delete_menu_item(item_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        item = cursor.execute(
            "SELECT item_id FROM menu WHERE item_id = ?",
            (item_id,)
        ).fetchone()

        if item is None:
            return jsonify({
                "success": False,
                "message": "Menu item not found."
            }), 404

        previous_orders = cursor.execute("""
            SELECT COUNT(*)
            FROM order_items
            WHERE item_id = ?
        """, (item_id,)).fetchone()[0]

        if previous_orders > 0:
            return jsonify({
                "success": False,
                "message": (
                    "This item belongs to previous orders and cannot "
                    "be deleted. You can edit its name or price instead."
                )
            }), 400

        cursor.execute(
            "DELETE FROM menu WHERE item_id = ?",
            (item_id,)
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Menu item deleted successfully!"
        })

    finally:
        connection.close()


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=False)

