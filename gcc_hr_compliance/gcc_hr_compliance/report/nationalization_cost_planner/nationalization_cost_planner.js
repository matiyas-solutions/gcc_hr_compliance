// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.query_reports["Nationalization Cost Planner"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "as_on_date", label: __("As On"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{
			fieldname: "cost_per_national",
			label: __("Monthly Cost of One National"),
			fieldtype: "Currency",
			reqd: 1,
			description: __("Salary plus employer social insurance and allowances"),
		},
	],
};
