"""Oman (RD 53/2023) and Kuwait (Law 6/2010 Art. 55 and 73) pay unused leave on the gross
wage: tick Value Leave on Gross Pay on the existing rules (only this field, so other site
changes to the rules are kept)."""

import frappe


def execute():
	for country in ("Oman", "Kuwait"):
		if frappe.db.exists("GCC Country Rule", country):
			frappe.db.set_value("GCC Country Rule", country, "leave_wage_gross", 1, update_modified=False)
