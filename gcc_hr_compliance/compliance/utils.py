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
	"""Enabled GCC Country Rule for a country, or None."""
	import frappe

	if not country or not frappe.db.exists("GCC Country Rule", {"name": country, "enabled": 1}):
		return None
	return frappe.get_cached_doc("GCC Country Rule", country)


def get_country_rule_for_company(company: str):
	return get_country_rule(get_company_country(company))


def get_employee_category(employee: str, company: str | None = None) -> str | None:
	import frappe

	emp = frappe.get_cached_value("Employee", employee, ["gcc_nationality", "company"], as_dict=True)
	if not emp:
		return None
	return classify_nationality(emp.gcc_nationality, get_company_country(company or emp.company))


def set_employee_nationality_category(doc, method=None):
	"""Employee.validate hook."""
	doc.gcc_nationality_category = classify_nationality(
		doc.get("gcc_nationality"), get_company_country(doc.company)
	)


# --------------------------------------------------------------------------- nationalisation


def _in_period(row: dict, on_date) -> bool:
	on = str(on_date)[:10]
	if row.get("from_date") and str(row["from_date"])[:10] > on:
		return False
	if row.get("to_date") and str(row["to_date"])[:10] < on:
		return False
	return True


def nationalisation_weight(
	wage: float,
	weights: list[dict],
	on_date,
	part_time: bool = False,
	part_time_weight: float = 1.0,
	registered: bool = True,
	require_registered: bool = False,
) -> float:
	"""How much one national counts towards the quota (1 = full). Pure function."""
	if require_registered and not registered:
		return 0.0
	weight = 1.0
	for row in weights:
		if not _in_period(row, on_date):
			continue
		lo, hi = float(row.get("wage_from") or 0), float(row.get("wage_to") or 0)
		if wage >= lo and (not hi or wage < hi):
			weight = float(row.get("weight") or 0)
			break
	if part_time:
		weight = min(weight, float(part_time_weight or 1))
	return weight


def active_target(targets: list[dict], as_on) -> dict | None:
	"""The next target whose deadline is on/after `as_on`, else the latest past one."""
	on = str(as_on)[:10]
	rows = sorted(targets, key=lambda r: str(r["deadline"]))
	upcoming = [r for r in rows if str(r["deadline"])[:10] >= on]
	return upcoming[0] if upcoming else (rows[-1] if rows else None)


def check_app_permission() -> bool:
	"""Show the app on the desk / apps screen to HR and system managers."""
	import frappe

	if frappe.session.user == "Administrator":
		return True
	return bool({"HR Manager", "HR User", "System Manager"} & set(frappe.get_roles()))


ARABIC_CURRENCY = {
	"AED": ("درهم إماراتي", 2), "SAR": ("ريال سعودي", 2), "QAR": ("ريال قطري", 2),
	"KWD": ("دينار كويتي", 3), "BHD": ("دينار بحريني", 3), "OMR": ("ريال عماني", 3),
}


def arabic_amount_in_words(amount, currency: str | None = None) -> str:
	"""e.g. 8662.5 AED -> "فقط ثمانية آلاف و ستمائة و اثنان و ستون درهم إماراتي و 50/100 لا غير" (print formats)."""
	from num2words import num2words

	name, places = ARABIC_CURRENCY.get(currency or "", (currency or "", 2))
	amount = round(abs(float(amount or 0)), places)
	whole = int(amount)
	fraction = round((amount - whole) * 10**places)
	words = f"فقط {num2words(whole, lang='ar')} {name}".strip()
	if fraction:
		words += f" و {fraction}/{10**places}"
	return words + " لا غير"
