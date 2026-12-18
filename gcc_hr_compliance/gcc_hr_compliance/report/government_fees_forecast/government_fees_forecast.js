// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.query_reports["Government Fees Forecast"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "as_on_date", label: __("As On"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
	],
	onload(report) {
		report.page.add_inner_button(__("Make Journal Entry"), () => {
			const filters = report.get_values();
			if (!filters) return;
			if (!filters.company) return frappe.msgprint(__("Select a Company"));
			const account = (fieldname, label) => ({
				fieldname, label, fieldtype: "Link", options: "Account", reqd: 1,
				get_query: () => ({ filters: { company: filters.company, is_group: 0 } }),
			});
			const d = new frappe.ui.Dialog({
				title: __("Book the movement as a draft Journal Entry"),
				fields: [
					account("expense_account", __("Expense Account")),
					account("provision_account", __("Provision (Liability) Account")),
					{ fieldname: "cost_center", label: __("Cost Center"), fieldtype: "Link", options: "Cost Center",
					  get_query: () => ({ filters: { company: filters.company, is_group: 0 } }) },
				],
				primary_action_label: __("Create"),
				primary_action: (v) =>
					frappe.call({
						method: "gcc_hr_compliance.compliance.provision_entry.make_provision_entry",
						args: { report: "Government Fees Forecast", filters, ...v },
					}).then(({ message }) => {
						d.hide();
						frappe.set_route("Form", "Journal Entry", message);
					}),
			});
			d.show();
		});
	},
};
