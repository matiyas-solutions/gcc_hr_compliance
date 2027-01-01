"""Add the DIFC DEWS contribution rules to an existing UAE Country Rule (skipped if present)."""

import frappe

from gcc_hr_compliance.setup.country_rules import DEWS_RULES


def execute():
	if not frappe.db.exists("GCC Country Rule", "United Arab Emirates"):
		return
	rule = frappe.get_doc("GCC Country Rule", "United Arab Emirates")
	have = {r.contribution_name for r in rule.social_insurance_rules}
	new = [r for r in DEWS_RULES if r["contribution_name"] not in have]
	for r in new:
		rule.append("social_insurance_rules", r)
	if new:
		rule.save(ignore_permissions=True)
