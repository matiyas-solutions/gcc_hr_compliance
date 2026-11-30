// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.query_reports["Expiring Employee Documents"] = {
	filters: [
		{
			fieldname: "report_type",
			label: __("Show"),
			fieldtype: "Select",
			options: ["Expiring Documents", "Missing Mandatory Documents"],
			default: "Expiring Documents",
			reqd: 1,
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
		},
		{ fieldname: "document_type", label: __("Document Type"), fieldtype: "Link", options: "Gulf Document Type" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
		{
			fieldname: "days",
			label: __("Expiring Within (Days)"),
			fieldtype: "Int",
			default: 60,
			depends_on: "eval:doc.report_type=='Expiring Documents'",
		},
		{
			fieldname: "include_expired",
			label: __("Include Already Expired"),
			fieldtype: "Check",
			default: 1,
			depends_on: "eval:doc.report_type=='Expiring Documents'",
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "days_to_expiry" && data) {
			const color = data.days_to_expiry < 0 ? "red" : data.days_to_expiry <= 30 ? "orange" : "inherit";
			value = `<span style="color:${color};font-weight:600">${value}</span>`;
		}
		return value;
	},
};
