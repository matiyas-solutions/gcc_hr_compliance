"""Social insurance / pension contributions (GOSI, GPSSA, GRSIA, PIFSS, SIO, SPF).

On every draft Salary Slip the employee share is written as a deduction row (one per
configured component) and the totals are stored on the slip for reporting.
"""

from gulf_hr_compliance.compliance.utils import category_matches


def contributory_wage(earnings: list[dict], components: set[str], full_month: bool) -> float:
	total = 0.0
	for row in earnings:
		if row.get("salary_component") not in components or row.get("additional_salary"):
			continue
		amount = row.get("default_amount") if full_month else row.get("amount")
		total += float(amount or row.get("amount") or 0)
	return total


def clamp(value: float, minimum: float | None, maximum: float | None) -> float:
	if maximum:
		value = min(value, float(maximum))
	if minimum and value > 0:
		value = max(value, float(minimum))
	return value


def compute_contributions(base: float, rules: list[dict], category: str | None, on_date=None) -> list[dict]:
	"""Applicable contributions for one employee. Pure function.

	on_date is compared with each rule's from_date / to_date (date objects or ISO strings).
	"""
	out = []
	for rule in rules:
		if not category_matches(rule.get("applies_to"), category):
			continue
		if on_date and rule.get("from_date") and str(rule["from_date"]) > str(on_date):
			continue
		if on_date and rule.get("to_date") and str(rule["to_date"]) < str(on_date):
			continue
		ee = base * float(rule.get("employee_rate") or 0) / 100
		er = base * float(rule.get("employer_rate") or 0) / 100
		if ee or er:
			out.append(
				{
					"contribution": rule.get("contribution_name"),
					"salary_component": rule.get("salary_component"),
					"employee_amount": ee,
					"employer_amount": er,
				}
			)
	return out


# --------------------------------------------------------------------------- salary slip hook


def apply_social_insurance(doc, method=None):
	import frappe
	from frappe.utils import flt

	from gulf_hr_compliance.compliance.utils import get_country_rule_for_company, get_employee_category

	if doc.docstatus != 0 or not frappe.db.get_single_value("Gulf HR Settings", "enable_social_insurance"):
		return

	rule = get_country_rule_for_company(doc.company)
	if not rule or not rule.social_insurance_rules:
		return

	managed = {r.salary_component for r in rule.social_insurance_rules if r.salary_component}
	excluded = frappe.get_cached_value("Employee", doc.employee, "gulf_exclude_from_social_insurance")
	category = get_employee_category(doc.employee, doc.company)

	base = 0.0
	contributions = []
	if not excluded:
		components = {c.salary_component for c in rule.social_insurance_base_components}
		base = contributory_wage([r.as_dict() for r in doc.earnings], components, rule.si_base_on_full_month)
		base = clamp(base, rule.si_min_base, rule.si_max_base)
		contributions = compute_contributions(
			base, [r.as_dict() for r in rule.social_insurance_rules], category, doc.end_date
		)

	per_component = {}
	for c in contributions:
		if c["salary_component"]:
			per_component[c["salary_component"]] = per_component.get(c["salary_component"], 0) + c["employee_amount"]

	_sync_deduction_rows(doc, managed, per_component)

	doc.gulf_si_scheme = rule.social_insurance_scheme
	doc.gulf_si_category = category
	doc.gulf_si_base = flt(base, doc.precision("gulf_si_base"))
	doc.gulf_si_employee_contribution = flt(
		sum(c["employee_amount"] for c in contributions), doc.precision("gulf_si_employee_contribution")
	)
	doc.gulf_si_employer_contribution = flt(
		sum(c["employer_amount"] for c in contributions), doc.precision("gulf_si_employer_contribution")
	)
	doc.gulf_si_breakdown = "\n".join(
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
