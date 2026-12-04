# Oracle Database Incident Remediation Runbook
## Issue Category: Oracle Connection Timeout (Error Code: ORA-12170)
If application servers are reporting connection timeouts checking Oracle PROD database instances, execute the following steps:

1. Verify database listener status on the host on Port 1521:
```bash
lsnrctl status
```
2. Check standard port configurations:
| Service Instance | Target Port | Status Check Command |
| :--- | :--- | :--- |
| PROD_ORACLE_DB01 | 1521 | nc -zv dbhost01.acc.corp 1521 |
| UAT_ORACLE_DB02 | 1522 | nc -zv dbhost02.acc.corp 1522 |

3. If the port is unresponsive, perform a restart of the local listener container:
```bash
docker restart oracle-prod-listener
```
