proc sql;

create table adults as

select *

from customers

where age >= 18;

quit;