# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from gulf_hr_compliance import install


class GulfHRSettings(Document):
	@frappe.whitelist()
	def sync_countries(self):
		"""Create rules for Gulf countries in use and delete the ones no Company uses."""
		frappe.only_for(("HR Manager", "System Manager"))
		added = [c for c in install.get_countries_in_use() if install.setup_country(c)]
		result = install.remove_unused_countries()
		result["added"] = added
		return result
