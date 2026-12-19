## Gulf HR Compliance

One Frappe HR app for HR compliance in all six GCC countries:
United Arab Emirates, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman.

Each country's law is stored as data in a **Gulf Country Rule** record, not in code.
A group with companies in several Gulf countries runs on one app, and each company
follows the rule for its own country (`Company.country`).

Requires Frappe v15, ERPNext v15 and HRMS v15.

### Features

| Area | What you get |
| --- | --- |
| **End of service gratuity** | Slab engine with per-country days per year, wage divisor, minimum service, cap (UAE 24 months, Kuwait 18 months) and resignation reduction bands (KSA Art. 85, Kuwait Art. 53). The *Gulf Gratuity Calculation* document reads the wage from the last salary slip, takes out unpaid leave, shows the breakdown and creates an *Additional Salary* for the final settlement. |
| **Gratuity provision** | Report of the accrued EOSB liability per employee, plus the movement since last month end, for the monthly IAS 19 provision entry. |
| **Social insurance / pension** | GOSI, GPSSA, GRSIA, PIFSS, SIO and SPF contribution rules by nationality category, with a minimum and maximum contributory wage and effective dates. The employee share is added to each Salary Slip as a deduction, and the employer share is recorded on the slip. Includes a *Social Insurance Contribution Register* report. |
| **WPS salary files** | UAE SIF (EDR + EVP lines + SCR), Qatar SIF V1 (allowance columns and deduction reason codes), Oman MOL/CBO SIF (3 decimals, numbered file names), Bahrain LMRA Excel (LMRA's template), Kuwait bank salary Excel (ABK layout; banks report transfers to PAM's AS'HAL), Saudi Mudad CSV and a generic bank CSV. UAE EVP lines can be switched off for banks that don't accept them. Data is checked before the file is built. There is a button on a submitted Payroll Entry. |
| **Document expiry** | *Employee Compliance Document* records for passports, residence permits, Emirates ID, Iqama, QID, Civil ID, CPR, work permits, insurance and so on. Each record gets a status. Reminders go out daily to the employee, an HR role and an extra email address. Includes a report of expiring documents and of missing mandatory documents. |
| **Nationalisation** | *Nationalization Ratio* report for Emiratisation, Saudization, Qatarization, Kuwaitization, Bahrainization and Omanization against the target, by company, branch or department. Shows how many nationals are still needed. |
| **WPS deadlines** | A due date and status (Generated / Submitted / Submitted Late / Overdue) on every WPS file, with the share of the period's wages it covers. A daily e-mail goes to HR before the deadline and when a file is overdue. *WPS Compliance Status* report. |
| **Payroll checks** | Minimum-wage rules by nationality, on gross or basic pay (Emirati AED 6,000, Omani OMR 325 / 225 basic, Qatar QAR 1,000 basic, Kuwait KWD 75). A deduction cap as a share of gross pay (Qatar, KSA 50%). Breaches warn on the Salary Slip or block it. |
| **Separation** | Statutory notice by who ends the contract, years of service and pay basis. Final-settlement due date. Gratuity forfeited on resignation without notice where the law says so (Qatar). |
| **Nationalisation (advanced)** | Weighted counting: KSA counts Saudis as full, half or zero by GOSI wage, with thresholds rising in 2027 and 2028; part-timers count half; only Qiwa-registered contracts count; Emiratis below AED 6,000 don't count. Half-yearly targets with a penalty estimate, plus profession quotas by Designation. |
| **Government fees** | Fee tables per country (KSA expatriate levy, Bahrain LMRA permit, healthcare and monthly fees by year). *Government Fees Forecast* report. |
| **Omani increments** | *Omani Increment Planner*: Ministerial Decision 317/2025 increments of 2–5% of basic pay by appraisal score. |
| **Statutory leave** | Leave entitlements for each country, including tiered sick leave as partially paid leave types. One click creates the Leave Types and a draft Leave Policy for each country. |

### Installation

```bash
cd ~/frappe-bench
bench get-app gulf_hr_compliance <repo-url>    # or copy into apps/ and pip install -e
bench --site <site> install-app gulf_hr_compliance
bench --site <site> migrate
```

On install the app:
- adds custom fields to Employee (**Gulf Compliance** tab), Company, Salary Component and Salary Slip
- creates default Gulf Country Rules for the 6 countries
- creates Gulf Document Types and Gulf HR Settings

### Setup checklist

1. **Company**: set *Country*, then fill in the *Gulf HR Compliance* section: employer or establishment ID, plus the WPS bank routing code, bank short name and IBAN.
2. **Gulf Country Rule** (one per country):
   - *End of Service Gratuity* tab: add the **Base Wage Components**. For example, Basic for the UAE, or Basic + Housing + fixed allowances for KSA.
   - *Social Insurance* tab: add the **Contributory Wage Components** and set a **deduction Salary Component** on each contribution row. Don't also put those components in the Salary Structure.
   - Check every rate and threshold with your advisor. The defaults show common practice in late 2026.
3. **Salary Components**: set the *WPS Earning Category* (Basic / Housing / Other Fixed / Variable).
4. **Employee** › *Gulf Compliance* tab: set Nationality, residence ID, WPS person ID (UAE), bank routing code and IBAN.
5. **Gulf HR Settings**: reminder days, notification role, and the gratuity earning component.
6. Optional: open each Gulf Country Rule and click **Create Leave Types & Policy**.

### Nationality categories

Each employee is classed against the country of their employing company:

- **Nationals**: nationality equals the company's country
- **GCC Nationals**: citizens of another GCC state
- **Expatriates**: everyone else

If nationality is blank, only rules that apply to *All Employees* are used. Fill in nationality for every employee.

### Tests

```bash
# logic only, no site needed
cd apps/gulf_hr_compliance && ../../env/bin/python -m unittest gulf_hr_compliance.tests.test_engines
```

### Disclaimer

The default rules follow the published labour and social insurance laws, but rates change often. Examples: KSA annuity rates for new entrants, Oman's Social Protection Law phase-in, and Bahrain's expatriate end-of-service scheme. Bank WPS templates also vary. Check the defaults with a qualified advisor and test the first WPS file with your bank.

#### License

MIT
