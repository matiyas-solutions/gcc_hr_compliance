import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from gulf_hr_compliance.setup.country_rules import COUNTRY_RULES, DOCUMENT_TYPES
from gulf_hr_compliance.setup.custom_fields import CUSTOM_FIELDS


def after_install():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	seed_country_rules()
	seed_document_types()
	set_default_settings()
	frappe.db.commit()


def after_migrate():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)


def before_uninstall():
	for doctype, fields in CUSTOM_FIELDS.items():
		for df in fields:
			frappe.db.delete("Custom Field", {"dt": doctype, "fieldname": df["fieldname"]})
		frappe.clear_cache(doctype=doctype)


def seed_country_rules(overwrite=False):
	for data in COUNTRY_RULES:
		if not frappe.db.exists("Country", data["country"]):
			continue
		exists = frappe.db.exists("Gulf Country Rule", data["country"])
		if exists and not overwrite:
			continue
		doc = frappe.get_doc("Gulf Country Rule", data["country"]) if exists else frappe.new_doc("Gulf Country Rule")
		for table in ("gratuity_slabs", "resignation_factors", "social_insurance_rules", "statutory_leaves"):
			doc.set(table, [])
		doc.update(data)
		if data.get("currency") and not frappe.db.exists("Currency", data["currency"]):
			doc.currency = None
		doc.flags.ignore_permissions = True
		doc.save()


def seed_document_types():
	for name, country, mandatory_for, has_expiry, reminder_days in DOCUMENT_TYPES:
		if frappe.db.exists("Gulf Document Type", name):
			continue
		frappe.get_doc(
			{
				"doctype": "Gulf Document Type",
				"document_type": name,
				"country": country,
				"mandatory_for": mandatory_for,
				"has_expiry": has_expiry,
				"reminder_days": reminder_days,
			}
		).insert(ignore_permissions=True)


def set_default_settings():
	settings = frappe.get_single("Gulf HR Settings")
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
