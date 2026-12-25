# CampusAI: Production-Grade Agentic College Assistant (Azure + ADO)
> Built with Next.js, FastAPI, Azure OpenAI, Azure AI Translator & Speech, Azure Blob Storage, Azure Key Vault, Ollama, LangGraph, and Azure Database for PostgreSQL Flexible Server (pgvector).

## Cloud & DevOps Stack
- **Source & CI/CD**: Azure DevOps (`https://dev.azure.com/shakeer0848/campx/_git/campx`) with `azure-pipelines.yml` and `azure-pipelines-aks.yml`
- **Infrastructure as Code**: Modular Terraform (`infrastructure/terraform-azure/`) for Resource Group, VNet, ACR, Key Vault, Storage Account, PostgreSQL Flexible Server (pgvector), Managed Identity, optional Azure OpenAI / AI Services, Container Apps, and optional AKS with Workload Identity
- **Compute**: Azure Container Apps (serverless) or Azure Kubernetes Service (AKS) via Helm (`helm/campusai/values-azure.yaml`) & ArgoCD (`gitops/argocd/`)
- **AI & Knowledge**: Azure OpenAI (`gpt-4o`, `gpt-4o-mini` failover, `text-embedding-3-small` 1024-dim), Azure AI Translator, Azure AI Speech, and local Ollama fallback

## Quick Start (Local)
1. Copy `.env.example` to `.env` (defaults to `AZURE_MOCK_FALLBACK=true` for zero-friction local runs).
2. Run tests:
   ```powershell
   backend\.venv\Scripts\python.exe -m pytest backend\tests -q
   ```
3. Or start the full local stack with Docker Compose:
   ```powershell
   docker compose up --build
   ```

## Azure Provisioning & Deployment
- See [Azure Deployment Guide](docs/deployment/azure-deployment-guide.md)
- See [Azure DevOps Pipelines Guide](docs/deployment/ado-pipelines-guide.md)
- See [System Design](docs/architecture/system-design.md)
