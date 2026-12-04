# MFT Inbound Data Flows Incident Runbook
## Category: File Transfer Failures and Blackouts
1. When a file transmission fails or triggers a Blackout alert in Specsavers SRE MFT systems, execute the following steps:
    1. Open the MFT Inbound Data Flows section in the Oracle Estate portal.
    2. Check the configuration of the MFT inbound data flows to ensure they are correctly set up for the Non-Prod environments.
    3. Confirm that the correct file paths and destinations are configured for each flow.

2. Use the following command to list all MFT Inbound Data Flows to identify the specific one that is causing issues:
```bash
az ams dataflow list --resource-group ams-prod-rg --mft-instance mft-prod-01
```

3. If you need to inspect a specific MFT Inbound Data Flow, use the following command to get detailed information about it:
```bash
az ams dataflow show --resource-group ams-prod-rg --mft-instance mft-prod-01 --data-flow-name inbound_feed_customer
```

4. If you are encountering issues with a specific MFT Inbound Data Flow, you can attempt to update it using the following command:
```bash
az ams dataflow update --resource-group ams-prod-rg --mft-instance mft-prod-01 --data-flow-name inbound_feed_customer --set properties.status=active
```
