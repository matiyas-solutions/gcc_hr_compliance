# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

"""Monthly and annual cost of government fees per company (KSA expat levy, Bahrain LMRA
permit / healthcare / monthly fees, ...) from the Gulf Country Rule fee table."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, today

from gulf_hr_compliance.compliance.utils import category_matches, classify_nationality, get_company_country, get_country_rule


def fee_cost(fee: dict, counts: dict, on_date) -> tuple[int, float]:
	"""(employees charged, monthly cost) for one fee row. Pure function.

	counts: {"Nationals": n, "GCC Nationals": n, "Expatriates": n, None: n}
	"""
	on = str(on_date)[:10]
	if fee.get("from_date") and str(fee["from_date"])[:10] > on:
		return 0, 0.0
	if fee.get("to_date") and str(fee["to_date"])[:10] < on:
		return 0, 0.0
	charged = sum(n for cat, n in counts.items() if cat and category_matches(fee.get("applies_to"), cat))
	lo, hi = int(fee.get("headcount_from") or 0), int(fee.get("headcount_to") or 0)
	if charged < lo or (hi and charged > hi):
		return 0, 0.0
	amount = flt(fee.get("amount"))
	monthly = amount if fee.get("frequency") == "Monthly" else amount / 12
	return charged, monthly * charged


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or today())
	emp_filters = {"status": "Active"}
	if filters.company:
		emp_filters["company"] = filters.company
	counts = {}
	for e in frappe.get_all("Employee", filters=emp_filters, fields=["company", "gulf_nationality"]):
		cat = classify_nationality(e.gulf_nationality, get_company_country(e.company))
		counts.setdefault(e.company, {}).setdefault(cat, 0)
		counts[e.company][cat] += 1

	data = []
	for company, by_cat in sorted(counts.items()):
		rule = get_country_rule(get_company_country(company))
		if not rule:
			continue
		for fee in rule.government_fees:
			charged, monthly = fee_cost(fee.as_dict(), by_cat, as_on)
			if not charged:
				continue
			data.append(
				{
					"company": company,
					"fee": fee.fee_name,
					"applies_to": fee.applies_to,
					"employees": charged,
					"rate": fee.amount,
					"frequency": fee.frequency,
					"monthly": flt(monthly, 3),
					"annual": flt(monthly * 12, 3),
					"currency": rule.currency,
					"notes": fee.notes,
				}
			)
	return get_columns(), data


def get_columns():
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		{"label": _("Fee"), "fieldname": "fee", "fieldtype": "Data", "width": 200},
		{"label": _("Charged On"), "fieldname": "applies_to", "fieldtype": "Data", "width": 110},
		{"label": _("Employees"), "fieldname": "employees", "fieldtype": "Int", "width": 90},
		{"label": _("Rate"), "fieldname": "rate", "fieldtype": "Currency", "options": "currency", "width": 100},
		{"label": _("Frequency"), "fieldname": "frequency", "fieldtype": "Data", "width": 90},
		{"label": _("Monthly Cost"), "fieldname": "monthly", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Annual Cost"), "fieldname": "annual", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Notes"), "fieldname": "notes", "fieldtype": "Data", "width": 250},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
