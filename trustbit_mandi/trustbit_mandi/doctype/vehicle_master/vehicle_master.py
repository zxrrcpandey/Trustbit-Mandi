# Copyright (c) 2026, Trustbit Software and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class VehicleMaster(Document):
	def validate(self):
		self.validate_transporter()
		self.driver_license = " ".join((self.driver_license or "").strip().upper().split()) or None

	def validate_transporter(self):
		"""The transporter is a Supplier with Is Transporter ticked, not disabled (checked when it is picked)."""
		if not self.transporter:
			self.transporter_name = None
			return
		before = None if self.is_new() else frappe.db.get_value(self.doctype, self.name, "transporter")
		row = frappe.db.get_value("Supplier", self.transporter, ["supplier_name", "is_transporter", "disabled"], as_dict=True)
		if row and before != self.transporter:
			if not row.is_transporter:
				frappe.throw(
					_("{0} is not a transporter. Tick Is Transporter on that supplier first, or pick a transporter.").format(frappe.bold(self.transporter)),
					title=_("Transporter"),
				)
			if row.disabled:
				frappe.throw(_("The transporter {0} is disabled.").format(frappe.bold(self.transporter)), title=_("Transporter"))
		self.transporter_name = (row.supplier_name if row else None) or self.transporter
