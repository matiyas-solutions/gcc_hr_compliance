"""Load the disciplinary time limits and fine cap into existing GCC Country Rules (only these
fields, so other site changes are kept)."""

import frappe

from gcc_hr_compliance.setup.country_rules import DISCIPLINE


def execute():
	for country, values in DISCIPLINE.items():
		if frappe.db.exists("GCC Country Rule", country):
			frappe.db.set_value("GCC Country Rule", country, values, update_modified=False)
