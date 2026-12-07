"""Project-wide settings shared by SQL and Python code.

Why: the observation window end (decision D-010) was typed into several files.
One value here means the SQL layer and the Python checks cannot drift apart,
and a sensitivity test is a one-line change.

Objective: supports Objective 1 (reliable, reproducible data foundation).
"""

# Last order date included in KPI trends and churn labelling (D-010).
# ISO text, because order_date is stored as ISO text in SQLite.
OBSERVATION_END = "2022-10-31"