"""Social insurance / pension contributions (GOSI, GPSSA, GRSIA, PIFSS, SIO, SPF).

On every draft Salary Slip the employee share is written as a deduction row (one per
configured component) and the totals are stored on the slip for reporting.
"""

from gcc_hr_compliance.compliance.utils import category_matches


def contributory_wage(earnings: list[dict], components, full_month: bool) -> float:
	"""Sum of the wage-base components on a slip.

	`components` is a set of names, or a dict {name: monthly limit} where a limit of 0 means
	no limit (e.g. Qatar GRSIA counts housing only up to QAR 6,000). Additional Salary rows
	are ignored. Pure function.
	"""
	limits = components if isinstance(components, dict) else dict.fromkeys(components, 0)
	per_component = {}
	for row in earnings:
		name = row.get("salary_component")
		if name not in limits or row.get("additional_salary"):
			continue
		amount = row.get("default_amount") if full_month else row.get("amount")
		per_component[name] = per_component.get(name, 0.0) + float(amount or row.get("amount") or 0)
	return sum(min(v, float(limits[k])) if limits[k] else v for k, v in per_component.items())


def wage_by_category(doc, category: str, full_month: bool = True) -> float:
	"""Full-month earnings of a slip whose components have the given WPS Earning Category."""
	import frappe

	total = 0.0
	for row in doc.earnings:
		if row.additional_salary:
			continue
		if (frappe.get_cached_value("Salary Component", row.salary_component, "gcc_wps_category") or "") == category:
			total += float((row.default_amount if full_month else row.amount) or row.amount or 0)
	return total


def clamp(value: float, minimum: float | None, maximum: float | None) -> float:
	if maximum:
		value = min(value, float(maximum))
	if minimum and value > 0:
		value = max(value, float(minimum))
	return value


def _date(value):
	return str(value)[:10] if value else None


def rule_applies(
	rule: dict, category: str | None, on_date=None, insured_on=None, wage=0.0, service_years=None, nationality=None,
	dews_member=False,
) -> bool:
	"""Whether one contribution rule covers this employee for this period. Pure function.

	Empty conditions always pass. Dates are compared as ISO strings; *_to / *_before bounds
	are exclusive except to_date (the last effective day).
	"""
	if not category_matches(rule.get("applies_to"), category):
		return False
	if rule.get("free_zone_only") and not dews_member:
		return False
	if rule.get("nationality") and rule["nationality"] != nationality:
		return False
	on_date, insured_on = _date(on_date), _date(insured_on)
	if on_date and rule.get("from_date") and _date(rule["from_date"]) > on_date:
		return False
	if on_date and rule.get("to_date") and _date(rule["to_date"]) < on_date:
		return False
	if rule.get("insured_from") or rule.get("insured_before"):
		if not insured_on:
			return False  # law-version rules need the insured date; never apply both versions
		if rule.get("insured_from") and insured_on < _date(rule["insured_from"]):
			return False
		if rule.get("insured_before") and insured_on >= _date(rule["insured_before"]):
			return False
	if rule.get("wage_from") and wage < float(rule["wage_from"]):
		return False
	if rule.get("wage_to") and wage >= float(rule["wage_to"]):
		return False
	if service_years is not None:
		if rule.get("service_years_from") and service_years < float(rule["service_years_from"]):
			return False
		if rule.get("service_years_to") and service_years >= float(rule["service_years_to"]):
			return False
	return True


def compute_contributions(
	base: float,
	rules: list[dict],
	category: str | None,
	on_date=None,
	insured_on=None,
	service_years=None,
	min_base=None,
	max_base=None,
	nationality=None,
	basic_wage=None,
	dews_member=False,
) -> list[dict]:
	"""Applicable contributions for one employee. Pure function.

	`base` is the raw contributory wage. Each rule is evaluated on the wage clamped to the
	country limits (min_base / max_base) unless the rule sets its own limits. Rules marked
	basic_wage_only use `basic_wage` instead.
	"""
	country_base = clamp(base, min_base, max_base)
	out = []
	for rule in rules:
		if not rule_applies(rule, category, on_date, insured_on, country_base, service_years, nationality, dews_member):
			continue
		raw = float(basic_wage or 0) if rule.get("basic_wage_only") else base
		# DEWS is not a pension: the country's pension wage limits do not apply to it
		limits = (rule.get("min_base"), rule.get("max_base")) if rule.get("free_zone_only") else (rule.get("min_base") or min_base, rule.get("max_base") or max_base)
		rule_base = clamp(raw, *limits)
		ee = rule_base * float(rule.get("employee_rate") or 0) / 100
		er = rule_base * float(rule.get("employer_rate") or 0) / 100
		if ee or er:
			out.append(
				{
					"contribution": rule.get("contribution_name"),
					"salary_component": rule.get("salary_component"),
					"base": rule_base,
					"employee_amount": ee,
					"employer_amount": er,
				}
			)
	return out


