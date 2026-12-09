"""What this app's dashboards share: the period, the frame every dashboard has, and small sums.

The dashboards are drawn by the Trustbit dashboard template (trustbit_procure:
public/js/ts_dashboard.js); what each part may hold is written at the top of that file.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, fmt_money, formatdate, getdate, nowdate

PERIODS = (7, 14, 30)
COUNT = {"type": "number", "precision": 0}


def span_of(days):
	"""The days a dashboard looks at, and the same number of days before them to compare with."""
	days = cint(days)
	if days not in PERIODS:
		days = 14
	today = getdate(nowdate())
	start = add_days(today, -(days - 1))
	return frappe._dict(
		days=days, today=today, start=start, dates=[add_days(start, n) for n in range(days)],
		now=[start, today], before=[add_days(start, -days), add_days(start, -1)],
		# the same two ranges for a date-and-time field
		now_time=[f"{start} 00:00:00", f"{today} 23:59:59"], before_time=[f"{add_days(start, -days)} 00:00:00", f"{add_days(start, -1)} 23:59:59"],
	)


def frame(which, pages, titles, span):
	"""Title, period buttons and the rail of the dashboards this person may open.
	pages: (which, the doctype it is made of, page name, icon)."""
	return {
		"title": titles[which],
		"subtitle": _("Last {0} days, up to {1}").format(span.days, formatdate(span.today)),
		"periods": [{"label": _("{0} days").format(n), "value": n, "active": n == span.days} for n in PERIODS],
		"rail": [
			{"label": titles[key], "icon": icon, "route": [page], "active": key == which}
			for key, doctype, page, icon in pages
			if frappe.has_permission(doctype, "read")
		],
	}


def refuse_without(doctype):
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("You do not have access to the documents this dashboard is made of ({0}).").format(_(doctype)), frappe.PermissionError)


def total(rows, field, precision=0, divide=1):
	return flt(sum(flt(row.get(field)) for row in rows) / divide, precision)


def num(value, precision=0):
	return fmt_money(flt(value, precision), precision=precision)


def money():
	return {"type": "currency", "precision": 0, "currency": frappe.defaults.get_global_default("currency")}


def money_text(value):
	return fmt_money(flt(value, 0), precision=0, currency=frappe.defaults.get_global_default("currency"))


def per_day(span, rows, date_field, field=None, divide=1):
	"""One figure for each day of the period: the number of rows, or the sum of a field."""
	days = dict.fromkeys(span.dates, 0.0)
	for row in rows:
		day = getdate(row.get(date_field)) if row.get(date_field) else None
		if day in days:
			days[day] += flt(row.get(field)) / divide if field else 1
	return [flt(days[day], 1) for day in span.dates]


def hero(label, value, before, span, rows, date_field, field, fmt, divide=1):
	series = per_day(span, rows, date_field, field, divide)
	return {
		"label": label, "value": value, "format": fmt, "note": change(value, before, span.days),
		"series": [{"label": formatdate(day, "d MMM"), "value": series[n]} for n, day in enumerate(span.dates)],
	}


def change(now, before, days, more_is_good=True):
	"""How this period compares with the same number of days before it, in words."""
	if not before:
		return {"text": _("Nothing in the {0} days before").format(days)}
	diff = (flt(now) - flt(before)) / flt(before) * 100
	if abs(diff) < 0.5:
		return {"text": _("Same as the {0} days before").format(days)}
	text = _("{0}% vs the {1} days before").format(("▲ " if diff > 0 else "▼ ") + str(cint(round(abs(diff)))), days)
	return {"text": text, "kind": "good" if (diff > 0) == more_is_good else "bad"}


def ranked(rows, name_field, value_field, other, most=5, precision=0, divide=1):
	"""The largest names by the sum of a field, with the rest as one last row."""
	sums = {}
	for row in rows:
		name = row.get(name_field) or _("Not named")
		sums[name] = sums.get(name, 0.0) + flt(row.get(value_field))
	order = sorted(((name, value) for name, value in sums.items() if flt(value, 3) > 0), key=lambda pair: -pair[1])
	out = [{"label": name, "value": flt(value / divide, precision)} for name, value in order[:most]]
	if len(order) > most:
		out.append({"label": other, "value": flt(sum(value for name, value in order[most:]) / divide, precision)})
	return out


def share(part, whole, caption, empty):
	"""The ring: a part of a whole in percent, or no figure when there is no whole."""
	return {"percent": flt(flt(part) / flt(whole) * 100, 0) if flt(whole) else None, "caption": caption if flt(whole) else empty}
