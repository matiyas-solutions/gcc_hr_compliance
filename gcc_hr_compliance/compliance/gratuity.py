"""End-of-service gratuity engine.

`calculate_gratuity` is pure and driven entirely by a rule dict, so every country's
law is data (GCC Country Rule) rather than code. The Frappe wrappers below build
that dict and fetch service / wage data from HRMS.
"""

from dataclasses import dataclass, field

RESIGNATION = "Resignation"
FORFEITED = "Dismissal - Gratuity Forfeited"


@dataclass
class GratuityResult:
	service_years: float
	daily_wage: float
	details: list = field(default_factory=list)
	gross: float = 0.0
	cap: float = 0.0
	factor: float = 1.0
	amount: float = 0.0
	note: str = ""


def _band(rows, years):
	"""First row whose [from_year, to_year) contains `years`; to_year 0 = open ended."""
	for r in sorted(rows, key=lambda r: float(r["from_year"])):
		lo, hi = float(r["from_year"]), float(r.get("to_year") or 0)
		if years >= lo and (not hi or years < hi):
			return r
	return None


DEWS_START = "2020-02-01"


def calculate_gratuity(
	service_days: float, monthly_wage: float, rule: dict, separation_reason: str, precision: int = 2
) -> GratuityResult:
	"""Compute gratuity for `service_days` of eligible service.

	rule keys: year_days, month_days_divisor, min_service_years, cap_months,
	slabs [{from_year, to_year, days_per_year}],
	resignation_factors [{from_year, to_year, fraction}]
	"""
	year_days = float(rule.get("year_days") or 365)
	divisor = float(rule.get("month_days_divisor") or 30)
	years = max(float(service_days), 0) / year_days
	daily = float(monthly_wage or 0) / divisor
	res = GratuityResult(service_years=round(years, 6), daily_wage=round(daily, precision))

	min_years = float(rule.get("min_service_years") or 0)
	if years < min_years:
		res.note = f"Service of {years:.2f} years is below the minimum of {min_years:g} years."
		res.factor = 0
		return res

	for slab in sorted(rule.get("slabs") or [], key=lambda r: float(r["from_year"])):
		lo, hi = float(slab["from_year"]), float(slab.get("to_year") or 0)
		upper = min(years, hi) if hi else years
		slab_years = max(upper - lo, 0)
		if not slab_years:
			continue
		days = slab_years * float(slab["days_per_year"])
		amount = round(days * daily, precision)
		res.details.append(
			{
				"description": f"{lo:g} - {hi:g} yrs" if hi else f"{lo:g}+ yrs",
				"years": round(slab_years, 4),
				"days_per_year": float(slab["days_per_year"]),
				"days": round(days, 2),
				"daily_wage": res.daily_wage,
				"amount": amount,
			}
		)
		res.gross += amount
	res.gross = round(res.gross, precision)

	capped = res.gross
	cap_months = float(rule.get("cap_months") or 0)
	if cap_months:
		res.cap = round(cap_months * float(monthly_wage or 0), precision)
		capped = min(res.gross, res.cap)

	notes = []
	if separation_reason == FORFEITED:
		res.factor = 0
		notes.append("Gratuity forfeited.")
	elif separation_reason == RESIGNATION and rule.get("resignation_factors"):
		band = _band(rule["resignation_factors"], years)
		res.factor = float(band["fraction"]) if band else 1.0
		notes.append(f"Resignation after {years:.2f} years: {res.factor:g} of entitlement.")
	if cap_months and res.gross > res.cap:
		notes.append(f"Capped at {cap_months:g} months' wage.")

	res.amount = round(capped * res.factor, precision)
	res.note = " ".join(notes)
	return res


# --------------------------------------------------------------------------- frappe wrappers


def rule_from_doc(rule_doc) -> dict:
	return {
		"year_days": rule_doc.year_days,
		"month_days_divisor": rule_doc.month_days_divisor,
		"min_service_years": rule_doc.min_service_years,
		"cap_months": rule_doc.cap_months,
		"slabs": [s.as_dict() for s in rule_doc.gratuity_slabs],
		"resignation_factors": [r.as_dict() for r in rule_doc.resignation_factors],
	}