# --------------------------------------------------------------------------- salary slip hook


def apply_social_insurance(doc, method=None):
	import frappe
	from frappe.utils import date_diff, flt

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company, get_employee_category

	if doc.docstatus != 0 or not frappe.db.get_single_value("GCC HR Settings", "enable_social_insurance"):
		return

	rule = get_country_rule_for_company(doc.company)
	if not rule or not rule.social_insurance_rules:
		return

	managed = {r.salary_component for r in rule.social_insurance_rules if r.salary_component}
	excluded = frappe.get_cached_value("Employee", doc.employee, "gcc_exclude_from_social_insurance")
	category = get_employee_category(doc.employee, doc.company)

	base = 0.0
	contributions = []
	if not excluded:
		components = {c.salary_component: c.max_amount for c in rule.social_insurance_base_components}
		raw = contributory_wage([r.as_dict() for r in doc.earnings], components, rule.si_base_on_full_month)
		emp = frappe.get_cached_value(
			"Employee",
			doc.employee,
			["gcc_social_insurance_start_date", "date_of_joining", "gcc_nationality", "gcc_dews_member"],
			as_dict=True,
		)
		service_years = (
			date_diff(doc.end_date, emp.date_of_joining) / 365.0 if emp.date_of_joining else None
		)
		base = clamp(raw, rule.si_min_base, rule.si_max_base)
		contributions = compute_contributions(
			raw,
			[r.as_dict() for r in rule.social_insurance_rules],
			category,
			on_date=doc.end_date,
			insured_on=emp.gcc_social_insurance_start_date or emp.date_of_joining,
			service_years=service_years,
			min_base=rule.si_min_base,
			max_base=rule.si_max_base,
			nationality=emp.gcc_nationality,
			basic_wage=wage_by_category(doc, "Basic"),
			dews_member=emp.gcc_dews_member,
		)

	per_component = {}
	for c in contributions:
		if c["salary_component"]:
			per_component[c["salary_component"]] = per_component.get(c["salary_component"], 0) + c["employee_amount"]

	_sync_deduction_rows(doc, managed, per_component)

	doc.gcc_si_scheme = rule.social_insurance_scheme
	doc.gcc_si_category = category
	doc.gcc_si_base = flt(base, doc.precision("gcc_si_base"))
	doc.gcc_si_employee_contribution = flt(
		sum(c["employee_amount"] for c in contributions), doc.precision("gcc_si_employee_contribution")
	)
	doc.gcc_si_employer_contribution = flt(
		sum(c["employer_amount"] for c in contributions), doc.precision("gcc_si_employer_contribution")
	)
	doc.gcc_si_breakdown = "\n".join(
		f"{c['contribution']}: employee {c['employee_amount']:.2f}, employer {c['employer_amount']:.2f}"
		for c in contributions
	)

	doc.set_net_pay()
	doc.compute_year_to_date()
	doc.compute_month_to_date()
	doc.compute_component_wise_year_to_date()


def _sync_deduction_rows(doc, managed: set[str], amounts: dict[str, float]):
	import frappe
	from frappe.utils import flt

	# drop stale rows for managed components that no longer apply
	doc.set(
		"deductions",
		[
			d
			for d in doc.deductions
			if d.salary_component not in managed or d.additional_salary or amounts.get(d.salary_component)
		],
	)

	for component, amount in amounts.items():
		row = next((d for d in doc.deductions if d.salary_component == component and not d.additional_salary), None)
		if not row:
			data = frappe.get_cached_value(
				"Salary Component",
				component,
				["salary_component_abbr", "do_not_include_in_total", "do_not_include_in_accounts", "is_tax_applicable"],
				as_dict=True,
			)
			row = doc.append(
				"deductions",
				{
					"salary_component": component,
					"abbr": data.salary_component_abbr,
					"do_not_include_in_total": data.do_not_include_in_total,
					"do_not_include_in_accounts": data.do_not_include_in_accounts,
					"is_tax_applicable": data.is_tax_applicable,
					"depends_on_payment_days": 0,
				},
			)
		row.amount = row.default_amount = flt(amount, row.precision("amount"))
		row.additional_amount = 0
	for idx, d in enumerate(doc.deductions, 1):
		d.idx = idx
