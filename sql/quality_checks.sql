-- Example warehouse-side checks that mirror the local Python rules.

select 'site_activation_duplicate_key' as check_name, protocol_id, site_id, count(*) as row_count
from bi_stage.site_activation
group by protocol_id, site_id
having count(*) > 1;

select 'site_activation_invalid_status' as check_name, activation_status, count(*) as row_count
from bi_stage.site_activation
where activation_status not in ('Active', 'Pending', 'Delayed', 'Closed')
group by activation_status;

select 'enrollment_missing_activation_protocol' as check_name, e.protocol_id, count(*) as row_count
from bi_stage.enrollment_snapshot e
left join bi_stage.site_activation s
  on e.protocol_id = s.protocol_id
where s.protocol_id is null
group by e.protocol_id;

select 'billing_stale_owner_touch' as check_name, owner, count(*) as stale_reviews
from bi_stage.billing_review_queue
where datediff(day, last_touch_date, current_date) > 21
group by owner;

select 'methodology_not_approved' as check_name, metric_name, definition_owner
from bi_stage.methodology_registry
where approved_for_leadership = false;