def get_unpaid_leave_days(employee: str, from_date, to_date) -> float:
	"""Approved leave-without-pay days between two dates (inclusive)."""
	import frappe
	from frappe.utils import date_diff, flt, getdate

	from_date, to_date = getdate(from_date), getdate(to_date)
	rows = frappe.db.sql(
		"""
		select la.from_date, la.to_date, la.total_leave_days
		from `tabLeave Application` la
		join `tabLeave Type` lt on lt.name = la.leave_type
		where la.employee = %s and la.docstatus = 1 and la.status = 'Approved'
			and lt.is_lwp = 1 and la.to_date >= %s and la.from_date <= %s
		""",
		(employee, from_date, to_date),
		as_dict=True,
	)
	total = 0.0
	for r in rows:
		span = date_diff(r.to_date, r.from_date) + 1
		overlap = date_diff(min(r.to_date, to_date), max(r.from_date, from_date)) + 1
		total += flt(r.total_leave_days) * overlap / span if span else 0
	return round(total, 2)


def get_wage_from_last_slip(employee: str, components, on_or_before) -> tuple[float, str | None]:
	"""Full-month amount of `components` from the latest submitted slip on/before a date.

	`components` is a list of names or a dict {name: monthly limit (0 = none)}."""
	import frappe
	from frappe.utils import flt

	slip = frappe.db.get_value(
		"Salary Slip",
		{"employee": employee, "docstatus": 1, "start_date": ("<=", on_or_before)},
		"name",
		order_by="end_date desc",
	)
	if not slip or not components:
		return 0.0, slip
	rows = frappe.get_all(
		"Salary Detail",
		filters={
			"parent": slip,
			"parenttype": "Salary Slip",
			"parentfield": "earnings",
			"salary_component": ("in", list(components)),
		},
		fields=["salary_component", "default_amount", "amount", "additional_salary"],
	)
	from gcc_hr_compliance.compliance.social_insurance import contributory_wage

	wage = contributory_wage([dict(r) for r in rows], components if isinstance(components, dict) else set(components), True)
	return wage, slip


def compute_for_employee(
	employee: str,
	as_on,
	separation_reason: str = "Termination by Employer",
	rule_doc=None,
	monthly_wage: float | None = None,
	unpaid_leave_days: float | None = None,
) -> dict | None:
	"""Gratuity for an employee as on a date. Returns None if no country rule applies."""
	import frappe
	from frappe.utils import add_days, date_diff, getdate

	from gcc_hr_compliance.compliance.utils import category_matches, get_employee_category

	emp = frappe.get_cached_value(
		"Employee", employee, ["company", "date_of_joining", "gcc_gratuity_exempt", "gcc_dews_member"], as_dict=True
	)
	if not emp or not emp.date_of_joining:
		return None
	if rule_doc is None:
		from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

		rule_doc = get_country_rule_for_company(emp.company)
	if not rule_doc:
		return None

	category = get_employee_category(employee, emp.company)
	eligible = not emp.gcc_gratuity_exempt and category_matches(rule_doc.gratuity_applies_to, category)

	as_on = wage_date = getdate(as_on)
	# employer liability stops here; later service is funded elsewhere (e.g. Bahrain SIO from Mar 2024,
	# DIFC DEWS from 1 Feb 2020). shortcut: DIFC freezes the pre-DEWS gratuity on the Jan 2020 basic wage;
	# this uses the last wage, so compare the figure with the frozen amount
	cutoff = rule_doc.gratuity_service_until
	if emp.gcc_dews_member and (not cutoff or str(cutoff) > DEWS_START):
		cutoff = DEWS_START
	if cutoff and as_on >= getdate(cutoff):
		as_on = add_days(cutoff, -1)
	total_days = max(date_diff(as_on, emp.date_of_joining) + 1, 0)
	if unpaid_leave_days is None:
		unpaid_leave_days = (
			get_unpaid_leave_days(employee, emp.date_of_joining, as_on) if rule_doc.exclude_unpaid_leave else 0
		)
	eligible_days = max(total_days - (unpaid_leave_days or 0), 0)

	slip = None
	if monthly_wage is None:
		components = {c.salary_component: c.max_amount for c in rule_doc.gratuity_base_components}
		monthly_wage, slip = get_wage_from_last_slip(employee, components, wage_date)  # last wage, even when service is cut off

	result = calculate_gratuity(eligible_days, monthly_wage, rule_from_doc(rule_doc), separation_reason)
	if not eligible:
		result.amount, result.factor = 0, 0
		result.note = (
			f"Not covered: employee category is {category or 'unknown (nationality not set)'}, "
			f"rule applies to {rule_doc.gratuity_applies_to}."
		)
		if emp.gcc_gratuity_exempt:
			result.note = "Employee is marked as exempt from gratuity."
	return {
		"result": result,
		"total_service_days": total_days,
		"unpaid_leave_days": unpaid_leave_days,
		"eligible_service_days": eligible_days,
		"monthly_wage": monthly_wage,
		"salary_slip": slip,
		"country": rule_doc.name,
		"eligible": eligible,
	}
