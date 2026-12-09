// Copyright (c) 2026, Trustbit Software and contributors
// For license information, please see license.txt

frappe.query_reports["Mandi Payment Report"] = {
	onload: function(report) {
		report.page.add_inner_button(__("Print PDF"), function() {
			print_report_pdf(report, "Mandi Payment Report");
		});
	},
	// The Total row added by the server (is_total_row) is shown in bold; its empty cells stay empty
	// instead of showing 0 or a zero amount.
	formatter: function(value, row, column, data, default_formatter) {
		if (data && data.is_total_row) {
			const raw = data[column.fieldname];
			if (raw === undefined || raw === null || raw === "") return "";
			return "<b>" + default_formatter(value, row, column, data) + "</b>";
		}
		return default_formatter(value, row, column, data);
	},
	"filters": [
		{
			"fieldname": "from_date",
			"label": __("Payment Date From"),
			"fieldtype": "Date",
			"default": frappe.datetime.add_months(frappe.datetime.get_today(), -1)
		},
		{
			"fieldname": "to_date",
			"label": __("Payment Date To"),
			"fieldtype": "Date",
			"default": frappe.datetime.get_today()
		},
		{
			"fieldname": "as_flag",
			"label": __("A/S"),
			"fieldtype": "Select",
			"options": "\nA\nS"
		},
		{
			"fieldname": "payment_status",
			"label": __("Payment Status"),
			"fieldtype": "Select",
			"options": "\nPaid\nPending"
		},
		{
			"fieldname": "payment_mode",
			"label": __("Payment Mode"),
			"fieldtype": "Select",
			"options": "\nCash\nCheque\nRTGS\nNEFT\nBank Transfer"
		},
		{
			"fieldname": "gsm",
			"label": __("GSM (Commodity)"),
			"fieldtype": "Data"
		}
	]
};

function print_report_pdf(report, title) {
	let filters = report.get_values();
	let filter_text = [];
	if (filters.from_date) filter_text.push("From: " + filters.from_date);
	if (filters.to_date) filter_text.push("To: " + filters.to_date);
	Object.keys(filters).forEach(function(k) {
		if (k !== "from_date" && k !== "to_date" && filters[k]) {
			filter_text.push(k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()) + ": " + filters[k]);
		}
	});

	let data_table = document.querySelector(".dt-scrollable") || document.querySelector(".datatable");
	if (!data_table) {
		frappe.msgprint(__("No report data to print. Please run the report first."));
		return;
	}
	let table_html = data_table.querySelector("table")
		? data_table.querySelector("table").outerHTML
		: data_table.innerHTML;

	let w = window.open();
	w.document.write('<html><head><title>' + title + '</title>');
	w.document.write('<style>');
	w.document.write('@page { size: A4 landscape; margin: 8mm; }');
	w.document.write('body { font-family: Arial, sans-serif; font-size: 11px; }');
	w.document.write('.header { text-align: center; margin-bottom: 10px; }');
	w.document.write('.header h2 { margin: 0; font-size: 16px; }');
	w.document.write('.header p { margin: 3px 0; font-size: 11px; color: #555; }');
	w.document.write('table { width: 100%; border-collapse: collapse; }');
	w.document.write('th, td { border: 1px solid #333; padding: 4px 6px; font-size: 10px; }');
	w.document.write('th { background: #e5e5e5; font-weight: bold; }');
	w.document.write('td { text-align: right; }');
	w.document.write('td:first-child, td:nth-child(2), td:nth-child(3) { text-align: left; }');
	w.document.write('.footer { margin-top: 10px; font-size: 9px; color: #888; text-align: right; }');
	w.document.write('</style></head><body>');
	w.document.write('<div class="header">');
	w.document.write('<h2>' + title + '</h2>');
	if (filter_text.length) w.document.write('<p>' + filter_text.join(" | ") + '</p>');
	w.document.write('</div>');
	w.document.write(table_html);
	w.document.write('<div class="footer">Printed on: ' + frappe.datetime.now_datetime() + '</div>');
	w.document.write('</body></html>');
	w.document.close();
	setTimeout(function() { w.print(); }, 500);
}
