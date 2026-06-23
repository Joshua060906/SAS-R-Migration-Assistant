/* ========================================= */
/* MACRO WITH WHERE FILTER */
/* ========================================= */

%macro adults(table);

proc sql;

create table adults as

select *

from &table

where age >= 18;

quit;

%mend;


/* ========================================= */
/* DATA STEP + RETAIN */
/* ========================================= */

data sales_running;

set sales;

retain total;

total + amount;

run;


/* ========================================= */
/* PROC SORT */
/* ========================================= */

proc sort data=sales_running;

by amount;

run;


/* ========================================= */
/* PROC MEANS */
/* ========================================= */

proc means data=sales_running;

var amount revenue profit;

run;


/* ========================================= */
/* PROC FREQ */
/* ========================================= */

proc freq data=customers;

tables gender;

run;


/* ========================================= */
/* PROC SQL WHERE */
/* ========================================= */

proc sql;

create table active_customers as

select *

from customers

where status = 'ACTIVE';

quit;


/* ========================================= */
/* PROC SQL GROUP BY */
/* ========================================= */

proc sql;

create table revenue_summary as

select region,
       sum(revenue) as total_revenue

from sales

group by region;

quit;


/* ========================================= */
/* PROC SQL JOIN */
/* ========================================= */

proc sql;

create table customer_orders as

select *

from customers c

left join orders o

on c.customer_id = o.customer_id;

quit;


/* ========================================= */
/* ARRAY */
/* ========================================= */

data scores;

set students;

array marks math science english;

do i = 1 to 3;
    marks(i) = marks(i) + 5;
end;

run;


/* ========================================= */
/* MACRO WITH PROC MEANS */
/* ========================================= */

%macro revenue_stats(table);

proc means data=&table;

var revenue;

run;

%mend;


/* ========================================= */
/* MACRO WITH JOIN */
/* ========================================= */

%macro customer_join(table);

proc sql;

create table result as

select *

from &table c

left join orders o

on c.customer_id = o.customer_id;

quit;

%mend;


/* ========================================= */
/* MACRO CALLS */
/* ========================================= */

%adults(customers);

%revenue_stats(sales);

%customer_join(customers);


/* ========================================= */
/* UNSUPPORTED FEATURE */
/* ========================================= */

proc report data=sales;
run;