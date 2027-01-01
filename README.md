<p align="center">
  <img src="gcc_hr_compliance/public/images/gcc-hr-compliance-logo.svg" alt="GCC HR Compliance logo" width="96">
</p>

## GCC HR Compliance

One Frappe HR app for HR and payroll compliance in all six GCC countries:
United Arab Emirates, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman.

Each country's law is stored as data in a **GCC Country Rule** record, not in code.
A group with companies in several GCC countries runs on one app, and each company
follows the rule for its own country (`Company.country`).

Works with **Frappe, ERPNext and HRMS version 15 or 16** (Python 3.10 – 3.14).

The app's name is `gcc_hr_compliance` (a Frappe app name must be a valid Python name, so it uses underscores).

📘 **[User manual](docs/user-manual.md)**: how HR and payroll teams use the app, step by step.

### Screenshots

| | |
| --- | --- |
| ![Apps screen](docs/screenshots/01-apps-screen.png) <br> **Apps screen**: the app tile | ![Workspace](docs/screenshots/02-workspace.png) <br> **Workspace and sidebar** |
| ![Country rule – gratuity](docs/screenshots/04-country-rule-gratuity.png) <br> **GCC Country Rule**: gratuity settings | ![Country rule – social insurance](docs/screenshots/05-country-rule-social-insurance.png) <br> **GCC Country Rule**: social insurance rates |
| ![Employee GCC Compliance tab](docs/screenshots/06-employee-gcc-tab.png) <br> **Employee**: GCC Compliance tab | ![Compliance documents](docs/screenshots/07-compliance-documents.png) <br> **Compliance documents** with expiry status |
| ![Gratuity calculation](docs/screenshots/08-gratuity-calculation.png) <br> **Gratuity calculation** (KSA resignation) | ![Salary slip social insurance](docs/screenshots/09-salary-slip-social-insurance.png) <br> **Salary Slip**: social insurance section |
| ![WPS payroll file](docs/screenshots/10-wps-payroll-file.png) <br> **WPS Payroll File** | ![WPS compliance report](docs/screenshots/11-report-wps-compliance.png) <br> **WPS Compliance Status** report |
| ![Nationalization report](docs/screenshots/12-report-nationalization.png) <br> **Nationalization Ratio** report | ![Gratuity provision report](docs/screenshots/13-report-gratuity-provision.png) <br> **Gratuity Provision** report |
| ![Compliance calendar](docs/screenshots/18-report-compliance-calendar.png) <br> **Compliance Calendar** | ![English / Arabic payslip](docs/screenshots/20-payslip-english-arabic.png) <br> **English / Arabic payslip** |
| ![Leave and air ticket provision](docs/screenshots/19-report-leave-air-ticket-provision.png) <br> **Leave and Air Ticket Provision** | ![Filing file columns](docs/screenshots/22-country-rule-filing-file.png) <br> **Filing File** columns on the country rule |
| ![Disciplinary action](docs/screenshots/24-disciplinary-action.png) <br> **GCC Disciplinary Action** | ![Working hours](docs/screenshots/23-report-working-hours.png) <br> **Working Hours Compliance** |

More screenshots are in [`docs/screenshots`](docs/screenshots).

### Features

