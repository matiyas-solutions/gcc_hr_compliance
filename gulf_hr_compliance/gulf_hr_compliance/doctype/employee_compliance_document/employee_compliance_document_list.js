frappe.listview_settings["Employee Compliance Document"] = {
	add_fields: ["status", "days_to_expiry"],
	get_indicator(doc) {
		const colors = {
			Valid: "green",
			"Expiring Soon": "orange",
			Expired: "red",
			"No Expiry": "blue",
			Inactive: "gray",
		};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
