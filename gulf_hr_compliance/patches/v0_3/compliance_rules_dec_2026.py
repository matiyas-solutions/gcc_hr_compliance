"""Load the section-3 compliance defaults into existing Gulf Country Rules: WPS deadlines,
minimum wages, nationalisation weights / targets, settlement deadlines, government fees,
Omani increments, SPF expatriate savings scheme, Bahrain sick-leave carry forward."""

import frappe

from gulf_hr_compliance.install import seed_document_types, update_country_rules
from gulf_hr_compliance.setup.country_rules import DOCUMENT_TYPES


def execute():
	update_country_rules()
	for country in {d[1] for d in DOCUMENT_TYPES if d[1]}:
		if frappe.db.exists("Gulf Country Rule", country):
			seed_document_types(country=country)
