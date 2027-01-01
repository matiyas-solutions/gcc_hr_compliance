import frappe

from gcc_hr_compliance.compliance.utils import get_company_country


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def document_type_query(doctype, txt, searchfield, start, page_len, filters):
	"""Document types for the employee's country of work plus country-neutral ones."""
	company = frappe.db.get_value("Employee", filters.get("employee"), "company") if filters.get("employee") else None
	country = get_company_country(company) if company else None
	dt = frappe.qb.DocType("GCC Document Type")
	query = (
		frappe.qb.from_(dt)
		.select(dt.name, dt.country)
		.where(dt.name.like(f"%{txt}%"))
		.orderby(dt.country)
		.orderby(dt.name)
		.limit(page_len)
		.offset(start)
	)
	if country:
		query = query.where(dt.country.isnull() | (dt.country == "") | (dt.country == country))
	return query.run()


@frappe.whitelist()
def split_sick_leave(values):
	from gcc_hr_compliance.compliance.leave import split_sick_leave as split

	return split(frappe.parse_json(values))
