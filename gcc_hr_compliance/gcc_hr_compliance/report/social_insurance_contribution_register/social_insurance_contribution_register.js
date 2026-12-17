// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.query_reports["Social Insurance Contribution Register"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.month_start(),
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.month_end(),
		},
		{
			fieldname: "category",
			label: __("Category"),
			fieldtype: "Select",
			options: ["", "Nationals", "GCC Nationals", "Expatriates"],
		},
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
	],
	onload(report) {
		report.page.add_inner_button(__("Download Filing File"), () => {
			const filters = report.get_values();
			if (!filters) return;
			if (!filters.company) return frappe.msgprint(__("Select a Company: each authority takes its own file"));
			window.open(
				"/api/method/gcc_hr_compliance.gcc_hr_compliance.report.social_insurance_contribution_register." +
					"social_insurance_contribution_register.download_filing_file?filters=" +
					encodeURIComponent(JSON.stringify(filters))
			);
		});
	},
};
