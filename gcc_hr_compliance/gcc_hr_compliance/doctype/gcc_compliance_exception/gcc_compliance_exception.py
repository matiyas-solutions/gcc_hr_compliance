# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GCCComplianceException(Document):
	def validate(self):
		if self.from_date > self.to_date:
			frappe.throw(_("From Date cannot be after To Date"))


def approved_exception(employee: str, check_type: str, on_date) -> str | None:
	"""Name of a submitted exception covering this employee, check and date, if any."""
	return frappe.db.get_value(
		"GCC Compliance Exception",
		{"employee": employee, "check_type": check_type, "docstatus": 1,
		 "from_date": ("<=", on_date), "to_date": (">=", on_date)},
	)
