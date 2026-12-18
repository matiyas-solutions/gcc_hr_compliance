# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Emiratisation / Saudization / Qatarization / Kuwaitization / Bahrainization /
Omanization ratios against the GCC Country Rule, with weighted counting, the next
target deadline, a penalty estimate and profession quotas (group by Designation)."""

import math

import frappe
from frappe import _
from frappe.utils import flt, getdate, today

from gcc_hr_compliance.compliance.utils import (
	EXPATRIATE,
	GCC_NATIONAL,
	NATIONAL,
	active_target,
	classify_nationality,
	get_company_country,
	get_country_rule,
	nationalisation_weight,
)

GROUP_FIELDS = {"Company": "company", "Branch": "branch", "Department": "department", "Designation": "designation"}


def nationalization_status(nationals, total, target, min_headcount, company_headcount) -> str:
	if min_headcount and company_headcount < min_headcount:
		return "Not Applicable"
	if not target:
		return "No Target Set"
	return "Compliant" if total and nationals * 100.0 / total >= target else "Below Target"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or today())
	group_by = filters.group_by or "Company"
	group_field = GROUP_FIELDS.get(group_by, "company")

	emp_filters = {"date_of_joining": ("<=", as_on)}
	if filters.company:
		emp_filters["company"] = filters.company
	fields = ["name", "company", "branch", "department", "designation", "gcc_nationality", "status",
			  "relieving_date", "gcc_contract_registered"]
	if frappe.get_meta("Employee").has_field("employment_type"):  # added by HRMS as a custom field in v16
		fields.append("employment_type")
	employees = frappe.get_all("Employee", filters=emp_filters, fields=fields)
	employees = [
		e for e in employees
		if (e.status == "Active" and not e.relieving_date) or (e.relieving_date and getdate(e.relieving_date) > as_on)
	]
	wages = latest_wages([e.name for e in employees], as_on)

	company_headcount = {}
	for e in employees:
		company_headcount[e.company] = company_headcount.get(e.company, 0) + 1

	groups = {}
	for e in employees:
		country = get_company_country(e.company)
		rule = get_country_rule(country)
		key = (e.company, e.get(group_field) or _("Not Set"))
		g = groups.setdefault(
			key,
			{"company": e.company, "group": key[1], "country": country, "rule": rule, "total": 0, "weighted": 0.0,
			 NATIONAL: 0, GCC_NATIONAL: 0, EXPATRIATE: 0, "unknown": 0},
		)
		g["total"] += 1
		cat = classify_nationality(e.gcc_nationality, country)
		g[cat or "unknown"] += 1
		counts = cat == NATIONAL or (cat == GCC_NATIONAL and rule and rule.count_gcc_as_nationals)
		if counts:
			g["weighted"] += employee_weight(e, rule, wages.get(e.name, {}), as_on) if rule else 1

	data = []
	for g in groups.values():
		rule = g["rule"]
		target_row = active_target([t.as_dict() for t in rule.nationalisation_targets], as_on) if rule else None
		target = flt(target_row["target_percent"]) if target_row else flt(rule.nationalization_target) if rule else 0
		penalty = flt(target_row.get("monthly_penalty")) if target_row else 0
		min_headcount = rule.nationalization_min_headcount if rule else 0

		if group_by == "Designation" and rule:
			quota = next((q for q in rule.profession_quotas if q.designation == g["group"]), None)
			if not quota:
				continue
			target, penalty, target_row = flt(quota.quota_percent), 0, None
			min_headcount = 0 if not quota.min_headcount else quota.min_headcount
			company_total = g["total"]
		else:
			company_total = company_headcount.get(g["company"], 0)

		needed = max(math.ceil(target * g["total"] / 100 - 1e-9) - g["weighted"], 0) if target else 0
		status = nationalization_status(g["weighted"], g["total"], target, min_headcount, company_total)
		data.append(
			{
				"company": g["company"],
				"group": g["group"],
				"country": g["country"],
				"programme": rule.nationalization_program if rule else None,
				"total": g["total"],
				"nationals": g[NATIONAL],
				"weighted": flt(g["weighted"], 2),
				"gcc_nationals": g[GCC_NATIONAL],
				"expatriates": g[EXPATRIATE],
				"unknown": g["unknown"],
				"ratio": flt(g["weighted"] * 100.0 / g["total"], 2) if g["total"] else 0,
				"target": target,
				"deadline": target_row["deadline"] if target_row else None,
				"gap": math.ceil(needed) if status == "Below Target" else 0,
				"penalty": flt(math.ceil(needed) * penalty) if status == "Below Target" else 0,
				"status": status,
				"currency": rule.currency if rule else None,
			}
		)
	data.sort(key=lambda r: (r["company"], str(r["group"])))
	return get_columns(group_by), data, None, get_chart(data)


def employee_weight(emp, rule, wage: dict, as_on) -> float:
	basis = wage.get("si") if rule.nationalisation_wage_basis == "Contributory Wage" else wage.get("gross")
	# no payroll yet (e.g. a new joiner): wage bands cannot be applied, count normally
	weights = [w.as_dict() for w in rule.nationalisation_weights] if basis else []
	return nationalisation_weight(
		flt(basis),
		weights,
		as_on,
		part_time="part" in (emp.get("employment_type") or "").lower(),
		part_time_weight=rule.part_time_weight or 1,
		registered=bool(emp.gcc_contract_registered),
		require_registered=bool(rule.count_only_registered_contracts),
	)


def latest_wages(employees: list[str], as_on) -> dict:
	"""{employee: {"gross": .., "si": ..}} from the latest submitted slip on/before as_on."""
	if not employees:
		return {}
	rows = frappe.db.sql(
		"""select ss.employee, ss.gross_pay, ss.gcc_si_base from `tabSalary Slip` ss
		join (select employee, max(end_date) as end_date from `tabSalary Slip`
			where docstatus = 1 and start_date <= %(as_on)s and employee in %(emps)s group by employee) last
		on last.employee = ss.employee and last.end_date = ss.end_date
		where ss.docstatus = 1""",
		{"as_on": as_on, "emps": tuple(employees)},
		as_dict=True,
	)
	return {r.employee: {"gross": r.gross_pay, "si": r.gcc_si_base} for r in rows}


def get_columns(group_by):
	group = [] if group_by == "Company" else [
		{"label": _(group_by), "fieldname": "group", "fieldtype": "Data", "width": 150}
	]
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		*group,
		{"label": _("Country"), "fieldname": "country", "fieldtype": "Link", "options": "Country", "width": 120},
		{"label": _("Programme"), "fieldname": "programme", "fieldtype": "Data", "width": 150},
		{"label": _("Headcount"), "fieldname": "total", "fieldtype": "Int", "width": 90},
		{"label": _("Nationals"), "fieldname": "nationals", "fieldtype": "Int", "width": 90},
		{"label": _("Nationals Counted"), "fieldname": "weighted", "fieldtype": "Float", "precision": 2, "width": 120},
		{"label": _("GCC Nationals"), "fieldname": "gcc_nationals", "fieldtype": "Int", "width": 100},
		{"label": _("Expatriates"), "fieldname": "expatriates", "fieldtype": "Int", "width": 100},
		{"label": _("Nationality Not Set"), "fieldname": "unknown", "fieldtype": "Int", "width": 120},
		{"label": _("National %"), "fieldname": "ratio", "fieldtype": "Percent", "width": 95},
		{"label": _("Target %"), "fieldname": "target", "fieldtype": "Percent", "width": 85},
		{"label": _("Deadline"), "fieldname": "deadline", "fieldtype": "Date", "width": 100},
		{"label": _("Nationals Needed"), "fieldname": "gap", "fieldtype": "Int", "width": 115},
		{"label": _("Est. Penalty / Month"), "fieldname": "penalty", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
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
