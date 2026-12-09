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

// Print PDF: the table is built from the report's own columns and rows, not copied from the screen.
// Frappe 16 draws the grid with positioned <div>s, only the rows near the view, and its headings in a
// separate block, so a copy printed as one narrow column of overlapping text without headings.
// The rows come in the grid's order (its sort and quick filters apply); hidden columns are left out.
function print_report_pdf(report, title) {
	// With no rows Frappe draws no grid, and its print helpers need one.
	if (!report.datatable || !(report.data || []).length) {
		frappe.msgprint(__("No report data to print. Please run the report first."));
		return;
	}
	const columns = report.get_visible_columns();
	const rows = report.get_data_for_print();

	const plain = (html) => $("<div>").html(html == null ? "" : String(html)).text().trim();
	const esc = (text) => frappe.utils.escape_html(text);
	const numeric = ["Int", "Float", "Currency", "Percent"];
	const cls = (c) => (numeric.includes(c.fieldtype) ? "num" : ["Date", "Datetime"].includes(c.fieldtype) ? "nowrap" : "");

	// Filters as on the screen: the filter's own label and its value as shown.
	const filters = report.get_values() || {};
	const filter_text = Object.keys(filters)
		.filter((k) => !frappe.utils.is_empty(filters[k]))
		.map((k) => {
			const f = report.get_filter && report.get_filter(k);
			const df = f ? f.df : { fieldtype: "Data", label: k };
			return __(df.label) + ": " + plain(frappe.format(filters[k], df));
		});

	const head = columns
		.map((c) => `<th class="${cls(c)}">${esc(plain(c.label || c.name))}</th>`)
		.join("");

	const body = rows
		.map((row) => {
			const cells = columns.map((c) => {
				const raw = row[c.fieldname];
				let text = "";
				if (raw !== undefined && raw !== null && raw !== "") {
					text = plain(frappe.format(raw, c, { for_print: true, always_show_decimals: true }, row));
				}
				return { text, cls: cls(c) };
			});
			const is_total = row.is_total_row || cells.some((cell) => /^total$/i.test(cell.text));
			return `<tr class="${is_total ? "total" : ""}">` +
				cells.map((cell) => `<td class="${cell.cls}">${esc(cell.text)}</td>`).join("") +
				"</tr>";
		})
		.join("");

	const font = columns.length > 20 ? 7 : columns.length > 14 ? 8.5 : 10;
	const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(title)}</title><style>
		@page { size: A4 landscape; margin: 8mm; }
		body { font-family: Arial, sans-serif; font-size: ${font}px; margin: 0; }
		.header { text-align: center; margin-bottom: 8px; }
		.header h2 { margin: 0; font-size: 16px; }
		.header p { margin: 3px 0; font-size: 11px; color: #444; }
		table { width: 100%; border-collapse: collapse; }
		thead { display: table-header-group; }
		tr { page-break-inside: avoid; }
		th, td { border: 1px solid #333; padding: 3px 4px; text-align: left; vertical-align: top; }
		th { background: #e5e5e5; font-weight: bold; }
		.num { text-align: right; white-space: nowrap; }
		.nowrap { white-space: nowrap; }
		tr.total td { font-weight: bold; background: #f2f2f2; }
		.footer { margin-top: 8px; font-size: 9px; color: #888; text-align: right; }
		</style></head><body>
		<div class="header"><h2>${esc(title)}</h2>${filter_text.length ? `<p>${esc(filter_text.join(" | "))}</p>` : ""}</div>
		<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>
		<div class="footer">${esc(__("Printed on"))}: ${esc(frappe.datetime.str_to_user(frappe.datetime.now_datetime()))}</div>
		</body></html>`;

	const w = window.open();
	if (!w) {
		frappe.msgprint(__("The browser blocked the print window. Please allow pop-ups for this site."));
		return;
	}
	w.document.write(html);
	w.document.close();
	setTimeout(() => w.print(), 500);
}
