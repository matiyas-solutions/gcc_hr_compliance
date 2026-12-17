"""Oman pays unused leave on the gross wage: tick Value Leave on Gross Pay on the existing rule
(only this field, so other site changes to the rule are kept)."""

import frappe


def execute():
	if frappe.db.exists("GCC Country Rule", "Oman"):
		frappe.db.set_value("GCC Country Rule", "Oman", "leave_wage_gross", 1, update_modified=False)
