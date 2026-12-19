# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate, today

from gcc_hr_compliance.compliance.utils import category_matches, get_company_country


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if filters.report_type == "Missing Mandatory Documents":
		return missing_columns(), missing_documents(filters)
	return expiring_columns(), expiring_documents(filters)


def expiring_documents(filters):
	conditions = {"is_active": 1, "expiry_date": ("<=", add_days(today(), cint(filters.days or 60)))}
	if not cint(filters.include_expired):
		conditions["expiry_date"] = ("between", [today(), add_days(today(), cint(filters.days or 60))])
	for key in ("company", "document_type", "employee"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	docs = frappe.get_all(
		"Employee Compliance Document",
		filters=conditions,
		fields=["name", "employee", "employee_name", "company", "department", "document_type",
				"document_number", "expiry_date", "annual_cost"],
		order_by="expiry_date asc",
	)
	for d in docs:
		d.days_to_expiry = date_diff(d.expiry_date, today())
		d.status = "Expired" if d.days_to_expiry < 0 else "Expiring Soon"
	return docs


def missing_documents(filters):
	emp_filters = {"status": "Active"}
	for key in ("company", "employee"):
		if filters.get(key):
			emp_filters["name" if key == "employee" else key] = filters.get(key)
	employees = frappe.get_all(
		"Employee",
		filters=emp_filters,
		fields=["name", "employee_name", "company", "department", "gcc_nationality_category"],
	)
	doc_types = frappe.get_all(
		"GCC Document Type",
		filters={"mandatory_for": ("is", "set")},
		fields=["name", "country", "mandatory_for"],
	)
	if filters.document_type:
		doc_types = [d for d in doc_types if d.name == filters.document_type]

	held = set(
		(d.employee, d.document_type)
		for d in frappe.get_all(
			"Employee Compliance Document",
			filters={"is_active": 1, "status": ("!=", "Expired")},
			fields=["employee", "document_type"],
		)
	)
	out = []
	for emp in employees:
		country = get_company_country(emp.company)
		for dt in doc_types:
			if dt.country and dt.country != country:
				continue
			if not category_matches(dt.mandatory_for, emp.gcc_nationality_category):
				continue
			if (emp.name, dt.name) not in held:
				out.append(
					{
						"employee": emp.name,
						"employee_name": emp.employee_name,
						"company": emp.company,
						"department": emp.department,
						"category": emp.gcc_nationality_category or _("Nationality not set"),
						"document_type": dt.name,
					}
				)
	return out


def expiring_columns():
	return [
		{"label": _("Document"), "fieldname": "name", "fieldtype": "Link", "options": "Employee Compliance Document", "width": 150},
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 170},
		{"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 130},
		{"label": _("Document Type"), "fieldname": "document_type", "fieldtype": "Link", "options": "GCC Document Type", "width": 150},
		{"label": _("Number"), "fieldname": "document_number", "fieldtype": "Data", "width": 130},
		{"label": _("Expiry Date"), "fieldname": "expiry_date", "fieldtype": "Date", "width": 110},
		{"label": _("Days to Expiry"), "fieldname": "days_to_expiry", "fieldtype": "Int", "width": 110},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Renewal Cost"), "fieldname": "annual_cost", "fieldtype": "Float", "precision": 2, "width": 110},
	]


def missing_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 170},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
		{"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 130},
		{"label": _("Category"), "fieldname": "category", "fieldtype": "Data", "width": 130},
		{"label": _("Missing Document"), "fieldname": "document_type", "fieldtype": "Link", "options": "GCC Document Type", "width": 170},
	]
