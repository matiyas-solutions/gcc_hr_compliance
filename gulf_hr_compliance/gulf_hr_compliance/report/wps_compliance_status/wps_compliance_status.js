// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.query_reports["WPS Compliance Status"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -6),
		},
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today() },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const s = data.status || "";
			const color = s.startsWith("Submitted Late") || s.includes("below")
				? "orange"
				: s.startsWith("Submitted")
				? "green"
				: s.startsWith("Overdue")
				? "red"
				: "gray";
			value = `<span style="color:var(--${color}-600);font-weight:600">${value}</span>`;
		}
		return value;
	},
};
