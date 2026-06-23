/***********************************************************************
 * ENTERPRISE TEST FILE: Financial Analytics & HR Reporting System
 * Tests: DATA step, RETAIN, ARRAY, PROC SORT, PROC FREQ, PROC MEANS,
 *        PROC SQL (JOINs, CASE WHEN, HAVING, GROUP BY),
 *        PROC REPORT, ODS, MACROS, PROC REG, PROC LOGISTIC,
 *        PROC TRANSPOSE, PROC IMPORT/EXPORT, PROC SUMMARY
 ***********************************************************************/

/* ============================================================
   SECTION 1: MACRO DEFINITIONS
   ============================================================ */

%MACRO clean_data(dataset=, var=, threshold=0);
    DATA &dataset._clean;
        SET &dataset.;
        IF &var. > &threshold. THEN OUTPUT;
    RUN;
%MEND clean_data;

%MACRO summarize_by_group(indata=, groupvar=, analysisvar=, outdata=);
    PROC MEANS DATA=&indata. NOPRINT;
        CLASS &groupvar.;
        VAR &analysisvar.;
        OUTPUT OUT=&outdata.
               MEAN= STD= MIN= MAX= N=
               / AUTONAME;
    RUN;
%MEND summarize_by_group;

%MACRO risk_flag(score=, cutoff=700);
    %IF &score. >= &cutoff. %THEN %DO;
        LOW_RISK
    %END;
    %ELSE %DO;
        HIGH_RISK
    %END;
%MEND risk_flag;

%LET report_year = 2024;
%LET company     = FinCorp;
%LET threshold   = 50000;


/* ============================================================
   SECTION 2: PROC IMPORT — Load Raw Data
   ============================================================ */

PROC IMPORT DATAFILE='/data/employees.csv'
    OUT=raw_employees
    DBMS=CSV
    REPLACE;
    GETNAMES=YES;
    DATAROW=2;
RUN;

PROC IMPORT DATAFILE='/data/transactions.csv'
    OUT=raw_transactions
    DBMS=CSV
    REPLACE;
    GETNAMES=YES;
RUN;

PROC IMPORT DATAFILE='/data/departments.csv'
    OUT=raw_departments
    DBMS=CSV
    REPLACE;
    GETNAMES=YES;
RUN;


/* ============================================================
   SECTION 3: DATA STEP — Employee Data Cleaning
   ============================================================ */

DATA employees_clean;
    SET raw_employees;

    /* Retain running totals */
    RETAIN total_salary 0 emp_count 0;

    /* Conditional salary band assignment */
    IF salary < 30000 THEN salary_band = 'LOW';
    ELSE IF salary < 60000 THEN salary_band = 'MID';
    ELSE IF salary < 100000 THEN salary_band = 'HIGH';
    ELSE salary_band = 'EXEC';

    /* Bonus calculation */
    IF performance_score >= 90 THEN bonus = salary * 0.20;
    ELSE IF performance_score >= 75 THEN bonus = salary * 0.10;
    ELSE IF performance_score >= 60 THEN bonus = salary * 0.05;
    ELSE bonus = 0;

    total_comp = salary + bonus;

    /* Running counters */
    total_salary + salary;
    emp_count + 1;

    /* Flag long-tenure employees */
    years_tenure = (today() - hire_date) / 365.25;
    IF years_tenure >= 10 THEN senior_flag = 1;
    ELSE senior_flag = 0;

    /* Keep only necessary columns */
    KEEP emp_id dept_id salary bonus total_comp salary_band
         performance_score years_tenure senior_flag hire_date;
RUN;


/* ============================================================
   SECTION 4: ARRAY OPERATIONS — Normalize Score Columns
   ============================================================ */

DATA employees_scored;
    SET employees_clean;

    ARRAY raw_scores{5} score1-score5;
    ARRAY norm_scores{5} norm1-norm5;

    RETAIN min_score 999 max_score 0;

    DO i = 1 TO 5;
        IF raw_scores{i} > max_score THEN max_score = raw_scores{i};
        IF raw_scores{i} < min_score THEN min_score = raw_scores{i};
    END;

    DO i = 1 TO 5;
        IF (max_score - min_score) > 0 THEN
            norm_scores{i} = (raw_scores{i} - min_score) / (max_score - min_score);
        ELSE
            norm_scores{i} = 0;
    END;

    avg_norm_score = MEAN(OF norm1-norm5);

    DROP i min_score max_score;
RUN;


/* ============================================================
   SECTION 5: PROC SORT
   ============================================================ */

PROC SORT DATA=employees_scored OUT=employees_sorted;
    BY dept_id DESCENDING total_comp;
RUN;

PROC SORT DATA=raw_transactions OUT=transactions_sorted;
    BY emp_id transaction_date;
RUN;

PROC SORT DATA=raw_departments OUT=departments_sorted NODUPKEY;
    BY dept_id;
RUN;


/* ============================================================
   SECTION 6: DATA STEP — MERGE
   ============================================================ */

