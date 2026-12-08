// Copyright (c) 2026, Trustbit Software and contributors
// For license information, please see license.txt

frappe.ui.form.on("Vehicle Master", {
	setup(frm) {
		frm.set_query("transporter", () => ({ filters: { is_transporter: 1, disabled: 0 } }));
	},
});
