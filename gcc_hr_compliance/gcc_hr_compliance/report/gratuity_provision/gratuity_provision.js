// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.query_reports["Gratuity Provision"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "as_on_date",
			label: __("As On"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.month_end(),
		},
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
	],
	onload(report) {
		report.page.add_inner_button(__("Make Journal Entry"), () => {
			const filters = report.get_values();
			if (!filters) return;
			const account = (fieldname, label, value) => ({
				fieldname, label, fieldtype: "Link", options: "Account", reqd: 1, default: value,
				get_query: () => ({ filters: { company: filters.company, is_group: 0 } }),
			});
			frappe.db.get_doc("GCC HR Settings").then((s) => {
				const d = new frappe.ui.Dialog({
					title: __("Book the movement as a draft Journal Entry"),
					fields: [
						account("expense_account", __("Expense Account"), s.gratuity_expense_account),
						account("provision_account", __("Provision (Liability) Account"), s.gratuity_provision_account),
						{ fieldname: "cost_center", label: __("Cost Center"), fieldtype: "Link", options: "Cost Center",
						  get_query: () => ({ filters: { company: filters.company, is_group: 0 } }) },
					],
					primary_action_label: __("Create"),
					primary_action: (v) =>
						frappe.call({
							method: "gcc_hr_compliance.compliance.provision_entry.make_provision_entry",
							args: { report: "Gratuity Provision", filters, ...v },
						}).then(({ message }) => {
							d.hide();
							frappe.set_route("Form", "Journal Entry", message);
						}),
				});
				d.show();
			});
		});
	},
};
