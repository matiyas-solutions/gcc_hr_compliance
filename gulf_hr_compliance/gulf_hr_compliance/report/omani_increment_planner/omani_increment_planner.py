# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

"""Statutory annual increment plan (e.g. Oman Ministerial Decision 317/2025: Omanis get
2-5% of basic by performance rating). Uses the Gulf Country Rule increment table, the
latest submitted Appraisal score and the basic wage on the latest salary slip.
Nothing is changed: create the new Salary Structure Assignments from this list."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, month_diff, today

from gulf_hr_compliance.compliance.utils import category_matches, classify_nationality, get_company_country, get_country_rule


def increment_for_score(score: float | None, rules: list[dict]) -> dict | None:
	"""Highest band whose min_score <= score. Pure function."""
	if score is None:
		return None
	bands = sorted(rules, key=lambda r: float(r["min_score"]), reverse=True)
	return next((b for b in bands if float(score) >= float(b["min_score"])), None)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or today())
	emp_filters = {"status": "Active"}
	if filters.company:
		emp_filters["company"] = filters.company
	data = []
	for e in frappe.get_all(
		"Employee",
		filters=emp_filters,
		fields=["name", "employee_name", "company", "department", "gulf_nationality", "date_of_joining"],
		order_by="company, name",
	):
		rule = get_country_rule(get_company_country(e.company))
		if not rule or not rule.increment_rules:
			continue
		category = classify_nationality(e.gulf_nationality, rule.name)
		if not category_matches(rule.increment_applies_to, category):
			continue
		months = month_diff(as_on, e.date_of_joining) - 1
		appraisal = frappe.db.get_value(
			"Appraisal",
			{"employee": e.name, "docstatus": 1},
			["name", "final_score"],
			order_by="end_date desc",
			as_dict=True,
		)
		basic = latest_basic(e.name, as_on)
		band = increment_for_score(appraisal.final_score if appraisal else None, [r.as_dict() for r in rule.increment_rules])
		if months < (rule.increment_min_service_months or 0):
			note = _("Less than {0} months' service").format(rule.increment_min_service_months)
			band = None
		elif not appraisal:
			note = _("No submitted appraisal")
		else:
			note = ""
		pct = flt(band["increment_percent"]) if band else 0
		data.append(
			{
				"employee": e.name,
				"employee_name": e.employee_name,
				"company": e.company,
				"department": e.department,
				"service_months": months,
				"appraisal": appraisal.name if appraisal else None,
				"score": appraisal.final_score if appraisal else None,
				"rating": band["rating"] if band else None,
				"increment_percent": pct,
				"current_basic": basic,
				"increment": flt(basic * pct / 100, 3),
				"new_basic": flt(basic * (1 + pct / 100), 3),
				"currency": rule.currency,
				"note": note,
			}
		)
	return get_columns(), data


def latest_basic(employee: str, as_on) -> float:
	slip = frappe.db.get_value(
		"Salary Slip", {"employee": employee, "docstatus": 1, "start_date": ("<=", as_on)}, "name", order_by="end_date desc"
	)
	if not slip:
		return 0.0
	rows = frappe.get_all(
		"Salary Detail",
		filters={"parent": slip, "parentfield": "earnings", "additional_salary": ("is", "not set")},
		fields=["salary_component", "default_amount", "amount"],
	)
	return sum(
		flt(r.default_amount or r.amount)
		for r in rows
		if frappe.get_cached_value("Salary Component", r.salary_component, "gulf_wps_category") == "Basic"
	)


def get_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
		{"label": _("Service (Months)"), "fieldname": "service_months", "fieldtype": "Int", "width": 110},
		{"label": _("Appraisal"), "fieldname": "appraisal", "fieldtype": "Link", "options": "Appraisal", "width": 130},
		{"label": _("Score"), "fieldname": "score", "fieldtype": "Float", "precision": 2, "width": 70},
		{"label": _("Rating"), "fieldname": "rating", "fieldtype": "Data", "width": 100},
		{"label": _("Increment %"), "fieldname": "increment_percent", "fieldtype": "Percent", "width": 95},
		{"label": _("Current Basic"), "fieldname": "current_basic", "fieldtype": "Currency", "options": "currency", "width": 115},
		{"label": _("Increment"), "fieldname": "increment", "fieldtype": "Currency", "options": "currency", "width": 100},
		{"label": _("New Basic"), "fieldname": "new_basic", "fieldtype": "Currency", "options": "currency", "width": 110},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 180},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
