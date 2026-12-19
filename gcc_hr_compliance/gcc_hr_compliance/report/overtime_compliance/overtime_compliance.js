// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.query_reports["Overtime Compliance"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: new Date().getFullYear(), reqd: 1 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const color = data.status === "Over Limit" ? "red" : "green";
			value = `<span style="color:var(--${color}-600);font-weight:600">${value}</span>`;
		}
		return value;
	},
};
