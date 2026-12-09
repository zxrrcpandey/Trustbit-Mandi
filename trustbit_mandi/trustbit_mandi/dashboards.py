"""The figures of the Mandi dashboards: Mandi Purchases, Mandi Payments and Tax.

Each is a page (trustbit_mandi/page/…) that asks get_data for its figures and draws them with the
Trustbit dashboard template, which the app Trustbit Procure loads on every desk page
(trustbit.dashboard.render); this file only says what each part holds. Every list is read through
frappe.get_list, so a person's figures are made of the purchases they may open and of nothing else.
"""

import frappe
from frappe import _
from frappe.utils import date_diff, flt, formatdate

from trustbit_mandi.trustbit_mandi import dash_kit as kit
from trustbit_mandi.trustbit_mandi.dash_kit import COUNT

PURCHASE = "Grain Purchase"
DEPOSIT = "Tax Payment Record"
QUINTAL = {"type": "number", "precision": 1, "unit": "qtl"}
PAGES = (
	("purchases", PURCHASE, "mandi-dashboard", "chart"),
	("payments", PURCHASE, "mandi-payments-dashboard", "money"),
)
FIELDS = [
	"name", "contract_date", "farmer_name", "gsm", "actual_weight", "net_amount", "payment_status", "pay_date", "payment_mode", "paid_amount",
	"total_tax", "mandi_tax", "nirashrit_tax",
]


@frappe.whitelist()
def get_data(which="purchases", days=14):
	builders = {"purchases": _purchases, "payments": _payments}
	if which not in builders:
		frappe.throw(_("There is no such dashboard."))
	kit.refuse_without(PURCHASE)
	span = kit.span_of(days)
	data = kit.frame(which, PAGES, {"purchases": _("Mandi Purchases Dashboard"), "payments": _("Mandi Payments and Tax Dashboard")}, span)
	data.update(builders[which](span))
	return data


def _bought(dates):
	return frappe.get_list(PURCHASE, filters={"payment_status": ["!=", "Cancelled"], "contract_date": ["between", dates]}, fields=FIELDS, limit_page_length=0)


def _pending(span):
	"""The purchases still to be paid, whatever their date: the single figure and its rows, oldest first."""
	rows = frappe.get_list(PURCHASE, filters={"payment_status": "Pending"}, fields=FIELDS, order_by="contract_date asc, name asc", limit_page_length=0)
	owed = kit.total(rows, "net_amount")
	stat = {
		"label": _("Purchases still to be paid"), "value": len(rows), "format": COUNT,
		"note": {"text": _("{0} to pay").format(kit.money_text(owed)), "kind": "bad"} if rows else {"text": _("Nothing to pay"), "kind": "good"},
	}
	return rows, stat


def _purchases(span):
	now, before = _bought(span.now), _bought(span.before)
	weight, weight_before = kit.total(now, "actual_weight", 1), kit.total(before, "actual_weight", 1)
	amount, amount_before = kit.total(now, "net_amount"), kit.total(before, "net_amount")
	paid = sum(flt(row.net_amount) for row in now if row.payment_status == "Paid")
	pending, stat = _pending(span)
	return {
		"hero": kit.hero(_("Bought in the last {0} days").format(span.days), weight, weight_before, span, now, "contract_date", "actual_weight", QUINTAL),
		"ring": {"label": _("Paid, of what these purchases cost"), **kit.share(paid, amount, _("{0} of {1}").format(kit.money_text(paid), kit.money_text(amount)), _("No purchase in these days"))},
		"stat": stat,
		"tiles": [
			{"label": _("Purchases"), "value": len(now), "format": COUNT, "note": kit.change(len(now), len(before), span.days), "spark": kit.per_day(span, now, "contract_date")},
			{"label": _("Net amount"), "value": amount, "format": kit.money(), "note": kit.change(amount, amount_before, span.days), "spark": kit.per_day(span, now, "contract_date", "net_amount")},
		],
		"bars": {"title": _("Bought by grain, quintal"), "format": QUINTAL, "rows": kit.ranked(now, "gsm", "actual_weight", _("Other grains"), precision=1), "empty": _("Nothing was bought in these days")},
		"table": {
			"title": _("Purchases to pay"), "link": {"label": _("View all purchases"), "route": ["List", PURCHASE]}, "empty": _("No purchase is waiting for payment."),
			"columns": [
				{"label": _("Purchase"), "key": "name"}, {"label": _("Contract Date"), "key": "date"}, {"label": _("Farmer"), "key": "farmer"},
				{"label": _("Quintal"), "key": "weight", "align": "right"}, {"label": _("Net Amount"), "key": "amount", "align": "right"}, {"label": _("Status"), "key": "status"},
			],
			"rows": [
				{
					"name": row.name, "date": formatdate(row.contract_date), "farmer": row.farmer_name, "weight": kit.num(row.actual_weight, 2), "amount": kit.money_text(row.net_amount),
					"status": {"text": _("Pending for {0} days").format(date_diff(span.today, row.contract_date)), "kind": "crit"} if row.contract_date and date_diff(span.today, row.contract_date) > 7 else {"text": _("Pending"), "kind": "warn"},
					"route": ["Form", PURCHASE, row.name],
				}
				for row in pending[:8]
			],
		},
	}