DATA employee_full;
    MERGE employees_sorted (IN=a)
          departments_sorted (IN=b);
    BY dept_id;
    IF a AND b;

    dept_salary_ratio = salary / dept_budget;

    IF dept_salary_ratio > 0.05 THEN budget_flag = 'OVER';
    ELSE budget_flag = 'OK';
RUN;


/* ============================================================
   SECTION 7: PROC SQL — Complex Queries
   ============================================================ */

/* Left Join: Employees with transaction summary */
PROC SQL;
    CREATE TABLE emp_txn_summary AS
    SELECT
        e.emp_id,
        e.dept_id,
        e.salary,
        e.salary_band,
        e.total_comp,
        SUM(t.amount)   AS total_spent,
        COUNT(t.txn_id) AS txn_count,
        AVG(t.amount)   AS avg_txn,
        CASE
            WHEN SUM(t.amount) > 100000 THEN 'HIGH_SPENDER'
            WHEN SUM(t.amount) > 50000  THEN 'MED_SPENDER'
            ELSE                             'LOW_SPENDER'
        END AS spend_category
    FROM employee_full AS e
    LEFT JOIN transactions_sorted AS t
        ON e.emp_id = t.emp_id
    GROUP BY e.emp_id, e.dept_id, e.salary, e.salary_band, e.total_comp
    HAVING COUNT(t.txn_id) > 0
    ORDER BY total_spent DESC;
QUIT;

/* Inner Join: High performers with department info */
PROC SQL;
    CREATE TABLE high_performer_dept AS
    SELECT
        e.emp_id,
        e.performance_score,
        e.salary_band,
        d.dept_name,
        d.dept_budget,
        d.location,
        CASE
            WHEN e.performance_score >= 90 THEN 'STAR'
            WHEN e.performance_score >= 75 THEN 'SOLID'
            ELSE 'DEVELOPING'
        END AS perf_tier
    FROM employees_scored AS e
    INNER JOIN raw_departments AS d
        ON e.dept_id = d.dept_id
    WHERE e.performance_score >= 60
    ORDER BY e.performance_score DESC;
QUIT;

/* Right Join: All departments even without employees */
PROC SQL;
    CREATE TABLE dept_coverage AS
    SELECT
        d.dept_id,
        d.dept_name,
        d.dept_budget,
        COUNT(e.emp_id) AS headcount,
        SUM(e.salary)   AS total_salary_cost,
        CASE
            WHEN COUNT(e.emp_id) = 0 THEN 'VACANT'
            WHEN COUNT(e.emp_id) < 5 THEN 'UNDERSTAFFED'
            ELSE 'STAFFED'
        END AS staffing_status
    FROM employees_clean AS e
    RIGHT JOIN departments_sorted AS d
        ON e.dept_id = d.dept_id
    GROUP BY d.dept_id, d.dept_name, d.dept_budget
    HAVING dept_budget > 0;
QUIT;

/* Subquery with GROUP BY and HAVING */
PROC SQL;
    CREATE TABLE dept_overspend AS
    SELECT
        dept_id,
        SUM(total_comp) AS dept_total_comp,
        AVG(salary)     AS dept_avg_salary,
        COUNT(*)        AS emp_count
    FROM employee_full
    GROUP BY dept_id
    HAVING SUM(total_comp) > &threshold.;
QUIT;


/* ============================================================
   SECTION 8: PROC FREQ
   ============================================================ */

PROC FREQ DATA=employee_full;
    TABLES salary_band * dept_id / CHISQ;
    TABLES senior_flag / NOCUM;
    TABLES spend_category / OUT=freq_spend;
RUN;


/* ============================================================
   SECTION 9: PROC MEANS
   ============================================================ */

PROC MEANS DATA=emp_txn_summary N MEAN STD MIN MAX MEDIAN;
    CLASS salary_band;
    VAR salary total_comp total_spent avg_txn;
    OUTPUT OUT=means_output
           MEAN=mean_salary mean_comp mean_spent mean_avg_txn
           STD=std_salary std_comp std_spent std_avg_txn
           N=n_salary;
RUN;


/* ============================================================
   SECTION 10: PROC SUMMARY
   ============================================================ */

PROC SUMMARY DATA=employee_full NWAY;
    CLASS dept_id salary_band;
    VAR salary bonus total_comp;
    OUTPUT OUT=dept_summary
           SUM=total_salary total_bonus total_comp_sum
           MEAN=avg_salary avg_bonus avg_comp
           N=headcount;
RUN;


/* ============================================================
   SECTION 11: MACRO CALLS
   ============================================================ */

%clean_data(dataset=emp_txn_summary, var=total_spent, threshold=1000);

%summarize_by_group(
    indata=employee_full,
    groupvar=dept_id,
    analysisvar=salary,
    outdata=dept_salary_summary
);

%summarize_by_group(
    indata=emp_txn_summary,
    groupvar=salary_band,
    analysisvar=total_spent,
    outdata=band_spend_summary
);


/* ============================================================
   SECTION 12: PROC TRANSPOSE
   ============================================================ */

