# MeowMart

A desktop shop system for cat supplies. Customers browse products and place orders. One admin manages products, stock, customers, and orders. The program is written in Python with PyQt6 for the windows and SQLite for the data.

It was built for CS 26 (Software Development Fundamentals) to show three topics together: object-oriented programming, SQLite database programming, and a PyQt graphical interface.

## Features

**Customer**
- Sign up, sign in, edit the profile, and delete the account.
- Browse products by category, open a photo gallery, and add items to a cart.
- Change cart quantities, place an order, and review past orders.

**Admin**
- Add, edit, search, and delete products, with up to 8 photos each.
- See low stock and out of stock counts, and restock a product.
- Add, edit, and delete customers.
- Review all orders and set the status to Pending, Delivered, or Cancelled. Cancelling returns the stock.

**System**
- One main admin account. Sign up creates customers only.
- Live refresh: when two windows run on the same database, a change in one window shows in the other within about one second.
- Orders run as one database transaction, so stock never ends up wrong after an error.
- Animations for page changes, number counters, and hover effects. Set `ENABLED = False` in `ui/motion.py` to turn them off.

## Requirements

- Python 3 (developed and tested on Python 3.12)
- PyQt6 6.6 or newer
- No other package. SQLite comes with Python.

## Install and Run

1. Download the project: click the green **Code** button, then **Download ZIP**, and extract it.
2. Open a terminal inside the extracted `meowmart` folder. The folder must contain `main.py`.
3. Install the package:

```bash
pip install -r requirements.txt
```

4. Start the app:

```bash
python main.py
```

The first start creates the database file `meowmart.db` and fills it with sample products.

## Sample Accounts

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Customer | `meow` | `meow123` |

Change the admin password on the **Profile** tab after the first sign in.

To use the admin and the customer at the same time, open a second terminal and run `python main.py` again. Both windows share the same database.

## Import Data From the Old Flask Version

An earlier version of MeowMart was a Flask web app that kept data in `data.json`. To copy the accounts, products, photos, and carts into the new database:

```bash
python main.py --import-json data.json
```

Copy the old photos into the `uploads` folder so the product images show.

## Run the Tests

```bash
python test_app.py
```

The file holds 38 automated tests for the database rules, the order workflow, and the windows. The last lines read `OK` when every test passes.

## Project Structure

```text
meowmart/
  main.py             Starts the app and switches between login and main windows
  models.py           Domain classes: User, Customer, Employee, Product, Order, CartLine
  security.py         Password hashing
  database.py         SQLite connection, schema, constraints, and triggers
  repositories.py     One class per table group, each with its own SQL
  store.py            Connects the repositories, seeds sample data, imports old data
  theme.py            Colors and the Qt stylesheet
  test_app.py         Automated tests
  ui/
    base.py           Shared window, page, table, and stat card classes
    auth.py           Login window
    decor.py          Cat ear card and paw pattern for the login window
    dialogs.py        Sign up, customer, product, and gallery dialogs
    employee.py       Admin pages and window
    customer.py       Shop pages and window
    profile.py        Profile page
    motion.py         All animations
```

## How It Is Built

**Object-oriented design.** `Customer` and `Employee` inherit from `User`. `EmployeeWindow` and `CustomerWindow` inherit from `MainWindow`. Every page inherits from `Page`, and every form dialog inherits from `FormDialog`. A `Store` object connects the `Database` to the repository classes, and the windows talk only to the `Store`.

**SQLite.** Six tables with primary keys, foreign keys, `CHECK` and `UNIQUE` rules. All SQL uses `?` placeholders. Two triggers keep order rules inside the database: a cancelled order returns its stock, and a cancelled order never reopens.

**PyQt6.** Buttons, tables, forms, and dialogs connect to the logic through signals and slots. A business rule error becomes a message box, and a success becomes a status bar message.

## Known Limitations

- The admin starts with a known password and the program does not force a change.
- A one-character password is accepted.
- Prices use decimal numbers. A production system stores money as whole centavos.
- The program supports one admin and runs on one computer. SQLite on a shared network drive is not safe.
- There are no sales reports, receipts, or password reset.

## Screenshots

Add screenshots here after you run the app, for example:

```markdown
<img width="921" height="747" alt="image" src="https://github.com/user-attachments/assets/c2a7ecb1-5d10-40c2-b4fa-27aaa0dd7b50" />

```
