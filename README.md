**#Live Project**
https://cafe-management-system-o9pa.onrender.com?utm_source=chatgpt.com
# Café Dot Com – Café Management System

## About the Project
Café Dot Com is a web-based café management and online ordering system developed using Python, Flask, HTML, CSS, JavaScript and SQLite.

The application allows customers to explore the café menu, add items to their cart and place orders. Administrators can manage menu items, monitor customer orders and track sales.

## Technologies Used
- Python
- Flask
- HTML5
- CSS3
- JavaScript
- SQLite
- Git and GitHub

## Main Features

### Customer Module
- View available menu items.
- Add products to the cart.
- Increase or decrease item quantities.
- Remove items from the cart.
- Place customer orders.

### Admin Module
- View dashboard statistics.
- Add, edit and delete menu items.
- View customer orders.
- Update order status.
- View daily sales summary.
- View best-selling menu items.

## Project Structure
```text
Cafe-Mgmt/
├── backend/
│   └── app.py
├── database/
│   └── db.py
├── frontend/
│   ├── index.html
│   ├── menu.html
│   ├── admin.html
│   ├── script.js
│   └── style.css
├── .gitignore
├── requirements.txt
└── README.md
```

## How to Run the Project

1. Clone or download the repository.
2. Open the project folder in VS Code.
3. Create and activate a virtual environment.
4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Initialize the database:

```bash
python database/db.py
```

6. Start the Flask application:

```bash
python backend/app.py
```

7. Open the application in your browser:

```text
http://127.0.0.1:5000/
```

Admin Dashboard:

```text
http://127.0.0.1:5000/admin
```

## Project Status
Core customer ordering, menu management and sales dashboard features have been implemented and tested.

## Developer
Developed as a Python and Flask-based café management project.