PROC TRANSPOSE DATA=dept_summary
               OUT=dept_summary_wide
               PREFIX=dept_;
    BY dept_id;
    ID salary_band;
    VAR avg_salary;
RUN;


/* ============================================================
   SECTION 13: PROC REG
   ============================================================ */

PROC REG DATA=employee_full;
    MODEL total_comp = salary years_tenure performance_score;
    OUTPUT OUT=reg_output
           PREDICTED=predicted_comp
           RESIDUAL=residual;
RUN;
QUIT;


/* ============================================================
   SECTION 14: PROC LOGISTIC
   ============================================================ */

PROC LOGISTIC DATA=employee_full DESCENDING;
    MODEL senior_flag(EVENT='1') =
          salary performance_score years_tenure;
    OUTPUT OUT=logistic_output
           PREDICTED=prob_senior;
RUN;


/* ============================================================
   SECTION 15: PROC ANOVA
   ============================================================ */

PROC ANOVA DATA=employee_full;
    CLASS salary_band;
    MODEL total_comp = salary_band;
    MEANS salary_band / TUKEY;
RUN;
QUIT;


/* ============================================================
   SECTION 16: ODS — Output Delivery
   ============================================================ */

ODS HTML FILE='/output/financial_report_&report_year..html';

ODS PDF FILE='/output/financial_report_&report_year..pdf'
        STYLE=Journal;

ODS EXCLUDE ALL;

ODS OUTPUT Summary=ods_means_capture;

PROC MEANS DATA=emp_txn_summary;
    VAR total_spent avg_txn;
RUN;

ODS SELECT ALL;

ODS PDF CLOSE;
ODS HTML CLOSE;


/* ============================================================
   SECTION 17: PROC REPORT
   ============================================================ */

ODS HTML FILE='/output/dept_report.html';

PROC REPORT DATA=emp_txn_summary NOWD HEADLINE HEADSKIP;
    COLUMNS dept_id salary_band
            salary total_comp total_spent txn_count spend_category;

    DEFINE dept_id       / GROUP    'Department';
    DEFINE salary_band   / GROUP    'Salary Band';
    DEFINE salary        / ANALYSIS SUM FORMAT=dollar12.2  'Total Salary';
    DEFINE total_comp    / ANALYSIS SUM FORMAT=dollar12.2  'Total Comp';
    DEFINE total_spent   / ANALYSIS SUM FORMAT=dollar12.2  'Total Spent';
    DEFINE txn_count     / ANALYSIS SUM                    'Transactions';
    DEFINE spend_category / DISPLAY                        'Spend Category';

    BREAK AFTER dept_id / SUMMARIZE SKIP;
    RBREAK AFTER / SUMMARIZE DOL;
RUN;

ODS HTML CLOSE;


/* Second PROC REPORT — Performance Dashboard */
PROC REPORT DATA=high_performer_dept NOWD;
    COLUMNS emp_id dept_name perf_tier performance_score salary total_comp;

    DEFINE emp_id           / DISPLAY   'Employee ID';
    DEFINE dept_name        / GROUP     'Department';
    DEFINE perf_tier        / GROUP     'Performance Tier';
    DEFINE performance_score / ANALYSIS MEAN FORMAT=8.1 'Avg Score';
    DEFINE salary           / ANALYSIS  MEAN FORMAT=dollar12.2 'Avg Salary';
    DEFINE total_comp       / ANALYSIS  MEAN FORMAT=dollar12.2 'Avg Total Comp';

    BREAK AFTER perf_tier / SUMMARIZE;
    RBREAK AFTER / SUMMARIZE;
RUN;


/* Third PROC REPORT — ACROSS (pivot by quarter) */
PROC REPORT DATA=dept_summary_wide NOWD;
    COLUMNS dept_id salary_band avg_salary;
    DEFINE dept_id    / GROUP   'Department';
    DEFINE salary_band / ACROSS 'Salary Band';
    DEFINE avg_salary  / ANALYSIS MEAN FORMAT=dollar10.2 'Avg Salary';
RUN;


/* ============================================================
   SECTION 18: PROC EXPORT
   ============================================================ */

PROC EXPORT DATA=emp_txn_summary
    OUTFILE='/output/emp_txn_summary_&report_year..csv'
    DBMS=CSV
    REPLACE;
RUN;

PROC EXPORT DATA=dept_summary
    OUTFILE='/output/dept_summary_&report_year..csv'
    DBMS=CSV
    REPLACE;
RUN;


/* ============================================================
   SECTION 19: UNSUPPORTED — for fallback testing
   ============================================================ */

PROC REPORT DATA=employee_full NOWD;
    COLUMNS emp_id salary total_comp;
    DEFINE emp_id    / DISPLAY 'ID';
    DEFINE salary    / ANALYSIS SUM FORMAT=dollar12.2 'Salary';
    DEFINE total_comp / COMPUTED 'Total';
    COMPUTE total_comp;
        total_comp = salary.sum * 1.15;
    ENDCOMPUTE;
    RBREAK AFTER / SUMMARIZE;
RUN;


/* ============================================================
   END OF ENTERPRISE TEST FILE
   ============================================================ */