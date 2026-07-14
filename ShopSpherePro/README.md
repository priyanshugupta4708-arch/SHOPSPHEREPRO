# \U0001F6CD ShopSphere Pro

**Enterprise E-Commerce Management System** — a full desktop application built with **Python + CustomTkinter + SQLite**, following an **OOP / MVC / Modular** architecture.

ShopSphere Pro is a single, self-contained desktop program (not a web app) that combines a customer-facing storefront (browse, cart, checkout, orders, wishlist) with a full commercial back-office suite (dashboard analytics, product & inventory management, order fulfilment, customer CRM, reporting, and an admin control panel) — similar in spirit to an Amazon Seller Panel or Shopify Admin.

---

## \u2728 Highlights

- **Modern UI** — CustomTkinter-based sidebar navigation, animated stat cards, rounded product/order cards, toast notifications, dark/light/blue/green/red themes.
- **Real business logic** — PBKDF2 password hashing, account lockout, session timeout, GST/discount/coupon math, stock deduction on order placement, loyalty points & membership tiers, rule-based product recommendations & restock suggestions.
- **Real documents** — PDF invoices and PDF/CSV/Excel reports are generated for real with ReportLab and OpenPyXL (not placeholders).
- **Relational SQLite schema** — 20 tables with foreign keys, indexes and an auto-migration bootstrap (`database/schema.sql`), seeded with a working admin account, categories and sample coupons on first run.

---

## \U0001F9F1 Architecture

```
Model            → models/            Plain dataclasses mirroring each SQLite table
Controller       → controllers/       Business logic + persistence (talks to the database)
View             → views/             CustomTkinter screens & reusable components (presentation only)
Service          → services/          Cross-cutting concerns: security, sessions, PDF/CSV/Excel export
Utility          → utils/             Validators, formatters, theme manager
```

Views never talk to the database directly — they call into a Controller, which returns a Model (or a plain dict for aggregated/report data). This keeps the UI layer swappable and the business logic independently testable.

---

## \U0001F4C1 Folder Structure

```
ShopSpherePro/
├── app.py                     # Entry point (splash screen → login → main app)
├── config.py                  # Paths, constants, theme palettes
├── requirements.txt
├── README.md
│
├── database/
│   ├── db_manager.py           # Singleton SQLite connection, bootstrap, backup/restore
│   └── schema.sql              # Full relational schema (20 tables, FKs, indexes)
│
├── models/                     # User, Product, Order, OrderItem, Cart, Customer, Category, Coupon
├── controllers/                 # Auth, Product, Cart, Order, Customer, Inventory, Catalog,
│                                #   Dashboard, Report, Settings, User/Audit controllers
├── services/                    # Security (hashing), Session, Invoice PDF, Report PDF, CSV/Excel export
├── utils/                       # Validators, helpers (currency/date/SKU/barcode), theme manager
│
├── views/
│   ├── login_view.py / register_view.py / forgot_password_view.py
│   ├── main_window.py           # Sidebar + routed content shell (post-login)
│   ├── dashboard_view.py        # Stat cards, charts, recent orders, low stock
│   ├── products_view.py / product_form.py    # Admin product CRUD
│   ├── shop_view.py             # Customer storefront + quick view + recommendations
│   ├── cart_view.py / checkout_view.py
│   ├── orders_view.py           # Order history (customer) / order management (staff)
│   ├── inventory_view.py        # Stock movements, suppliers, restock suggestions
│   ├── customers_view.py        # Customer CRM
│   ├── reports_view.py          # Sales/Revenue/Profit/Inventory/Customer/Product reports
│   ├── admin_view.py            # Staff accounts, categories, coupons, audit logs
│   ├── settings_view.py         # Theme, currency, GST, backup/restore, change password
│   ├── wishlist_view.py
│   └── components/              # Sidebar, StatCard, Toast, DataTable, ProductCard, SplashView
│
├── assets/{icons,images}/       # Product images copied here when attached via the UI
├── exports/                      # CSV / Excel report exports land here
├── reports/                      # Generated PDF invoices & reports land here
└── logs/
```

---

## \U0001F680 Installation & Run

1. **Requires Python 3.10+** with Tk support (the standard python.org installer on Windows/macOS includes this; on Linux install `python3-tk` via your package manager first).

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python app.py
   ```

On first launch, ShopSphere Pro automatically creates `database/shopsphere.db`, applies the schema, and seeds:

- An **Admin** account → `admin@shopsphere.com` / `Admin@123`
- 8 default product categories
- 3 sample coupons (`WELCOME10`, `FLAT100`, `FESTIVE20`)

Create a **Customer** account from the Register screen to try the storefront, cart and checkout flow, or log in as Admin to explore the Dashboard, Product/Inventory management, Order management, Reports and Admin Panel.

---

## \U0001F510 Security Notes

- Passwords are hashed with **PBKDF2-HMAC-SHA256** (200,000 iterations) with a unique random salt per user — never stored in plain text.
- Accounts lock for 15 minutes after 5 failed login attempts.
- Sessions auto-expire after 30 minutes of inactivity.
- OTP verification and email delivery are **simulated** (no external email/SMS provider is wired up) — the OTP is shown on-screen for demo purposes, since this is an offline desktop app.

---

## \U0001F4CA Feature Coverage

| Module | What's included |
|---|---|
| **Auth** | Register, login, show/hide password, password-strength meter, remember me, forgot password via security question, simulated OTP, account lockout |
| **Dashboard** | Animated stat cards, real-time clock, sales trend line chart, category pie chart, recent orders, low-stock watchlist |
| **Products** | Full CRUD, multi-image attach, search/filter/sort, barcode & SKU auto-generation, featured/trending flags, low-stock/out-of-stock badges |
| **Shop** | Product grid, quick view, ratings, discount labels, wishlist, recently viewed, rule-based recommendations |
| **Cart & Checkout** | Quantity controls, save for later, coupon codes, GST + shipping calculation, multiple payment methods, PDF invoice generation |
| **Orders** | Order history/tracking, status timeline, cancellation with stock restoration, staff status management |
| **Inventory** | Manual stock in/out with audit trail, supplier management, rule-based restock suggestions |
| **Customers** | Searchable CRM with purchase stats, saved addresses, loyalty points & membership tiers |
| **Reports** | Sales / Revenue / Profit / Inventory / Customer / Product reports, CSV / Excel / PDF export |
| **Admin Panel** | Staff account management, category & coupon management, activity/audit log |
| **Settings** | 5 colour themes, currency, GST %, shipping charges, database backup/restore, change password |

---

## \U0001F6E0 Tech Stack

- **UI:** CustomTkinter 5.2
- **Database:** SQLite3 (Python standard library)
- **Charts:** Matplotlib (embedded via `FigureCanvasTkAgg`)
- **PDF generation:** ReportLab
- **Excel export:** OpenPyXL

---

## \U0001F52E Future Scope

- Real payment gateway integration (Razorpay/Stripe) in place of the simulated payment flow
- Real email/SMS delivery for OTP and order notifications
- Barcode/QR **image** rendering (currently barcode/SKU values are generated and stored as text)
- Multi-warehouse inventory allocation
- Role-based, granular permission editor beyond the four built-in roles

---

## \U0001F4C4 License

This project is provided as a portfolio/reference implementation. You are free to use, modify and extend it for learning or commercial purposes.
