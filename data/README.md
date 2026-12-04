# November 2026 demo data

Upload only `sales-expenses.csv` and `operations-expenses.csv`. The two registers contain five rows each. Names and `example.test` addresses are fictional. Use `expected-november-2026.csv` to check the download. Compare parsed rows by department and category because export row order is unspecified.

| Browser check | Expected |
|---|---:|
| Loaded files | 2 |
| Loaded rows | 10 (5 + 5) |
| Included November approvals | 6 |
| Excluded November drafts | 2 |
| Rows outside November | 2 |
| Aggregate rows | 4 |
| Approved total | EUR 500.00 |

Operations Services is EUR 40.00 + 159.90 = 199.90. Operations Travel is EUR 60.10. Sales Software is EUR 39.75. Sales Travel is EUR 120.00 + 80.25 = 200.25. Operations contributes EUR 260.00 and Sales contributes EUR 240.00.

Check that both November drafts stay out of the totals and that the October draft does not increment the November draft counter. December 1 stays out of the report. The export header is exactly `department,category,total,currency`. Check the downloaded file for absence of employee fields and their values.
