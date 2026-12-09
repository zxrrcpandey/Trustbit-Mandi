### Trustbit Mandi

Agricultural market (mandi) operations for ERPNext: grain purchase from farmers with mandi tax,
hamali and payment tracking; deals, deliveries and vehicle dispatch for sales; a simple mandi
stock entry linked to ERPNext stock; and the reports a mandi office works from.

Runs on **ERPNext v15 and v16**. The v16 port was done in August 2026; the same `main` branch
serves both.

### What it contains

- **Grain Purchase** (users often call it "Mandi Purchase"): weight, amount, hamali, mandi tax and
  nirashrit tax calculated from masters; payment status and balance. Amounts round half up
  (0.49 → 0, 0.50 → 1) on the form and on the server alike. Its list opens in **Report view**,
  with *From Date* and *To Date* boxes that filter on the Contract Date (both may be left empty,
  or one of them). An **Address** is required on a new purchase and on an ordinary edit; Confirm
  Payment and Reverse Payment still work on older purchases saved without one.
- **Masters:** Mandi Tax Type (with a Tax Category and one *Is Default* per category), Hamali Rate
  Master and History, Mandi Bank and Mandi Bank Master, Package Bag Master, Vehicle Master.
  A Vehicle Master truck may name its **Transporter** (an ERPNext Supplier with *Is Transporter*;
  a disabled or non-transporter supplier is refused) and keeps its driver's name, mobile and
  **Driving Licence No** (in capitals). Vehicle Dispatch shows the truck's transporter.
- **Tax Payment Record** and **PPS Entry**.
- **Sales side:** Deal, Deal Price List (and Area), Deal Delivery, Vehicle Dispatch with loading,
  payments and petrol coupon.
- **Mandi Stock Entry**, posting to ERPNext Stock Entry. A Deal Delivery or Mandi Stock Entry is
  submitted only when its ERPNext Stock Entry is: an item that is not a stock item, more than ERPNext
  holds, or a delivery with no item is refused with ERPNext's reason, and a cancel likewise. Another
  app may say which stock a row moves through the hook `mandi_stock_line` (a list of dotted paths to
  functions of item, pack weight in kg and quantity); by default the item itself, by the kg.
- **Reports:** Mandi Purchase Report, Mandi Payment Report, Mandi Tax Report, Mandi All In One
  Report, Deal Ledger, Deal Price List Ledger, Deal Delivery Report, Current Stock, Mandi Stock
  Ledger.
- **Dashboards** (v16): *Mandi Purchases* and *Mandi Payments and Tax* (see "Dashboards").
- **Desk:** the *Mandi* workspace, with launcher icon, desktop tiles and grouped sidebar on v16.
  From Frappe 16.51 the left menu is the `Sidebar` file `trustbit_mandi/sidebar/mandi/mandi.json`;
  the older `workspace_sidebar/mandi.json` is kept for earlier v16 releases.

### Installation

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/zxrrcpandey/Trustbit-Mandi.git --branch main
bench --site $SITE install-app trustbit_mandi
bench --site $SITE migrate
bench build --app trustbit_mandi
```

### After installing

- **Company.** The app never hard-codes a company. It uses Global Defaults › Default Company, or
  the only company if there is exactly one, and stops with a clear message otherwise.
- **Mandi Tax Type.** Create the tax types the site needs and tick **Is Default** on one per Tax
  Category (Mandi Tax, Nirashrit Tax). Grain Purchase fills its tax types from those defaults; no
  tax name or rate is built into the code.
- **Hamali Rate Master** and the bank masters, before the first Grain Purchase.

### Payment of a purchase

A Grain Purchase is **Pending** until accounts confirm that it has been paid.

- While it is Pending, Paid Amount shows the Net Amount as the figure prepared for payment and
  cannot be typed, and the whole Net Amount is outstanding.
- It becomes **Paid** only through the **Confirm Payment** button: the role `Mandi Accounts` or a
  System Manager, with a payment date and a payment mode, for the full Net Amount. Choosing Paid by
  hand is refused.
- A paid purchase keeps its rates and refuses any change of its Net Amount. A System Manager can
  **Reverse Payment** with a reason (Actions menu); the purchase is then Pending and can be
  corrected.
- **Cancelled** owes nothing. There is no Partial.
- The role `Mandi Accounts` is created empty at install. It reads purchases and confirms payments;
  it cannot edit a purchase.
- **Save & Print** prints at once when there is nothing to save, and after a save only if the save
  went through.

Two people confirming the same purchase at the same moment: only one goes through (tried with two
database connections, October 2026). Where MariaDB runs with `innodb_snapshot_isolation` on, the
second person sees the database's own message, "Record has changed since last read", not "already
confirmed".

```bash
bench --site $SITE execute trustbit_mandi.rehearsals.payment.run    # 50 cases, rolled back
bench --site $SITE execute trustbit_mandi.rehearsals.stock.run      # 11 cases, rolled back
```

The rehearsal does the thing the right way and then tries each wrong way. It does not run the
list's bulk update, which commits by itself and cannot be rolled back.

### Reports and totals

The Mandi Purchase Report and the Mandi Payment Report each end in **one** bold total row, added
by the report itself. Leave the Report's *Add Total Row* option switched off: Frappe's automatic
total would add the report's own total row to the rows above it and show a second, doubled line.

The Mandi Purchase Report also shows **Nos. (KG)** and **Total Bags** = Actual Bag + Nos. (KG) ÷
KG of Bag (60 when the purchase has none), rounded half up: 20 bags and 150 kg at 60 kg a bag are
22.5, shown as 23. The total row applies the same formula to the column totals and rounds once, so
it can differ from adding up the rounded rows.

### Dashboards

Two desk pages under *Dashboard* in the Mandi menu, for the last 7, 14 or 30 days:

| Page | Main figure | Ring | Also |
|---|---|---|---|
| `mandi-dashboard` Mandi Purchases | quintals bought, per day | paid, of what the purchases cost | purchases still to be paid with their amount; number of purchases and net amount; bought by grain; the purchases to pay, oldest first |
| `mandi-payments-dashboard` Mandi Payments and Tax | amount paid to farmers, per day | tax deposit used up by purchases | mandi tax and nirashrit tax charged; paid by payment mode; the latest payments |

The tax ring follows the Mandi Tax Report: every Tax Payment Record deposit against the tax of every
purchase, whatever the period chosen (the paid and balance figures kept on each purchase are running
figures and are not added up). Above 100 % means more tax is due than was deposited.

The pages open for System Manager, Stock Manager and Mandi Accounts, and every figure is read with
the login's own rights: without read on Grain Purchase a login is refused. The figures are in
`trustbit_mandi/dashboards.py`, the shared helpers in `trustbit_mandi/dash_kit.py`.

The pages are drawn by the Trustbit dashboard template (`trustbit.dashboard`), which the app
Trustbit Procure loads on the desk. On a site without that app a page says so in words and shows
nothing else; the rest of this app does not need it.

### More detail

`PROJECT_DOCUMENTATION.md` and `REQUIREMENTS.md` describe the app as first written in February
2026. Each starts with a list of what has changed since.

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/trustbit_mandi
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit
