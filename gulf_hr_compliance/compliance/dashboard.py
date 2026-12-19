def get_employee_dashboard(data):
	data.setdefault("non_standard_fieldnames", {})
	data.setdefault("transactions", []).append(
		{
			"label": "Gulf Compliance",
			"items": ["Employee Compliance Document", "Gulf Gratuity Calculation"],
		}
	)
	return data
