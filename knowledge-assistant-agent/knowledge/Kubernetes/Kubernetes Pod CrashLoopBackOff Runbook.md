# Kubernetes Pod CrashLoopBackOff Runbook
## DevOps Platform Engineering Incident Response

If an infrastructure microservice container fails to launch and enters a persistent CrashLoopBackOff status, follow these diagnostic steps:
1. Get pod logs to inspect stderr and stacktraces:
```bash
kubectl logs <pod-name> -n production --previous
```
2. Describe pod configuration to inspect environment variables and resource limits:
```bash
kubectl describe pod <pod-name> -n production
```
3. If a CPU/Memory limit threshold has been exceeded (OOMKilled), scale up resources:
```bash
kubectl edit deployment <deployment-name> -n production
```
