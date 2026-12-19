// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.query_reports["Government Fees Forecast"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "as_on_date", label: __("As On"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
	],
};
