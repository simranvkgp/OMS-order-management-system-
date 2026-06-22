# 📚 OMS - Order Management System
**Streamlit + SQLite | Book Distributor & Publisher**

---

## 🚀 Quick Setup (5 Minutes)

### Step 1 — Install Python Libraries
```bash
pip install -r requirements.txt
```

### Step 2 — Run the App
```bash
streamlit run app.py
```

### Step 3 — Open in Browser
```
http://localhost:8501
```

Office LAN pe sab ko share karne ke liye:
```
http://YOUR_IP:8501
```
(apna IP: `ipconfig` ya `hostname -I` se dekho)

---

## 🔑 Default Login Credentials

| Role      | Username    | Password   |
|-----------|-------------|------------|
| Admin     | admin       | admin123   |
| Sales     | sales1      | sales123   |
| Warehouse | warehouse1  | wh123      |
| Accounts  | accounts1   | acc123     |

> ⚠️ Production use se pehle passwords zaroor change karein!

---

## 📋 Modules

| Module | Admin | Sales | Warehouse | Accounts |
|--------|-------|-------|-----------|----------|
| Dashboard | ✅ | ✅ | ✅ | ✅ |
| Orders | ✅ | ✅ | ✅ view | ✅ view |
| Customers | ✅ | ✅ | ❌ | ✅ |
| Products/Books | ✅ | ✅ view | ✅ view | ❌ |
| Stock/Inventory | ✅ | ❌ | ✅ | ❌ |
| Dispatch | ✅ | ❌ | ✅ | ❌ |
| Invoices | ✅ | ✅ | ❌ | ✅ |
| Reports | ✅ | ✅ | ❌ | ✅ |
| User Management | ✅ | ❌ | ❌ | ❌ |

---

## 📁 File Structure

```
oms/
├── app.py              # Main entry point
├── requirements.txt    # Dependencies
├── oms_data.db         # SQLite database (auto-created)
├── utils/
│   ├── database.py     # DB setup & queries
│   ├── auth.py         # Login & permissions
│   └── pdf_gen.py      # Invoice PDF generator
└── pages/
    ├── dashboard.py    # Live stats & charts
    ├── orders.py       # Order management
    ├── customers.py    # Customer directory
    ├── products.py     # Book catalog
    ├── stock.py        # Inventory management
    ├── dispatch.py     # Dispatch tracking
    ├── invoices.py     # Invoice management
    ├── reports.py      # Reports + Excel export
    └── users.py        # User management (Admin)
```

---

## 💡 Features

- ✅ **Multi-role Login** — Admin, Sales, Warehouse, Accounts
- ✅ **Dashboard** — Live charts, KPI cards, low stock alerts
- ✅ **Orders** — Create, view, update status, PDF invoice
- ✅ **Customers** — Full directory with GST, credit limits
- ✅ **Products** — Book catalog with categories, ISBN, MRP
- ✅ **Stock** — Live inventory, stock-in, transaction history
- ✅ **Dispatch** — Courier tracking, dispatch entries
- ✅ **Invoices** — Generate, track, PDF download
- ✅ **Reports** — Sales, orders, products, customers + Excel export
- ✅ **Users** — Add/edit users, roles, password reset

---

## 🔧 Data Backup

SQLite database ek single file hai: `oms_data.db`

Backup ke liye sirf yeh file copy karein:
```bash
cp oms_data.db backup_$(date +%Y%m%d).db
```

---

## 📞 Support

Koi bhi problem ho toh `oms_data.db` file delete karke fresh start kar sakte hain.
(⚠️ Isse saara data delete ho jaega!)