| Area | What you get |
| --- | --- |
| **End of service gratuity** | Slab engine with per-country days per year, wage divisor, minimum service, cap (UAE 24 months, Kuwait 18 months) and resignation reduction bands (KSA Art. 85, Kuwait Art. 53). The *GCC Gratuity Calculation* document reads the wage from the last salary slip, takes out unpaid leave, shows the breakdown and creates an *Additional Salary* for the final settlement. |
| **Gratuity provision** | Report of the accrued EOSB liability per employee, plus the movement since last month end, for the monthly IAS 19 provision entry. |
| **Social insurance / pension** | GOSI, GPSSA, GRSIA, PIFSS, SIO and SPF contribution rules by nationality category, with a minimum and maximum contributory wage and effective dates. The employee share is added to each Salary Slip as a deduction, and the employer share is recorded on the slip. DIFC DEWS employer contributions (5.83% / 8.33% of basic) for employees ticked *DIFC DEWS Member*. Includes a *Social Insurance Contribution Register* report. |
| **WPS salary files** | UAE SIF (EDR + EVP lines with housing, conveyance, medical, passage, overtime and leave columns + SCR), ADCB ProCash SIF, Qatar SIF V1 (allowance columns and deduction reason codes), Oman MOL/CBO SIF (3 decimals, numbered file names), Bahrain LMRA Excel (LMRA's template), Kuwait bank salary Excel (ABK layout; banks report transfers to PAM's AS'HAL), Saudi Mudad CSV, a generic bank CSV and a *Custom Bank Layout* that follows the column template any other bank gives you (Kuwait and Bahrain banks included). UAE EVP lines can be switched off for banks that don't accept them. Data is checked before the file is built (UAE: IBAN check digits, 35-character reference, unpaid-leave days). Employees ticked *Exclude from WPS Files* are left out. There is a button on a submitted Payroll Entry. |
| **Document expiry** | *Employee Compliance Document* records for passports, residence permits, Emirates ID, Iqama, QID, Civil ID, CPR, work permits, insurance and so on. Each record gets a status. Reminders go out daily to the employee, an HR role and an extra email address. Includes a report of expiring documents and of missing mandatory documents. |
| **Nationalisation** | *Nationalization Ratio* report for Emiratisation, Saudization, Qatarization, Kuwaitization, Bahrainization and Omanization against the target, by company, branch, department or designation. Shows how many nationals are still needed. |
| **WPS deadlines** | A due date and status (Generated / Submitted / Submitted Late / Overdue) on every WPS file, with the share of the period's wages it covers. A daily e-mail goes to HR before the deadline and when a file is overdue. *WPS Compliance Status* report. |
| **Payroll checks** | Minimum-wage rules by nationality, on gross or basic pay (Emirati AED 6,000, Omani OMR 325 / 225 basic, Qatar QAR 1,000 basic, Kuwait KWD 75). A deduction cap as a share of gross pay (Qatar, KSA 50%). Breaches warn on the Salary Slip or block it. |
| **Overtime** | Enter overtime in hours on an Additional Salary (HRMS 15 and 16): the amount is priced from the country rule (basic, gross, or KSA's wage-plus-premium-on-basic) with normal, night, rest-day and public-holiday multipliers. Daily, total-daily and annual limits are checked (UAE/Qatar/Kuwait 2 h a day, Oman 12 h total, Kuwait 180 h a year …), to warn or block. On HRMS 16, Overtime Slips are checked against the same limits and *Create Overtime Types* sets up HRMS overtime types from the rule. *Overtime Compliance* report. |
| **Separation** | Statutory notice by who ends the contract, years of service and pay basis. Final-settlement due date. Gratuity forfeited on resignation without notice where the law says so (Qatar). |
| **Nationalisation (advanced)** | Weighted counting: KSA counts Saudis as full, half or zero by GOSI wage, with thresholds rising in 2027 and 2028; part-timers count half; only Qiwa-registered contracts count; Emiratis below AED 6,000 don't count. Half-yearly targets with a penalty estimate, plus profession quotas by Designation. |
| **Government fees** | Fee tables per country (KSA expatriate levy, Bahrain LMRA permit, healthcare and monthly fees by year). *Government Fees Forecast* report, with a button that books a month of fees as a draft Journal Entry. |
| **Omani increments** | *Omani Increment Planner*: Ministerial Decision 317/2025 increments of 2–5% of basic pay by appraisal score. |
| **Leave and air ticket provision** | *Leave and Air Ticket Provision* report: unused annual leave valued at the daily wage, plus air tickets earned since the last one, with the movement since last month end for the monthly provision entry. |
| **Air tickets** | Ticket cycle (12 or 24 months), value and destination on the Employee. The unused ticket is added to the *Full and Final Statement* as a payable when it is created. |
| **English / Arabic printouts** | Bilingual print formats for the Salary Slip and the GCC Gratuity Calculation (with an employee acknowledgement line). An Arabic name on each Salary Component. |
| **Social insurance filing file** | *Download Filing File* on the Social Insurance Contribution Register: a CSV per company and month with insurance number, ID, wage and both shares, for the GOSI, GPSSA, SIO, SPF or PIFSS portal. The columns and file type (CSV or Excel) are set per country to match the portal's template. |
| **Ramadan hours** | Ramadan dates in GCC HR Settings. *Apply Ramadan Hours* assigns a shift of each country's Ramadan hours to employees marked for it. |
| **Compliance calendar** | One list of upcoming document expiries, contract and probation ends, WPS deadlines, air tickets due and Ramadan dates. |
| **Sick leave tiers** | *Split into Sick Leave Tiers* on a Leave Application creates one application per tier (full, partial, unpaid pay) from the remaining balances. |
| **Final settlement** | *Create Full and Final Statement* on a GCC Gratuity Calculation: Frappe HR's outstanding items plus the gratuity, unused leave and air ticket; the due date is tracked in the Compliance Calendar. |
| **Service certificate** | English / Arabic service (or employment) certificate print format on Employee. |
| **Discipline** | *GCC Disciplinary Action* with each country's time limits and monthly fine cap; late penalties can't be submitted; fines are deducted through Additional Salary. |
| **Compliance dashboard** | Number cards on the workspace: documents expired or expiring, overdue WPS files, minimum-wage breaches this month, nationals still needed. |
| **Nationalisation cost planner** | *Nationalization Cost Planner* report: hiring the nationals still needed against the estimated penalty, with the break-even cost per hire. |
| **Compliance exceptions** | *GCC Compliance Exception*: an HR Manager approves, with a reason and dates, accepting a minimum-wage, deduction-limit or overtime-limit block. The warning on the Salary Slip names the exception. |
| **Hijri expiry dates** | Document expiry shown in Hijri; a Hijri date typed from an Iqama is converted (tabular calendar, check against the card). |
| **Arabic interface** | `translations/ar.csv`: labels, buttons, messages and report names in Arabic. Machine-translated; have an Arabic-speaking HR reviewer check the legal terms. |
| **Working hours** | *Working Hours Compliance* report from attendance: weekly overtime, daily maximum, Ramadan hours and the weekly rest day. |
| **Holidays** | Reminders for estimated Islamic holiday dates and holiday lists running out (the dates come from ERPNext's *Add Local Holidays*). |
| **Document costs** | Annual cost on compliance documents (health insurance premiums, permits) in the renewal list and the Government Fees Forecast; insurance class and dependants on health insurance. |
| **Inspection pack** | One English / Arabic PDF per company with health insurance cover and the compliance reports, for a labour inspection. |
| **Statutory leave** | Leave entitlements for each country, including tiered sick leave as partially paid leave types. One click creates the Leave Types and a draft Leave Policy for each country. |

### Installation

```bash
cd ~/frappe-bench
bench get-app https://github.com/matiyas-solutions/gcc_hr_compliance.git
bench --site <site> install-app gcc_hr_compliance
bench --site <site> migrate
```

On install the app:
- adds custom fields to Employee (**GCC Compliance** tab), Company, Salary Component and Salary Slip
- creates a GCC Country Rule for each GCC country one of your Companies is in (a new company in another GCC country gets its rule automatically)
- creates GCC Document Types and GCC HR Settings

On Frappe v16 the app appears on the Apps screen and, in *Desktop Icons* mode, on the icon grid. Building assets on v16 needs Node 24.

### Upgrading from `gulf_hr_compliance`

Versions before 0.7 were called `gulf_hr_compliance`, with "Gulf …" DocTypes and `gulf_*` fields. To move an existing site (back it up first):

```bash
cd ~/frappe-bench
bench --site <site> backup --with-files
# replace the app folder and package
mv apps/gulf_hr_compliance apps/gcc_hr_compliance        # or clone the new repository there
./env/bin/pip uninstall -y gulf_hr_compliance && ./env/bin/pip install -e apps/gcc_hr_compliance
sed -i '' 's/^gulf_hr_compliance$/gcc_hr_compliance/' sites/apps.txt   # Linux: sed -i
rm -f sites/assets/gulf_hr_compliance
# move the site: installed app and module, then DocTypes, fields and data
bench --site <site> mariadb < apps/gcc_hr_compliance/gcc_hr_compliance/setup/migrate_from_gulf.sql
redis-cli -p <redis_cache port> flushall
bench --site <site> execute gcc_hr_compliance.setup.migrate_from_gulf.run
bench --site <site> migrate && bench build --app gcc_hr_compliance
```

All data is kept: DocTypes are renamed with their tables and links, and `gulf_*` custom-field columns are renamed to `gcc_*`.

### Setup checklist

1. **Company**: set *Country*, then fill in the *GCC HR Compliance* section: employer or establishment ID, plus the WPS bank routing code, bank short name and IBAN.
2. **GCC Country Rule** (one per country):
   - *End of Service Gratuity* tab: add the **Base Wage Components**. For example, Basic for the UAE, or Basic + Housing + fixed allowances for KSA.
   - *Social Insurance* tab: add the **Contributory Wage Components** and set a **deduction Salary Component** on each contribution row. Don't also put those components in the Salary Structure.
   - Check every rate and threshold with your advisor. The defaults show common practice in late 2026.
3. **Salary Components**: set the *WPS Earning Category* (Basic / Housing / Transport / Food / Social Allowance / Other Fixed / Variable). For variable pay, set the *Variable Pay Type*; for deductions, the *WPS Deduction Reason*.
4. **Employee** › *GCC Compliance* tab: set Nationality, residence ID, WPS person ID (UAE), bank routing code and IBAN.
5. **GCC HR Settings**: reminder days, notification role, and the gratuity earning component.
6. Optional: open each GCC Country Rule and click **Create Leave Types & Policy**.

The [user manual](docs/user-manual.md) explains each step in detail.

### Nationality categories

Each employee is classed against the country of their employing company:

- **Nationals**: nationality equals the company's country
- **GCC Nationals**: citizens of another GCC state
- **Expatriates**: everyone else

If nationality is blank, only rules that apply to *All Employees* are used. Fill in nationality for every employee.

### Demo data

For a test site only:

```bash
# fresh site: run the setup wizard and load six demo companies with payroll, WPS files and gratuity
bench --site <site> execute gcc_hr_compliance.setup.demo.setup_demo_site --kwargs "{'admin_password': '...'}"

# re-run the demo payroll after changing rules
bench --site <site> execute gcc_hr_compliance.setup.demo.rebuild_demo_payroll
```

### Tests

```bash
# logic only, no site needed
cd apps/gcc_hr_compliance && ../../env/bin/python -m unittest gcc_hr_compliance.tests.test_engines
```

### Disclaimer

The default rules follow the published labour and social insurance laws, but rates change often. Examples: KSA annuity rates for new entrants, Oman's Social Protection Law phase-in, and Bahrain's expatriate end-of-service scheme. Bank WPS templates also vary. Check the defaults with a qualified advisor and test the first WPS file with your bank.

#### License

MIT. © 2026 Matiyas Solutions LLP
