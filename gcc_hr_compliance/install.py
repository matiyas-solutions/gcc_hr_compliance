import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from gcc_hr_compliance.compliance.utils import GCC_COUNTRIES
from gcc_hr_compliance.setup.country_rules import COUNTRY_RULES, DOCUMENT_TYPES
from gcc_hr_compliance.setup.custom_fields import CUSTOM_FIELDS

RULES_BY_COUNTRY = {r["country"]: r for r in COUNTRY_RULES}


def after_install():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	seed_document_types(country=None)
	for country in get_countries_in_use():
		setup_country(country)
	set_default_settings()
	# Persist the one-time bootstrap (custom fields, country rules, settings) immediately, so a
	# later failure in the install flow (e.g. asset build) can't roll it back.
	# nosemgrep: frappe-manual-commit
	frappe.db.commit()


def after_migrate():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	for country in get_countries_in_use():
		setup_country(country)


def before_uninstall():
	for doctype, fields in CUSTOM_FIELDS.items():
		for df in fields:
			frappe.db.delete("Custom Field", {"dt": doctype, "fieldname": df["fieldname"]})
		frappe.clear_cache(doctype=doctype)


def get_countries_in_use() -> list[str]:
	"""GCC countries that at least one Company is registered in."""
	return sorted({c for c in frappe.get_all("Company", pluck="country") if c in GCC_COUNTRIES})


def setup_country(country: str) -> bool:
	"""Create the default rule and document types for one GCC country. Never overwrites."""
	if country not in RULES_BY_COUNTRY or frappe.db.exists("GCC Country Rule", country):
		return False
	seed_country_rule(RULES_BY_COUNTRY[country])
	seed_document_types(country=country)
	return True


def on_company_update(doc, method=None):
	"""Company hook: set up compliance defaults the first time a GCC country is used."""
	if doc.country in GCC_COUNTRIES and setup_country(doc.country):
		frappe.msgprint(
			_("GCC HR Compliance rules for {0} were created. Review them in GCC Country Rule.").format(
				frappe.bold(doc.country)
			),
			alert=True,
		)


def seed_country_rule(data, overwrite=False):
	if not frappe.db.exists("Country", data["country"]):
		return
	exists = frappe.db.exists("GCC Country Rule", data["country"])
	if exists and not overwrite:
		return
	doc = frappe.get_doc("GCC Country Rule", data["country"]) if exists else frappe.new_doc("GCC Country Rule")
	for key, value in data.items():
		if isinstance(value, list):
			doc.set(key, [])
	doc.update(data)
	if data.get("currency") and not frappe.db.exists("Currency", data["currency"]):
		doc.currency = None
	doc.flags.ignore_permissions = True
	doc.save()


def update_country_rules(countries=None):
	"""Re-apply the shipped legal defaults to existing GCC Country Rules.

	Overwrites rates, slabs, leave and contract values, but keeps what each site configured
	itself: wage component tables, the created leave policy, enabled flag, and the deduction
	component used for employee contributions.
	"""
	from collections import Counter

	updated = []
	for country, data in RULES_BY_COUNTRY.items():
		if (countries and country not in countries) or not frappe.db.exists("GCC Country Rule", country):
			continue
		doc = frappe.get_doc("GCC Country Rule", country)
		used = Counter(r.salary_component for r in doc.social_insurance_rules if r.salary_component and r.employee_rate)
		component = used.most_common(1)[0][0] if used else None
		# replace only the tables the defaults define; site-specific ones (profession quotas,
		# wage component lists) are kept
		for key, value in data.items():
			if isinstance(value, list):
				doc.set(key, [])
		doc.update(data)
		if component:
			for row in doc.social_insurance_rules:
				if row.employee_rate:
					row.salary_component = component
		if data.get("currency") and not frappe.db.exists("Currency", data["currency"]):
			doc.currency = None
		doc.flags.ignore_permissions = True
		doc.save()
		updated.append(country)
	return updated


def seed_document_types(country=None):
	"""country=None seeds the country-neutral types (Passport, Work Permit, ...)."""
	for name, dt_country, mandatory_for, has_expiry, reminder_days in DOCUMENT_TYPES:
		if dt_country != country or frappe.db.exists("GCC Document Type", name):
			continue
		frappe.get_doc(
			{
				"doctype": "GCC Document Type",
				"document_type": name,
				"country": dt_country,
				"mandatory_for": mandatory_for,
				"has_expiry": has_expiry,
				"reminder_days": reminder_days,
			}
		).insert(ignore_permissions=True)


def remove_unused_countries() -> dict:
	"""Delete rules and country-specific document types for GCC countries without a Company.

	Records already referenced (by a gratuity calculation, WPS file or employee document)
	are kept.
	"""
	in_use = set(get_countries_in_use())
	removed, kept = [], []
	targets = [("GCC Country Rule", n) for n in frappe.get_all("GCC Country Rule", pluck="name") if n not in in_use]
	targets += [
		("GCC Document Type", d.name)
		for d in frappe.get_all("GCC Document Type", fields=["name", "country"])
		if d.country and d.country not in in_use
	]
	for doctype, name in targets:
		try:
			frappe.delete_doc(doctype, name, ignore_permissions=True)
			removed.append(name)
		except frappe.LinkExistsError:
			frappe.clear_last_message()
			kept.append(name)
	return {"in_use": sorted(in_use), "removed": removed, "kept": kept}


def set_default_settings():
	settings = frappe.get_single("GCC HR Settings")
	if not settings.reminder_days:
		settings.update(
			{
				"enable_document_reminders": 1,
				"reminder_days": "60,30,7,0",
				"notify_employee": 1,
				"notify_role": "HR Manager",
				"enable_social_insurance": 1,
			}
		)
		settings.flags.ignore_permissions = True
		settings.save()
