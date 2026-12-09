// One of the Mandi dashboards (trustbit_mandi/dashboards.py has the figures of both). The page is drawn
// by the Trustbit dashboard template, which the app Trustbit Procure loads on every desk page, so every
// Trustbit dashboard has the same parts, colours and movement.

frappe.pages["mandi-payments-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Mandi Payments and Tax Dashboard"), single_column: true });
	if (!(window.trustbit && trustbit.dashboard)) {
		page.main.text(__("The dashboard template is not on this site: it comes with the app Trustbit Procure."));
		return;
	}
	trustbit.dashboard.page(wrapper, page, { method: "trustbit_mandi.trustbit_mandi.dashboards.get_data", args: { which: "payments" } });
};

frappe.pages["mandi-payments-dashboard"].on_page_show = function (wrapper) {
	// coming back to the page shows the figures of now, not those of the first visit
	wrapper.tsd_show && wrapper.tsd_show();
};
