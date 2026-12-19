def get_employee_dashboard(data):
	data.setdefault("non_standard_fieldnames", {})
	data.setdefault("transactions", []).append(
		{
			"label": "GCC Compliance",
			"items": ["Employee Compliance Document", "GCC Gratuity Calculation"],
		}
	)
	return data