def _tax_tile(label, field, bought, bought_before, span):
	charged = kit.total(bought, field)
	return {"label": label, "value": charged, "format": kit.money(), "note": kit.change(charged, kit.total(bought_before, field), span.days, more_is_good=False), "spark": kit.per_day(span, bought, "contract_date", field)}


def _tax_deposit():
	"""The ring: how much of the tax deposited so far the purchases have used up, as the Mandi Tax
	Report works it out (every deposit and every purchase, whatever its date). Left out for a
	person who may not read the deposits."""
	if not frappe.has_permission(DEPOSIT, "read"):
		return {}
	deposited = kit.total(frappe.get_list(DEPOSIT, filters={"docstatus": ["<", 2]}, fields=["amount"], limit_page_length=0), "amount")
	charged = kit.total(frappe.get_list(PURCHASE, fields=["total_tax"], limit_page_length=0), "total_tax")
	left = deposited - charged
	caption = _("{0} of the deposit left").format(kit.money_text(left)) if left >= 0 else _("{0} more tax than was deposited").format(kit.money_text(-left))
	return {"ring": {"label": _("Tax deposit used up by purchases"), **kit.share(charged, deposited, caption, _("No tax deposit recorded"))}}


def _payments(span):
	paid_filter = {"payment_status": "Paid"}
	now = frappe.get_list(PURCHASE, filters={**paid_filter, "pay_date": ["between", span.now]}, fields=FIELDS, order_by="pay_date desc, name desc", limit_page_length=0)
	before = frappe.get_list(PURCHASE, filters={**paid_filter, "pay_date": ["between", span.before]}, fields=FIELDS, limit_page_length=0)
	paid, paid_before = kit.total(now, "paid_amount"), kit.total(before, "paid_amount")
	bought, bought_before = _bought(span.now), _bought(span.before)
	pending, stat = _pending(span)
	return {
		"hero": kit.hero(_("Paid to farmers in the last {0} days").format(span.days), paid, paid_before, span, now, "pay_date", "paid_amount", kit.money()),
		"stat": stat,
		"tiles": [
			_tax_tile(_("Mandi tax charged"), "mandi_tax", bought, bought_before, span),
			_tax_tile(_("Nirashrit tax charged"), "nirashrit_tax", bought, bought_before, span),
		],
		**_tax_deposit(),
		"bars": {"title": _("Paid by payment mode"), "format": kit.money(), "rows": kit.ranked([frappe._dict(mode=row.payment_mode or _("No mode given"), paid=row.paid_amount) for row in now], "mode", "paid", _("Other modes")), "empty": _("Nothing was paid in these days")},
		"table": {
			"title": _("Latest payments"), "link": {"label": _("View all purchases"), "route": ["List", PURCHASE]}, "empty": _("Nothing was paid in these days."),
			"columns": [
				{"label": _("Purchase"), "key": "name"}, {"label": _("Paid On"), "key": "date"}, {"label": _("Farmer"), "key": "farmer"},
				{"label": _("Mode"), "key": "mode"}, {"label": _("Paid Amount"), "key": "amount", "align": "right"}, {"label": _("Status"), "key": "status"},
			],
			"rows": [
				{"name": row.name, "date": formatdate(row.pay_date), "farmer": row.farmer_name, "mode": row.payment_mode, "amount": kit.money_text(row.paid_amount), "status": {"text": _("Paid"), "kind": "good"}, "route": ["Form", PURCHASE, row.name]}
				for row in now[:8]
			],
		},
	}
