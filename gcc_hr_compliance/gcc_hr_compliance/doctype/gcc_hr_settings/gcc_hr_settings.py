# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from gcc_hr_compliance import install


class GCCHRSettings(Document):
	@frappe.whitelist()
	def sync_countries(self):
		"""Create rules for GCC countries in use and delete the ones no Company uses."""
		frappe.only_for(("HR Manager", "System Manager"))
		added = [c for c in install.get_countries_in_use() if install.setup_country(c)]
		result = install.remove_unused_countries()
		result["added"] = added
		return result

	@frappe.whitelist()
	def apply_ramadan_hours(self):
		frappe.only_for(("HR Manager", "System Manager"))
		from gcc_hr_compliance.compliance.benefits import apply_ramadan_hours

		return apply_ramadan_hours(self)
