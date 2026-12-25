# Azure DevOps (ADO) Pipelines Setup Guide

Repository: `https://dev.azure.com/shakeer0848/campx/_git/campx`

## 1. Create an Azure Resource Manager Service Connection
1. Open **Project Settings → Service connections → New service connection → Azure Resource Manager**.
2. Choose **Workload Identity federation (automatic)**.
3. Select subscription `66226bce-f2ad-4896-b2d9-6c0d4249c4c0` and Resource Group `campusai-dev-rg`.
4. Name the service connection `campx-azure-sc` (matches `azureSubscriptionConnection` in both YAML pipelines).

## 2. Create Pipelines from Existing YAML
1. **CI/CD (Container Apps)**: select `azure-pipelines.yml`.
   - Set pipeline variable `acrName` to the `acr_name` Terraform output.
   - Leave `acrName` empty during initial testing to run only the `pytest` CI stage.
2. **CD (AKS + Helm)**: select `azure-pipelines-aks.yml`.
   - Set `acrName`, `aksClusterName`, and `resourceGroupName` from Terraform outputs.

## 3. ArgoCD GitOps (Optional)
Update credentials for `https://dev.azure.com/shakeer0848/campx/_git/campx` in ArgoCD and apply:
```bash
kubectl apply -f gitops/argocd/project.yaml
kubectl apply -f gitops/argocd/application.yaml
```
