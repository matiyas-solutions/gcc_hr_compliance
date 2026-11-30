# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

"""Emiratisation / Saudization / Qatarization / Kuwaitization / Bahrainization /
Omanization headcount ratios against the Gulf Country Rule target."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, today

from gulf_hr_compliance.compliance.utils import (
	EXPATRIATE,
	GCC_NATIONAL,
	NATIONAL,
	classify_nationality,
	get_company_country,
	get_country_rule,
)

GROUP_FIELDS = {"Company": "company", "Branch": "branch", "Department": "department"}


def nationalization_status(nationals, total, target, min_headcount, company_headcount) -> str:
	if min_headcount and company_headcount < min_headcount:
		return "Not Applicable"
	if not target:
		return "No Target Set"
	return "Compliant" if total and nationals * 100.0 / total >= target else "Below Target"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or today())
	group_field = GROUP_FIELDS.get(filters.group_by or "Company", "company")

	emp_filters = {"date_of_joining": ("<=", as_on)}
	if filters.company:
		emp_filters["company"] = filters.company
	employees = frappe.get_all(
		"Employee",
		filters=emp_filters,
		fields=["name", "company", "branch", "department", "gulf_nationality", "status", "relieving_date"],
	)
	employees = [
		e for e in employees
		if (e.status == "Active" and not e.relieving_date) or (e.relieving_date and getdate(e.relieving_date) > as_on)
	]

	company_headcount = {}
	for e in employees:
		company_headcount[e.company] = company_headcount.get(e.company, 0) + 1

	groups = {}
	for e in employees:
		country = get_company_country(e.company)
		key = (e.company, e.get(group_field) or _("Not Set"))
		g = groups.setdefault(
			key,
			{"company": e.company, "group": key[1], "country": country, "total": 0,
			 NATIONAL: 0, GCC_NATIONAL: 0, EXPATRIATE: 0, "unknown": 0},
		)
		g["total"] += 1
		cat = classify_nationality(e.gulf_nationality, country)
		g[cat or "unknown"] += 1

	data = []
	for g in groups.values():
		rule = get_country_rule(g["country"])
		counted = g[NATIONAL] + (g[GCC_NATIONAL] if rule and rule.count_gcc_as_nationals else 0)
		target = flt(rule.nationalization_target) if rule else 0
		data.append(
			{
				"company": g["company"],
				"group": g["group"],
				"country": g["country"],
				"programme": rule.nationalization_program if rule else None,
				"total": g["total"],
				"nationals": g[NATIONAL],
				"gcc_nationals": g[GCC_NATIONAL],
				"expatriates": g[EXPATRIATE],
				"unknown": g["unknown"],
				"ratio": flt(counted * 100.0 / g["total"], 2) if g["total"] else 0,
				"target": target,
				"gap": max(int(-(-target * g["total"] // 100)) - counted, 0) if target else 0,
				"status": nationalization_status(
					counted, g["total"], target,
					rule.nationalization_min_headcount if rule else 0,
					company_headcount.get(g["company"], 0),
				),
			}
		)
	data.sort(key=lambda r: (r["company"], r["group"]))
	return get_columns(filters.group_by or "Company"), data, None, get_chart(data)


def get_columns(group_by):
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		{"label": _(group_by), "fieldname": "group", "fieldtype": "Data", "width": 150},
		{"label": _("Country"), "fieldname": "country", "fieldtype": "Link", "options": "Country", "width": 130},
		{"label": _("Programme"), "fieldname": "programme", "fieldtype": "Data", "width": 150},
		{"label": _("Headcount"), "fieldname": "total", "fieldtype": "Int", "width": 90},
		{"label": _("Nationals"), "fieldname": "nationals", "fieldtype": "Int", "width": 90},
		{"label": _("GCC Nationals"), "fieldname": "gcc_nationals", "fieldtype": "Int", "width": 110},
		{"label": _("Expatriates"), "fieldname": "expatriates", "fieldtype": "Int", "width": 100},
		{"label": _("Nationality Not Set"), "fieldname": "unknown", "fieldtype": "Int", "width": 130},
		{"label": _("National %"), "fieldname": "ratio", "fieldtype": "Percent", "width": 100},
		{"label": _("Target %"), "fieldname": "target", "fieldtype": "Percent", "width": 90},
		{"label": _("Nationals Needed"), "fieldname": "gap", "fieldtype": "Int", "width": 120},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
	]


def get_chart(data):
	if not data:
		return None
	return {
		"data": {
			"labels": [f"{r['group']}" for r in data],
			"datasets": [
				{"name": _("National %"), "values": [r["ratio"] for r in data]},
				{"name": _("Target %"), "values": [r["target"] for r in data]},
			],
		},
		"type": "bar",
	}
