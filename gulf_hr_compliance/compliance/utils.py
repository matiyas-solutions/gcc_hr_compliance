"""Shared helpers: GCC country list, nationality classification, country rule lookup.

The pure functions at the top have no Frappe dependency so they can be unit tested
without a site.
"""

GCC_COUNTRIES = (
	"United Arab Emirates",
	"Saudi Arabia",
	"Qatar",
	"Kuwait",
	"Bahrain",
	"Oman",
)

NATIONAL = "Nationals"
GCC_NATIONAL = "GCC Nationals"
EXPATRIATE = "Expatriates"


def classify_nationality(nationality: str | None, work_country: str | None) -> str | None:
	"""Return Nationals / GCC Nationals / Expatriates relative to the country of work.

	Returns None when either side is unknown, so callers never silently treat a
	national as an expatriate (or vice versa).
	"""
	if not nationality or not work_country:
		return None
	if nationality == work_country:
		return NATIONAL
	if nationality in GCC_COUNTRIES:
		return GCC_NATIONAL
	return EXPATRIATE


def category_matches(applies_to: str | None, category: str | None) -> bool:
	"""Whether an 'Applies To' selector covers an employee category."""
	if not applies_to or applies_to == "All Employees":
		return True
	if category is None:
		return False
	if applies_to == "Non-Nationals":
		return category in (GCC_NATIONAL, EXPATRIATE)
	return applies_to == category


def parse_day_list(value: str | None) -> list[int]:
	"""'60, 30,7,0' -> [60, 30, 7, 0]; ignores junk."""
	out = []
	for part in (value or "").replace(";", ",").split(","):
		part = part.strip()
		if part.lstrip("-").isdigit():
			out.append(int(part))
	return sorted(set(out), reverse=True)


# --------------------------------------------------------------------------- frappe helpers


def get_company_country(company: str) -> str | None:
	import frappe

	return frappe.get_cached_value("Company", company, "country") if company else None


def get_country_rule(country: str | None):
	"""Enabled Gulf Country Rule for a country, or None."""
	import frappe

	if not country or not frappe.db.exists("Gulf Country Rule", {"name": country, "enabled": 1}):
		return None
	return frappe.get_cached_doc("Gulf Country Rule", country)


def get_country_rule_for_company(company: str):
	return get_country_rule(get_company_country(company))


def get_employee_category(employee: str, company: str | None = None) -> str | None:
	import frappe

	emp = frappe.get_cached_value("Employee", employee, ["gulf_nationality", "company"], as_dict=True)
	if not emp:
		return None
	return classify_nationality(emp.gulf_nationality, get_company_country(company or emp.company))


def set_employee_nationality_category(doc, method=None):
	"""Employee.validate hook."""
	doc.gulf_nationality_category = classify_nationality(
		doc.get("gulf_nationality"), get_company_country(doc.company)
	)
