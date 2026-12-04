# Troubleshooting MySQL Master-Slave Replication Desync

## Metadata
- **KB ID**: KB0010203
- **Team**: Database
- **Affected Service**: MySQL High-Availability Clusters (Production Database Layer)

## Symptoms
- Prometheus alert: `mysql_slave_status_slave_io_running` or `mysql_slave_status_slave_sql_running` is OFF.
- Application lag on read-only queries.
- Error in MySQL logs: `Last_IO_Errno: 1236` (Client requested master to start replication from impossible position).

## Root Cause
The replication stream was interrupted due to a network partition or a master binlog purge event, causing the replica to lose its tracking sequence.

## Remediation Steps

### Step 1: Check Replication Status
Log into the slave database server and run the following command to verify the exact error:

mysql -u root -p -e "SHOW SLAVE STATUS\G"

### Step 2: Stop the Replica Thread
STOP SLAVE;

### Step 3: Fetch Current Master Binlog Coordinates
If the transaction loss is minor and binlogs are intact, retrieve the current log file and position from the master database instance:

# Run this on the Master Instance
mysql -u root -p -e "SHOW MASTER STATUS;"

### Step 4: Re-point the Replica to the Active Position
Run these commands on the slave replica instance:
CHANGE MASTER TO
 MASTER_LOG_FILE='mysql-bin.000142',
 MASTER_LOG_POS=1073742;

### Step 5: Restart the Replica and Verify
START SLAVE;
SHOW SLAVE STATUS\G
