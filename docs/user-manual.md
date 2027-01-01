# GCC HR Compliance – User Manual

GCC HR Compliance adds HR and payroll compliance for the six GCC countries to Frappe HR (HRMS): the
United Arab Emirates, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman. This manual explains how to set the
app up and how to use it each month.

**Who this is for**

- **HR and payroll staff**, who maintain employee records, run payroll, file WPS salary files and handle
  end of service. Read chapters 2 to 8.
- **The HR or system administrator** who sets the app up. Also read chapter 1.

You need the **HR Manager**, **HR User** or **System Manager** role to use the app.

> **Important.** The app ships with default rates and rules based on the published law (checked
> November–December 2026). Laws and rates change often. Have the defaults confirmed by your legal or
> payroll advisor before you rely on them, and test your first WPS file with your bank.

---

## Contents

1. [Setting up the app (administrator)](#1-setting-up-the-app-administrator)
2. [Finding your way around](#2-finding-your-way-around)
3. [Employees](#3-employees)
4. [Compliance documents and expiry reminders](#4-compliance-documents-and-expiry-reminders)
5. [Monthly payroll and social insurance](#5-monthly-payroll-and-social-insurance)
6. [WPS salary files](#6-wps-salary-files)
7. [End of service and gratuity](#7-end-of-service-and-gratuity)
8. [Reports](#8-reports)
9. [Country quick reference](#9-country-quick-reference)
10. [Keeping the rules up to date](#10-keeping-the-rules-up-to-date)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Setting up the app (administrator)

Do these steps once, in this order. Steps 1 to 4 must be complete before the first payroll run.

### 1.1 Company

Open each **Company** and check that **Country** is set. The app uses the company's country to decide
which rules apply.

The first time you save a company in a GCC country, the app creates the **GCC Country Rule** and the
country's document types for it, and shows a short message. Companies outside the GCC are ignored.

In the **GCC HR Compliance** section of the company, fill in:

| Field | What to enter |
| --- | --- |
| Labour Ministry Employer / Establishment ID | UAE: MOHRE establishment number (13 digits). KSA: Mudad / MOHRSD establishment number. Qatar: Employer EID. Oman: CR number. Kuwait: PAM (MOSAL) file number. Bahrain: CR number. |
| Social Insurance Employer No. | Your registration with GOSI, GPSSA, GRSIA, PIFSS, SIO or SPF |
| WPS Payer ID | Qatar: Payer QID or EID. Oman: Payer CR, if different. |
| WPS Bank Routing Code, Bank Short Name, Employer IBAN | The bank account salaries are paid from |

### 1.2 GCC Country Rule

Go to **GCC HR Compliance › Setup › GCC Country Rule** and open your country. The rule holds every legal
value the app uses, on six tabs.

![GCC Country Rule – General tab](screenshots/03-country-rule-general.png)

| Tab | What it holds | What you must do |
| --- | --- | --- |
| **General** | Working hours, overtime multipliers, minimum wage rules, nationalisation targets and counting weights, probation and notice periods, final settlement deadlines | Review |
| **End of Service Gratuity** | Who is covered, minimum service, cap, slabs (days per year) and resignation reductions | **Add the Base Wage Components** (see below) |
| **Social Insurance / Pension** | Contribution rates by nationality, wage floor and ceiling, effective dates | **Add the Contributory Wage Components** and the employee deduction component |
| **Statutory Leave** | Leave entitlements under the labour law | Optional: click **Create Leave Types & Policy** |
| **WPS** | File format, deadline and minimum share of wages paid through WPS | Review |
| **Fees & Increments** | Government fees (KSA levy, Bahrain LMRA fees) and Omani annual increment bands | Review |

**Base Wage Components (gratuity).** List the salary components that make up the wage for gratuity. For
example, Basic only for the UAE, Qatar and Oman, or Basic plus Housing plus fixed allowances for Saudi
Arabia and Kuwait. Leave **Maximum Amount Counted** at 0 unless the law limits a component.

![GCC Country Rule – End of Service Gratuity tab](screenshots/04-country-rule-gratuity.png)

**Social insurance.** In **Contributory Wage Components**, list the components the authority charges on
(for example, Basic and Housing for GOSI). For Qatar, set **Maximum Amount Counted** to 6,000 on the
housing component, because GRSIA counts housing only up to QAR 6,000.

Then, on every contribution row that has an **Employee Rate**, choose the **Employee Deduction Component**
(for example a *GOSI Employee* deduction component). The app adds that deduction to each salary slip.

> Do **not** also put these deduction components in your Salary Structure. The app calculates them.

![GCC Country Rule – Social Insurance tab](screenshots/05-country-rule-social-insurance.png)

Contribution rows can apply only to some employees:

- **Applies To**: Nationals, GCC Nationals, Expatriates, Non-Nationals or All Employees
- **Effective From / Till**: for rates that change on a date (for example Bahrain's employer rate each January)
- **Employee Insured On/After / Before**: for old-law and new-law rates (UAE GPSSA, Saudi GOSI)
- **Contributory Wage From / Below**: for rates that depend on salary (UAE GPSSA above AED 20,000)
- **Service Years From / Below**: for Bahrain's expatriate end-of-service contribution (4.2%, then 8.4% after 3 years)
- **Only for Nationality**: home-country rates for GCC nationals under the GCC extension
- **Minimum / Maximum Contributory Wage**: a floor or ceiling for that row only (for example the Kuwait PIFSS bands)

### 1.3 Salary components

Open each **Salary Component** and set:

| Field | When | Values |
| --- | --- | --- |
| **WPS Earning Category** | Earnings | Basic, Housing, Transport, Food, Social Allowance, Other Fixed or Variable. Decides which column of the WPS file the amount goes in. |
| **Variable Pay Type** | Variable earnings | Overtime, Leave Encashment or Other (used for UAE EVP lines and the Qatar overtime column) |
| **WPS Deduction Reason** | Deductions | Qatar deduction reason code: 01 Working Hours, 02 Work Arrangements, 03 Harm or Damage, 04 Advance Payment, 99 Other |

| **Name in Arabic** | Any | Shown on the English / Arabic payslip |

Also create one earning component for gratuity (for example *End of Service Gratuity*). You need it in step 1.4.

### 1.4 GCC HR Settings

Go to **Setup › GCC HR Settings**.

![GCC HR Settings](screenshots/16-gcc-hr-settings.png)

- **Document expiry**: turn reminders on and set the default days before expiry (for example `60,30,7,0`),
  whether the employee is notified, the role to notify (for example HR Manager) and an extra e-mail address.
- **Social insurance**: keep **Apply Social Insurance in Salary Slips** ticked.
- **Gratuity**: choose the **Gratuity Earning Component** from step 1.3.
- **Ramadan**: enter the start and end dates each year once they are announced, and the time the Ramadan shift starts.
  **Apply Ramadan Hours** assigns a shift of the country's Ramadan hours (from the GCC Country Rule) for those dates to
  every active employee with **Reduced Ramadan Hours** ticked. Running it again skips employees who already have the shift.
  The shifts matter only if you track attendance with shifts and check-ins in Frappe HR. Without shifts, the Ramadan
  dates still apply to overtime: hours entered for a date in Ramadan are checked against the Ramadan working day, and the
  calculation reminds you that hours beyond it are overtime.
- **Sync Countries with Companies**: creates rules for GCC countries your companies are in, and removes
  rules and document types for countries where you have no company. Records already in use are kept.

### 1.5 Leave types (optional)

On the **Statutory Leave** tab of each GCC Country Rule, set the wage unused annual leave is paid on when an employee
leaves: list **Leave Wage Components**, or tick **Value Leave on Gross Pay** to use all regular earnings of the last
salary slip (ticked for Oman, which pays on the gross wage, and Kuwait, where the leave cash equivalent follows the Article 55
wage: basic plus periodic allowances). If neither is set, the gratuity wage base is used, which is right for the UAE and
Qatar (basic), KSA (basic plus allowances) and Bahrain (basic plus social allowance). Tick **Include In-Kind Benefits in
Leave Wage** to add each employee's **Monthly In-Kind Benefits** (Kuwait lawyers differ on this; ask your advisor).

On each GCC Country Rule, click **Create Leave Types & Policy**. The app creates the statutory leave
types (for example *Sick Leave – Half Pay* as a partly paid leave) and a draft **Leave Policy** with the
yearly allocations. Review the policy, submit it and assign it to employees in Frappe HR as usual.

### 1.6 Public holidays

Use ERPNext's own **Holiday List**: set the year's dates, choose the **Country** and click **Add Local Holidays**,
then add the weekly offs. Islamic holidays (Eid, Arafat Day, Hijri New Year, the Prophet's Birthday) come out as
estimates. When you save, the app lists the estimated dates; update them once they are officially announced. The
**Compliance Calendar** shows the estimated dates still to confirm and warns when a company's holiday list ends
with no list for the next year.

### 1.7 Discipline

The **Discipline** section of each GCC Country Rule holds the statutory time limits: days from discovering a
violation to charging the employee, days from the end of the investigation to the penalty, and the most days'
wage that can be fined in a month (for example KSA 30 / 30 / 5). Set **Disciplinary Fine Component** in GCC HR
Settings to a deduction component for fines.

---

## 2. Finding your way around

On Frappe 16, open the **Apps** screen and click **GCC HR Compliance**. On Frappe 15, open the
**GCC HR Compliance** workspace from the desk.

![Apps screen](screenshots/01-apps-screen.png)

The workspace has shortcuts with counts, and a sidebar grouped by task:

- **Employees & Documents**: Employee, Compliance Document, Document Type
- **Payroll & WPS**: WPS Payroll File, Payroll Entry, Salary Slip
- **End of Service**: Gratuity Calculation, Full and Final Statement
- **Reports**: all compliance reports
- **Setup**: GCC Country Rule, GCC HR Settings, Salary Component

![Workspace and sidebar](screenshots/02-workspace.png)

**Dashboard.** The top of the workspace shows four number cards: documents expired or expiring, overdue WPS
files, salary slips below minimum wage this month, and nationals still needed. Click a card to open the list
behind it.

**Arabic.** The app's field labels, buttons, messages and report names are translated. Set a user's *Language* to
Arabic (*العربية*) and clear the cache to see them.

---

## 3. Employees

Open an **Employee** and go to the **GCC Compliance** tab.

![Employee – GCC Compliance tab](screenshots/06-employee-gcc-tab.png)

| Field | Why it matters |
| --- | --- |
| **Nationality** | Required. The app compares it with the company's country to set the **Nationality Category**: Nationals, GCC Nationals or Expatriates. This decides social insurance, gratuity and nationalisation counting. If it is blank, only rules for *All Employees* apply. |
| **Contract Type / End Date** | Limited (fixed term) or Unlimited |
| **Confirmation Date** (Joining tab) | End of probation. The Compliance Calendar uses it; if blank it shows the legal maximum probation. |
| **Pay Basis** | Monthly, Daily or Hourly. Kuwait and Oman have different notice and probation for staff not paid monthly. |
| **Contract Registered with Ministry** | Tick when the contract is registered (Qiwa, MOHRE, Qatar MOL e-contract, Oman MOL). Saudi Arabia counts only Saudis with a registered Qiwa contract for Nitaqat. |
| **Social Insurance / Pension No.** | The employee's registration number |
| **Social Insurance Registration Date** | The first date the employee was insured. It decides old-law or new-law rates (UAE GPSSA before / after 31 Oct 2023, Saudi GOSI before / after 3 Jul 2024). If blank, the Date of Joining is used. **Fill it in for nationals who were insured before joining you.** |
| **Exclude from Social Insurance / Exempt from Gratuity** | Exceptions for individual employees |
| **Residence / National ID No.** | Emirates ID, Iqama or National ID, QID, Civil ID, CPR or Resident Card. Needed for WPS files in Qatar, Oman, KSA, Kuwait and Bahrain. |
| **WPS Person ID / Labour Card No.** | UAE: the 14-digit MOHRE personal number |
| **Bank Routing / Agent Code, Bank Short Name / BIC** | Used in WPS files. The IBAN is taken from the employee's standard **IBAN** field. |
| **Air Ticket Every (Months), Ticket Value, Destination** | The contractual home-leave ticket, for example every 12 or 24 months, and the fare for one entitlement (employee and covered family). Leave **Every** at 0 if there is none. |
| **Last Ticket Taken On** | Update it when the employee uses a ticket: the accrual starts again from this date. If blank, the Date of Joining is used. |
| **Monthly In-Kind Benefits** | Value of benefits that are not on the payslip, such as housing the employer provides. Added to the leave wage where the country rule has **Include In-Kind Benefits in Leave Wage** ticked. |
| **Reduced Ramadan Hours** | Ticked by default. Inside the Ramadan dates, overtime for these employees is checked against the Ramadan working day. Untick it where the law limits Ramadan hours to Muslims (for example KSA) and the employee is not covered. |

![Employee – air ticket and Ramadan](screenshots/21-employee-air-ticket.png)

**Service certificate:** on an Employee, click **Print** and choose **Service Certificate English Arabic**. It
shows the dates of service, period, job title, last gross salary and reason for leaving, in English and Arabic
(UAE Art. 13, KSA Art. 64: on request, free of charge). Before the relieving date is set it prints as an
**Employment Certificate**.

![Service certificate](screenshots/25-service-certificate.png)

### Disciplinary actions

Record each case as a **GCC Disciplinary Action** (**Employees & Documents › Disciplinary Action**): the violation,
when it was discovered, when the employee was charged in writing, when the investigation ended, the employee's
defence and the penalty. The form shows the **Charge Deadline** and **Penalty Deadline** from the country rule and
warns as soon as a limit is broken. Submitting is blocked when:

- the employee was charged after the charge deadline, or the penalty was decided after the penalty deadline;
- a penalty other than a written notice is decided without a written charge and a completed investigation;
- fines in the same month would exceed the monthly cap.

For a submitted **Fine**, click **Create Fine Deduction** to deduct the days' wage (gross pay / 30) through an
Additional Salary in that month. Open cases and their deadlines appear in the Compliance Calendar.

![Disciplinary action](screenshots/24-disciplinary-action.png)

---

## 4. Compliance documents and expiry reminders

Record every document with an expiry date as an **Employee Compliance Document**: passport, residence
visa, Emirates ID, Iqama, QID, Civil ID, CPR, resident card, work permit, labour card, health insurance,
ILOE subscription, employment contract and so on.

**To add a document:** go to **Compliance Document › Add**, choose the employee and the **Document Type**
(the list only shows types for the employee's country plus general ones), then enter the number, issue
date and expiry date, and attach a scan.

The **Status** updates every day:

| Status | Meaning |
| --- | --- |
| Valid | More than the reminder window away from expiry |
| Expiring Soon | Within the longest reminder window (for example 60 days) |
| Expired | The expiry date has passed |
| No Expiry | The document type has no expiry |
| Inactive | Replaced by a newer document |

![Compliance documents list](screenshots/07-compliance-documents.png)

**Renewing:** open the old document and click **Renew**. Enter the new number and dates. When you save, the
older document of the same type is marked **Inactive** automatically.

**Reminders:** every day the app e-mails the employee, everyone with the notify role and the extra
address on each reminder day (for example 60, 30 and 7 days before expiry, and on the expiry date). A
document type can have its own reminder days.

**Costs:** enter the **Annual Cost** of a document, for example the health insurance premium or the permit
renewal fee. It shows as the renewal cost in **Expiring Employee Documents** and is added to the **Government
Fees Forecast**, so insurance and permit costs are budgeted with the government fees. For health insurance,
also enter the **Insurance Class / Plan** (for example a CCHI class in KSA or a DHA / DOH plan in the UAE) and the
number of **Dependants Covered**; include their cost in the Annual Cost.

**Hijri expiry:** each document also shows its expiry in Hijri. For a Saudi Iqama, type the Hijri date
(for example 1448-03-15) into *Expiry Date (Hijri)* with the Gregorian date empty and it is converted. The
conversion uses the tabular calendar and can differ by a day or two from Umm al-Qura, so check it against the card.

![Hijri expiry date on a compliance document](screenshots/28-document-hijri-expiry.png)

![Hijri expiry on a compliance document](screenshots/28-document-hijri-expiry.png)

**Mandatory documents:** each document type can be mandatory for Nationals, Expatriates or everyone.
Use the **Expiring Employee Documents** report with *Show = Missing Mandatory Documents* to find gaps.

---

## 5. Monthly payroll and social insurance

Run payroll in Frappe HR as usual: create a **Payroll Entry**, get employees, create and submit the salary slips.

### What the app adds to each salary slip

**Social insurance.** Every draft salary slip gets the employee's share of social insurance as a
deduction. The **Social Insurance (GCC)** section on the *Net Pay Info* tab shows:

- the scheme (GOSI, GPSSA, GRSIA, PIFSS, SIO, SPF)
- the employee's nationality category
- the contributory wage (after the floor and ceiling)
- the employee and employer contributions
- a breakdown by contribution, for example annuities, unemployment and hazards

The employer share is not a deduction. It is recorded on the slip for reporting and accruals.

![Salary slip – Social Insurance section](screenshots/09-salary-slip-social-insurance.png)

**Compliance warnings.** When a slip is saved the app checks:

- **Minimum wage** for the employee's category (for example Emiratis AED 6,000, Omanis OMR 325 with at
  least OMR 225 basic, Qatar QAR 1,000 basic, Kuwait KWD 75)
- **Deduction limit** (Qatar and KSA: deductions other than social insurance above 50% of gross pay)

Breaches show as a message and in **Compliance Warnings** on the slip. A minimum-wage rule set to *Block*
stops the slip from being saved.

**Compliance exceptions.** When a minimum-wage block, deduction limit or overtime limit has to be accepted, an HR
User drafts a **GCC Compliance Exception** (employee, check, dates, reason) and an HR Manager submits it. While it
is approved, a *Block* for that check becomes a warning that names the exception, and the warning stays on the
Salary Slip (*Compliance Warnings*) as evidence. The document history shows who submitted it and when.

![GCC Compliance Exception](screenshots/27-compliance-exception.png)

![GCC Compliance Exception](screenshots/27-compliance-exception.png)

**DIFC DEWS.** Tick *DIFC DEWS Member* on the Employee (GCC Compliance tab). The UAE rule's two *DIFC DEWS*
contribution rows then record the employer share on each Salary Slip: 5.83% of basic wage for the first 5 years of
service and 8.33% after. The country's pension wage limits do not apply. Check with DIFCA who is covered.
Gratuity for a DEWS member counts service only before 1 Feb 2020, when DEWS replaced it (DIFC freezes that amount
on the January 2020 basic wage; the app uses the last wage, so compare).

### Sick leave across pay tiers

Sick leave is paid in tiers (for example KSA: 30 days full pay, 60 days at 75%, 30 days unpaid). Allocate the paid
tiers to employees as usual. For a long sick leave, open a new **Leave Application**, choose the first sick leave
type and the dates, and click **Split into Sick Leave Tiers** (you don't need to save it first). The app creates one
draft application per tier, using each tier's remaining balance in order, so the right pay applies to every day.

### Printing payslips in English and Arabic

On a salary slip, click **Print** and choose the **Salary Slip English Arabic** format. Each component shows its
**Name in Arabic** from the Salary Component, the net pay is written out in Arabic words, and social insurance shares are listed when they apply.

![English / Arabic payslip](screenshots/20-payslip-english-arabic.png)

### Overtime

The app prices overtime from **hours** and checks the legal limits.

**Entering overtime (Frappe HR 15 and 16):**

1. Create an **Additional Salary** for the employee with your overtime earning component (for example *Overtime*) and the payroll date.
2. Open **Overtime Hours (GCC)** and enter the **Overtime Hours**, the **Overtime Type** (Normal, Night, Rest Day or Public Holiday) and the **Days Worked** the hours were spread over.
3. Save. The **Amount** is calculated and the **Calculation** field shows how, for example
   `8 h normal overtime x 30.026 (24.021 hourly basic x 1.25)`.

The hourly wage is the monthly wage ÷ 30 ÷ normal daily hours. Each country rule says what overtime is priced on:

| Priced on | Countries | How |
| --- | --- | --- |
| Basic | UAE, Qatar, Bahrain, Oman | hourly basic × multiplier |
| Gross | Kuwait | hourly gross wage × multiplier |
| Gross + premium on basic | Saudi Arabia | hourly gross wage + premium (for example 50%) on the hourly basic |

**Overtime Slips (Frappe HR 16):** HRMS can create Overtime Slips from attendance. The app checks every slip
against the same limits when it is saved. On the GCC Country Rule, click **Create Overtime Types** to set
up a *Normal* and a *Night* overtime type with the country's multipliers and daily limit. First set the
**Overtime Earning Component** in GCC HR Settings.

> **Notes on HRMS Overtime Slips.** HRMS works out the hourly rate itself (monthly components ÷ payment days ÷
> standard working hours), so its amounts can differ slightly from the Additional Salary method (÷ 30 days).
> For Saudi Arabia, HRMS Overtime Types cannot pay the wage plus a premium on basic; the button refuses, so
> enter Saudi overtime as hours on an Additional Salary.

**Limits:**

| Limit | Defaults |
| --- | --- |
| Overtime hours per day | UAE, Qatar, Kuwait, Bahrain 2 h; Oman 4 h |
| Total hours per day (normal + overtime) | Qatar and Bahrain 10 h; Oman 12 h |
| Overtime hours per year | Kuwait 180 h; Saudi Arabia 720 h |

Hours from both Additional Salary and Overtime Slips count towards the yearly total. When a limit is exceeded
the app shows a warning; set **GCC HR Settings › When Overtime Exceeds the Legal Limit = Block** to refuse
the entry instead. The **Overtime Compliance** report lists each employee's hours by month, the busiest day,
hours so far this year and any breach.

![Overtime Compliance report](screenshots/17-report-overtime-compliance.png)

> Night hours: the app cannot tell from hours alone whether work was at night. Choose the **Night** type for
> hours worked in the country's night window (shown on the country rule, for example 22:00–04:00 in the UAE).

---

## 6. WPS salary files

Each month, after the salary slips are submitted, create the salary file your bank or ministry needs.

**To create the file:**

1. Open the submitted **Payroll Entry** and click **Create › WPS Salary File**, or create a new **WPS Payroll File**.
2. Check the **Company**, period and **File Format**. The format comes from the country rule; leave it empty to use that default.
3. Check the **Employer / Payer** details (they come from the company).
4. Click **Get Salary Slips**. One row per employee is filled in with IDs, bank details and amounts.
5. Click **Generate File**. The app checks the data first, for example missing IBANs or IDs, a 13-digit UAE employer ID, or a Qatar basic salary of 0. Errors are listed at the top of the form. Correct the employee or company records, click **Get Salary Slips** again, then **Generate File** again.
6. Download the attached file and upload it to your bank or portal.
7. Click **Mark as Submitted**. This records the submission date.

![WPS Payroll File](screenshots/10-wps-payroll-file.png)

### File formats

| Country | Format | Notes |
| --- | --- | --- |
| UAE | **UAE SIF** | EDR line per employee; EVP line for variable pay (untick **Include EVP Lines** if your bank rejects them); SCR control line last |
| Saudi Arabia | **Saudi Mudad CSV** | Upload in Mudad within 30 days |
| Qatar | **Qatar SIF** (V1) | Housing, food, transport and overtime columns; a deduction reason code when there are deductions |
| Oman | **Oman WPS CSV** | 3-decimal amounts; file names numbered `_001`, `_002` for files made on the same day |
| Bahrain | **Bahrain LMRA Excel** | LMRA's own template, uploaded in the LMRA portal (EMS) by the Wages Responsible Person; deductions are netted from Fixed Salary |
| UAE | **ADCB PROCash SIF** | The UAE SIF for ADCB ProCash, following ADCB's WPS File Creation guides: the SCR ends with the company's ADCB IBAN (enter it as *Employer IBAN*), the employer routing code must be ADCB's 600310101, currency AED only, and a numeric account or salary card number is padded to 23 digits. |
| Kuwait | **Kuwait Bank Salary Excel** | ABK's bulk salary sheet. Press *Validate the Input Data* in ABK's template to get the Hash Total. Other banks: use *Custom Bank Layout*. |
| Any | **Custom Bank Layout** | Set *File Format* to this on the GCC Country Rule, then press *Import Bank Columns from Template* and upload the salary template your bank gave you (Excel or CSV). Each header is matched to a value (IBAN, net pay, civil ID ...); check the ones left as *Fixed Value*. One row per employee, no header block. Amounts have 3 decimals for KWD, BHD and OMR. |
| Any | **Generic Bank CSV** | A simple file for banks without a WPS format |

![Custom Bank Layout columns on the GCC Country Rule](screenshots/29-custom-bank-layout.png)

![Custom Bank Layout columns on a GCC Country Rule](screenshots/29-custom-bank-layout.png)

**EVP columns.** Set a Salary Component's *Variable Pay Type* to Housing, Conveyance, Medical, Annual Passage, Overtime or Leave Encashment and its amount goes in that EVP column; anything else is *Other*. The columns always add up to the variable pay on the EDR line.

**Checks before a UAE or ADCB SIF is built.** An AE IBAN must pass the check-digit test (payroll card and other account numbers of up to 23 letters or digits are accepted), spaces and lower case in an IBAN are cleaned up, the employer reference has at most 35 characters, unpaid leave days must fit the period, and each pay period must lie in the salary month with the right number of days. Amounts are rounded half-up. To pay someone outside the file, tick *Exclude from WPS Files* on the Employee (WPS & Identity); *Get Salary Slips* then skips them.

### Deadlines

Each file shows a **Due Date** and a **Status**:

| Status | Meaning |
| --- | --- |
| Generated | File made, not yet marked as submitted |
| Submitted | Marked as submitted on or before the due date |
| Submitted Late | Marked as submitted after the due date |
| Overdue | Not submitted and the due date has passed |

Default deadlines: UAE the 1st of the next month (and at least 85% of wages through WPS), Qatar 7 days,
Oman 3 days, Kuwait the 5th, Saudi Arabia 30 days, Bahrain the end of the next month. HR gets an e-mail
a few days before a deadline and again when a file is overdue. The **WPS Compliance Status** report shows
every month and company at a glance (see chapter 8).

---

## 7. End of service and gratuity

When an employee leaves, calculate the end-of-service gratuity with a **GCC Gratuity Calculation**.

**To calculate gratuity:**

1. Go to **End of Service › Gratuity Calculation › Add**.
2. Choose the **Employee**. The **Last Working Day** is filled in from the employee's relieving date, if set.
3. Choose the **Separation Reason**:

   | Reason | Effect |
   | --- | --- |
   | Termination by Employer, End of Fixed-Term Contract, Retirement, Death, Disability | Full gratuity |
   | Resignation | Reduced where the law says so: KSA 0 / ⅓ / ⅔ / full by service; Kuwait 0 / ½ / ⅔ / full |
   | Resignation – Statutory Exception (Full Entitlement) | Full gratuity for legal exceptions (for example KSA Art. 87) |
   | Resignation without Required Notice | Forfeits gratuity where the law says so (Qatar); otherwise treated as Resignation |
   | Dismissal – Gratuity Forfeited | No gratuity |

4. Keep **Wage Source = Last Salary Slip**. Choose *Manual* only to enter the monthly wage yourself.
5. Save. The app shows the calculation (see below).

![Gratuity calculation](screenshots/08-gratuity-calculation.png)

**What the calculation shows:**

- **Service**: total days, unpaid leave days (from approved leave without pay; you can edit them), eligible days and years
- **Breakdown** by slab (for example 21 days a year for the first 5 years, then 30 days in the UAE), the gross amount, any cap, the entitlement factor and the **Gratuity Payable**
- **Statutory Notice** (days) for this separation reason, length of service and pay basis
- **Final Settlement Due By**: the date the final settlement must be paid (for example 14 days in the UAE; 1 or 2 weeks in KSA)

Messages at the top explain the result, for example "Resignation after 4.59 years: 0.3333 of entitlement"
or "Not covered: employee category is Nationals".

**To pay the gratuity:** submit the calculation and click **Create Additional Salary**. The amount is paid
through the employee's final salary slip, or through Frappe HR's **Full and Final Statement**.

**Final settlement in one click:** on a submitted calculation, click **Create Full and Final Statement**. The app
sets the employee's relieving date if it is empty and creates the statement with Frappe HR's outstanding items, and
fills in:

- **Gratuity**: this calculation's amount, unless you already paid it through **Create Additional Salary**
- **Leave Encashment**: the unused annual leave at the last working day, valued like the leave provision
- **Air Ticket**: the ticket value earned since the last ticket (change it if the contract pays the actual fare)

Settle each row as usual. Until a statement is submitted, the **Final Settlement Due By** date appears in the
Compliance Calendar.

**Printing:** use the **Gratuity Settlement English Arabic** print format for a bilingual settlement with a line for
the employee's signature.

> **Bahrain:** for expatriates, the employer pays only service before 1 March 2024. The SIO pays later
> service, funded by the monthly end-of-service contribution. The calculation counts service up to that
> date automatically.

---

## 8. Reports

All reports are under **GCC HR Compliance › Reports**.

| Report | Use it for |
| --- | --- |
| **Compliance Calendar** | Everything due in a date range: document expiries, contract ends, probation ends, WPS deadlines, air tickets due, final settlements due, disciplinary deadlines, holiday dates to confirm, holiday lists ending and Ramadan. Negative *Days Left* means overdue. |
| **Working Hours Compliance** | From submitted Attendance, per employee and week: hours, overtime above the legal week, days over the daily maximum, Ramadan days over the reduced hours, and runs of 7 or more days without a rest day. |
| **Leave and Air Ticket Provision** | Annual leave earned and not yet taken, and air tickets earned, per employee, with the change since the previous month end. Leave is valued on the rule's **Leave Wage Components** (the gratuity wage base if empty) divided by the days-in-month divisor. Leave given up front for a whole year counts only the part earned so far, so the provision builds up month by month. Unpaid leave does not earn air ticket value. **Make Journal Entry** books the change as a draft Journal Entry. |
| **WPS Compliance Status** | Each company and month: WPS file, due date, submission date, days late, share of wages covered, status |
| **Gratuity Provision** | Gratuity owed to every active employee at a date, and the change since the previous month end. **Make Journal Entry** books the change as a draft Journal Entry (expense / provision accounts chosen per company; defaults from GCC HR Settings). |
| **Nationalization Ratio** | Nationals counted against the target by company, branch, department or designation (profession quotas), with nationals still needed and an estimated penalty |
| **Nationalization Cost Planner** | Enter the monthly cost of one national. For each company below target it compares hiring the nationals still needed with the estimated monthly penalty and shows the break-even cost per hire. Government fees are not part of the comparison. |
| **Social Insurance Contribution Register** | Contributory wage and employee / employer contributions per salary slip. Choose a company and click **Download Filing File** for a CSV to upload or key in on the authority's portal. To match the authority's template, download it from the portal, open the GCC Country Rule and click **Import Filing Columns from Template** (Excel or CSV): the app reads the header row, sets the file type and guesses each column's value in English or Arabic. Check the guesses and pick a value for any column it lists as unmatched. You can also edit the columns by hand under **Social Insurance / Pension › Filing File**: choose **CSV** or **Excel** and list the **Filing File Columns** in the template's order: the header text, and which value goes in it (insurance number, ID, wage, shares, period as YYYY-MM or MM/YYYY, or a fixed value). If the table is empty, a standard layout is used. GOSI and SPF calculate contributions themselves from the wages registered on their portals and issue a monthly invoice: use the file to check that invoice and to spot wages that need updating. |
| **Expiring Employee Documents** | Documents expiring within a number of days, or mandatory documents that are missing |
| **Government Fees Forecast** | Monthly and yearly cost of government fees (KSA expatriate levy, Bahrain LMRA fees) by company. Choose a company and click **Make Journal Entry** to book one month of fees as a draft Journal Entry. |
| **Overtime Compliance** | Overtime hours per employee and month against the daily, total-daily and annual limits |
| **Omani Increment Planner** | Statutory annual increments for Omanis (2–5% of basic by appraisal score). Create the new salary structure assignments from this list. |

![Nationalization Cost Planner report](screenshots/26-report-nationalization-cost-planner.png)

![Compliance Calendar report](screenshots/18-report-compliance-calendar.png)

![Working Hours Compliance report](screenshots/23-report-working-hours.png)

**Inspection pack:** on a **Company**, click **GCC HR Compliance › Download Inspection Pack** for one PDF with the
employer details, headcount by category, registered contracts, health insurance cover (insured, not insured,
dependants and yearly cost), open disciplinary cases and the latest WPS, nationalisation, document, overtime and
working-time reports, ready for a labour inspection. Headings and column names are in English and Arabic.

![Leave and Air Ticket Provision report](screenshots/19-report-leave-air-ticket-provision.png)

![Filing File columns on the GCC Country Rule](screenshots/22-country-rule-filing-file.png)

![WPS Compliance Status report](screenshots/11-report-wps-compliance.png)

![Nationalization Ratio report](screenshots/12-report-nationalization.png)

![Nationalization Cost Planner report](screenshots/26-report-nationalization-cost-planner.png)

**How nationals are counted.** A national counts as one, unless the country rule says otherwise:

- **Saudi Arabia**: by GOSI wage. Full count from SAR 4,000 (5,000 from 25 Apr 2027, 6,000 from 25 Apr 2028), half below that, none under SAR 3,000. Part-timers count half. Saudis without a registered Qiwa contract don't count.
- **UAE**: Emiratis paid below AED 6,000 don't count from 1 July 2026.

The UAE target follows the half-yearly deadlines (9% by 30 June 2026, 10% by 31 December 2026) with a
penalty estimate of AED 10,000 a month for each missing Emirati.

![Gratuity Provision report](screenshots/13-report-gratuity-provision.png)

![Expiring Employee Documents report](screenshots/14-report-expiring-documents.png)

![Government Fees Forecast report](screenshots/15-report-government-fees.png)

---

## 9. Country quick reference

These are the defaults shipped with the app, checked in November–December 2026. Your GCC Country Rule may differ.

| | UAE | Saudi Arabia | Qatar | Kuwait | Bahrain | Oman |
| --- | --- | --- | --- | --- | --- | --- |
| **Gratuity covers** | Expatriates | All employees | Expatriates | All employees | Expatriates (service before Mar 2024) | Expatriates |
| **Gratuity** | 21 days/yr (first 5 yrs), then 30; cap 24 months; min 1 yr | 15 days/yr (first 5), then 30; resignation reductions | 21 days/yr; min 1 yr | 15 days/yr (first 5), then 30; cap 18 months; resignation reductions | 15 days/yr (first 3), then 30 | 30 days/yr |
| **Social insurance (nationals)** | GPSSA 5% or 11% / 12.5–15% | GOSI 9.75% or 10.75% / 11.75–12.75% | GRSIA 7% / 14% | PIFSS 8% + 2.5% / 11.5% | SIO 8% / 18% (2026) | SPF 8% / 14.5% |
| **Expatriates** | none | 2% hazards (employer) | none | none | 1% / 3% injury + 4.2–8.4% end of service | 2% (employer) |
| **WPS format** | UAE SIF | Mudad CSV | Qatar SIF | Bank Excel (ABK) | LMRA Excel | Oman WPS CSV |
| **WPS deadline** | 1st of next month | 30 days | 7 days | 5th of next month | end of next month | 3 days |
| **Notice (employer / employee)** | 30 / 30 days | 60 / 30 days | 1 month, 2 after 2 yrs | 3 months (1 month non-monthly) | 30 days | 30 days (15 non-monthly) |
| **Max probation** | 6 months | 180 days | 6 months | 100 working days | 3 months | 3 months (2 non-monthly) |
| **Minimum wage** | Emiratis AED 6,000 | – | QAR 1,000 basic | KWD 75 | – | Omanis OMR 325 (225 basic) |

---

## 10. Keeping the rules up to date

- **Laws change.** When a rate or rule changes, edit the **GCC Country Rule**. For a dated change, add a
  new contribution row with **Effective From** and close the old row with **Effective Till**, so earlier
  months still calculate correctly.
- **App updates** may ship new defaults. They are applied by `bench migrate`. Your own settings are kept:
  wage component lists, deduction components, leave policies and profession quotas.
- **Before going live** and after every update, compare one salary slip and one gratuity calculation per
  country against your advisor's figures.

---

## 11. Troubleshooting

| Problem | What to do |
| --- | --- |
| No social insurance on a salary slip | Check that the employee's **Nationality** is set, that the GCC Country Rule has **Contributory Wage Components** and deduction components, and that *Apply Social Insurance in Salary Slips* is ticked in GCC HR Settings. Then save the draft slip again. |
| The wrong rate (old law or new law) | Set the employee's **Social Insurance Registration Date**. |
| A gratuity calculation says "No submitted Salary Slip found" | Submit a salary slip for the employee first, or choose **Wage Source = Manual** and enter the monthly wage. |
| "Set the Base Wage Components…" | Add the gratuity wage components on the country rule's *End of Service Gratuity* tab. |
| The WPS file won't generate | Read the messages at the top of the form, fix the employee or company records, click **Get Salary Slips**, then **Generate File** again. |
| Overtime amount not calculated | The employee needs a submitted salary slip (the wage comes from it), and **Overtime Hours** must be filled in. |
| Overtime entry refused | It is over a legal limit and GCC HR Settings is set to *Block*. Check the hours, or use *Warn* if your advisor approves. |
| A WPS file shows **Overdue** | Submit the file to your bank or portal, then click **Mark as Submitted**. |
| A country's rule or documents are missing | Save the company with its GCC country set, or click **Sync Countries with Companies** in GCC HR Settings. |
| Arabic labels do not show | Set the user's *Language* to Arabic, then run `bench clear-cache` and reload. |
| A minimum-wage or overtime block must be accepted | Create a *GCC Compliance Exception* and have an HR Manager submit it (see chapter 5). |
| Reminder e-mails aren't arriving | Check that reminders are on in GCC HR Settings, an outgoing e-mail account is set up, and the scheduler is running. |

---

© 2026 Matiyas Solutions LLP · GCC HR Compliance v0.9
