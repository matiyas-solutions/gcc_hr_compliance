// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.query_reports["Nationalization Ratio"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "as_on_date", label: __("As On"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{
			fieldname: "group_by",
			label: __("Group By"),
			fieldtype: "Select",
			options: ["Company", "Branch", "Department", "Designation"],
			default: "Company",
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const color = { Compliant: "green", "Below Target": "red" }[data.status];
			if (color) value = `<span style="color:var(--${color}-600);font-weight:600">${value}</span>`;
		}
		return value;
	},
};
