# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Hire a national or pay the shortfall penalty: for each company below its nationalisation
target, the monthly cost of hiring the nationals still needed (at the monthly cost entered)
against the estimated monthly penalty, from the Nationalization Ratio report."""

import frappe
from frappe import _
from frappe.utils import flt

from gcc_hr_compliance.gcc_hr_compliance.report.nationalization_ratio.nationalization_ratio import execute as ratio


def plan(row: dict, cost_per_national: float) -> dict:
	"""Pure function: the hire-or-pay figures for one Nationalization Ratio row."""
	gap, penalty = row["gap"], flt(row["penalty"])
	hire = gap * cost_per_national
	return {
		"company": row["company"],
		"programme": row["programme"],
		"needed": gap,
		"penalty": penalty,
		"hire_cost": hire,
		# a hire also counts towards the target for good, a penalty buys nothing
		"break_even": penalty / gap if gap else 0,
		"saving": penalty - hire,
		"advice": _("Hire") if hire < penalty else _("Compare with the penalty"),
		"currency": row["currency"],
	}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows = ratio({"company": filters.company, "as_on_date": filters.as_on_date, "group_by": "Company"})[1]
	data = [plan(r, flt(filters.cost_per_national)) for r in rows if r["gap"]]
	return get_columns(), data


def get_columns():
	money = {"fieldtype": "Currency", "options": "currency", "width": 140}
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		{"label": _("Programme"), "fieldname": "programme", "fieldtype": "Data", "width": 150},
		{"label": _("Nationals Needed"), "fieldname": "needed", "fieldtype": "Int", "width": 115},
		{"label": _("Est. Penalty / Month"), "fieldname": "penalty", **money},
		{"label": _("Cost of Hiring / Month"), "fieldname": "hire_cost", **money},
		{"label": _("Break-even Cost per National"), "fieldname": "break_even", **money},
		{"label": _("Saving if Hired"), "fieldname": "saving", **money},
		{"label": _("Advice"), "fieldname": "advice", "fieldtype": "Data", "width": 160},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
