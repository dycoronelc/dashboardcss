from __future__ import annotations

from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session


AGGREGATE_DELETE_SQL = """
DELETE FROM analytics.agg_daily_operations
WHERE metric_date BETWEEN :start_date AND :end_date
"""

AGGREGATE_INSERT_SQL = """
INSERT INTO analytics.agg_daily_operations (
  metric_date,
  site_id,
  modality_id,
  patient_class_id,
  study_id,
  equipment_id,
  performed_count,
  reported_count,
  scheduled_count,
  unique_patient_day_count,
  avg_agenda_wait_minutes,
  avg_report_tat_minutes,
  p50_report_tat_minutes,
  p75_report_tat_minutes,
  p90_report_tat_minutes,
  within_sla_count,
  outside_sla_count,
  addendum_count,
  procedure_weight_sum
)
SELECT
  (performed_at AT TIME ZONE 'UTC')::date AS metric_date,
  site_id,
  modality_id,
  patient_class_id,
  study_id,
  equipment_id,
  COUNT(*) FILTER (WHERE performed_at IS NOT NULL),
  COUNT(*) FILTER (WHERE approved_at IS NOT NULL),
  COUNT(*) FILTER (WHERE scheduled_for_at IS NOT NULL),
  NULL,
  ROUND(AVG(agenda_wait_minutes)::numeric, 2),
  ROUND(AVG(report_turnaround_minutes)::numeric, 2),
  ROUND(
    (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY report_turnaround_minutes))::numeric,
    2
  ),
  ROUND(
    (PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY report_turnaround_minutes))::numeric,
    2
  ),
  ROUND(
    (PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY report_turnaround_minutes))::numeric,
    2
  ),
  COUNT(*) FILTER (WHERE within_sla IS TRUE),
  COUNT(*) FILTER (WHERE within_sla IS FALSE),
  COALESCE(SUM(addendum_count), 0),
  ROUND(COALESCE(SUM(procedure_weight), 0)::numeric, 2)
FROM analytics.fact_imaging_study
WHERE performed_at IS NOT NULL
  AND (performed_at AT TIME ZONE 'UTC')::date BETWEEN :start_date AND :end_date
GROUP BY 1, 2, 3, 4, 5, 6
"""


def rebuild_daily_aggregates(db: Session, start_date: date, end_date: date) -> int:
    params = {"start_date": start_date, "end_date": end_date}
    db.execute(text(AGGREGATE_DELETE_SQL), params)
    db.execute(text(AGGREGATE_INSERT_SQL), params)
    count = db.execute(
        text(
            """
            SELECT COUNT(*) FROM analytics.agg_daily_operations
            WHERE metric_date BETWEEN :start_date AND :end_date
            """
        ),
        {"start_date": start_date, "end_date": end_date},
    ).scalar()
    return int(count or 0)
