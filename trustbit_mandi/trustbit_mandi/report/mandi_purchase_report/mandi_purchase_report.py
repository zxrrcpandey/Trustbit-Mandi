# Copyright (c) 2026, Trustbit Software and contributors
# For license information, please see license.txt

from decimal import ROUND_HALF_UP, Decimal

import frappe
from frappe import _
from frappe.utils import flt

DEFAULT_KG_OF_BAG = 60


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"fieldname": "sno", "label": _("S.No."), "fieldtype": "Int", "width": 50},
		{"fieldname": "farmer_name", "label": _("Farmer Name"), "fieldtype": "Data", "width": 150},
		{"fieldname": "address", "label": _("Address"), "fieldtype": "Data", "width": 120},
		{"fieldname": "phone_number", "label": _("Phone"), "fieldtype": "Data", "width": 100},
		{"fieldname": "contract_date", "label": _("Contract Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "contract_number", "label": _("Contract No."), "fieldtype": "Data", "width": 120},
		{"fieldname": "as_flag", "label": _("A/S"), "fieldtype": "Data", "width": 50},
		{"fieldname": "expected_bag", "label": _("Exp. Bag"), "fieldtype": "Int", "width": 70},
		{"fieldname": "transaction_no", "label": _("Transaction No."), "fieldtype": "Data", "width": 140},
		{"fieldname": "actual_bag", "label": _("Actual Bag"), "fieldtype": "Float", "width": 80},
		{"fieldname": "nos_kg", "label": _("Nos. (KG)"), "fieldtype": "Float", "width": 80},
		{"fieldname": "total_bags", "label": _("Total Bags"), "fieldtype": "Int", "width": 85},
		{"fieldname": "actual_weight", "label": _("Actual Weight"), "fieldtype": "Float", "width": 100},
		{"fieldname": "auction_rate", "label": _("Rate"), "fieldtype": "Currency", "width": 80},
		{"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency", "width": 120}
	]


def get_data(filters):
	from_date = filters.get("from_date")
	to_date = filters.get("to_date")
	farmer_name = filters.get("farmer_name")

	conditions = ["docstatus < 2", "contract_date >= %s", "contract_date <= %s"]
	values = [from_date, to_date]

	as_flag = filters.get("as_flag")
	if as_flag:
		conditions.append("as_flag = %s")
		values.append(as_flag)

	if farmer_name:
		conditions.append("farmer_name LIKE %s")
		values.append("%" + farmer_name + "%")

	sql = """
		SELECT
			farmer_name,
			address,
			phone_number,
			contract_date,
			contract_number,
			as_flag,
			expected_bag,
			transaction_no,
			actual_bag,
			nos_kg,
			kg_of_bag,
			actual_weight,
			auction_rate,
			amount
		FROM `tabGrain Purchase`
		WHERE {conditions}
		ORDER BY contract_date DESC, farmer_name ASC
	""".format(conditions=" AND ".join(conditions))

	rows = frappe.db.sql(sql, values, as_dict=True)

	# Add serial numbers and Total Bags
	sno = 0
	for row in rows:
		sno += 1
		row["sno"] = sno
		row["total_bags"] = round_half_up(exact_bags(row))

	# Add total row
	if rows:
		total_exp = sum([(r.get("expected_bag") or 0) for r in rows])
		total_bag = sum([(r.get("actual_bag") or 0) for r in rows])
		total_nos = sum([(r.get("nos_kg") or 0) for r in rows])
		# The same formula on the totals: all bags plus all loose KG turned into bags, rounded once.
		# It can differ by a bag or two from adding up the rounded rows above, on purpose.
		total_bags = round_half_up(sum(exact_bags(r) for r in rows))
		total_wt = sum([(r.get("actual_weight") or 0) for r in rows])
		total_amt = sum([(r.get("amount") or 0) for r in rows])

		# The only total: the report's built-in "Add Total Row" is off, because it added this row to
		# the rows above and showed a second, doubled total. S.No. and Rate are left empty; the
		# report's formatter (mandi_purchase_report.js) shows the row in bold.
		rows.append({
			"farmer_name": _("TOTAL"),
			"expected_bag": total_exp,
			"actual_bag": total_bag,
			"nos_kg": total_nos,
			"total_bags": total_bags,
			"actual_weight": total_wt,
			"amount": total_amt,
			"is_total_row": 1,
		})

	return rows


def exact_bags(row):
	"""Actual Bag + Nos. (KG) / KG of Bag, unrounded. The purchase's own KG of Bag (60 when empty),
	the same bag size its Actual Weight is worked out with."""
	kg_of_bag = Decimal(str(flt(row.get("kg_of_bag")) or DEFAULT_KG_OF_BAG))
	return Decimal(str(flt(row.get("actual_bag")))) + Decimal(str(flt(row.get("nos_kg")))) / kg_of_bag


def round_half_up(value):
	"""22.5 -> 23. Python's round() would give 22 (it rounds a half to the even number)."""
	return int(Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP))
