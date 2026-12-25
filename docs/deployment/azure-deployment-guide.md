# CampusAI Azure Deployment Guide

This guide deploys CampusAI to Microsoft Azure using Terraform (`infrastructure/terraform-azure/`) and Azure DevOps Pipelines.

## Prerequisites
1. Azure CLI logged in (`az login`)
2. Terraform `>= 1.6.0`
3. Access to the Azure DevOps repository: `https://dev.azure.com/shakeer0848/campx/_git/campx`

## Phase 1: Provision Base Infrastructure
```powershell
.\scripts\provision_azure_infra.ps1 -Location centralindia -Environment dev
```
This creates:
- Resource Group (`campusai-dev-rg`)
- Virtual Network with Container Apps & AKS subnets
- Azure Container Registry (ACR)
- Azure Storage Account + private `academic-documents` Blob container
- Azure Key Vault (with auto-generated `db-password`, `jwt-secret`, `mcp-api-key`)
- Azure Database for PostgreSQL Flexible Server 16 with `VECTOR` (`pgvector`) extension enabled
- User-Assigned Managed Identity with `AcrPull`, `Storage Blob Data Contributor`, and `Key Vault Secrets User`

Optional flags in `terraform.tfvars`:
- `enable_azure_openai = true` (provisions Azure OpenAI `gpt-4o` & `text-embedding-3-small`)
- `enable_ai_services = true` (provisions Azure AI Translator & Speech F0 tiers)

## Phase 2: Build & Push Images via Azure DevOps
Configure your ADO pipeline variables (`acrName`, `resourceGroupName`) and run `azure-pipelines.yml`.

## Phase 3: Enable Compute
- **Option A — Azure Container Apps (Recommended serverless):** set `enable_container_apps = true` in `terraform.tfvars` and run `terraform apply`.
- **Option B — AKS + Helm:** set `enable_aks = true`, run `terraform apply`, update `helm/campusai/values-azure.yaml` with the outputs, and run `azure-pipelines-aks.yml`.

## Phase 4: Seed Academic Corpus to Azure Blob Storage
```powershell
python scripts/seed_azure_blob_synthetic_data.py --account <STORAGE_ACCOUNT_NAME> --container academic-documents --api-url <BACKEND_URL>
```
