# CampusAI Architecture & Pipeline Diagrams

Mermaid diagrams reflecting the live **Microsoft Azure + AKS + Azure DevOps** deployment of CampusAI.

---

## 1. Azure & AKS Architecture

```mermaid
flowchart TB
    User["Student / Faculty / Admin (Browser)"]
    LB["Azure LoadBalancer (52.172.92.194:80)"]

    subgraph ADO["Azure DevOps (dev.azure.com/shakeer0848/campx)"]
        Repo["Git Repo: campx (main)"]
        Pipe["Pipeline: campusai-aks-deploy"]
        SC["Service Connection: campx-azure-sc"]
    end

    subgraph AKS["AKS Cluster: campusai (RG: test-1, southindia)"]
        subgraph NS["Namespace: campusai (Helm Release)"]
            FE["Frontend Pod (Next.js 14, :3000)"]
            BE["Backend Pod (FastAPI, :8000)"]
            MCP["MCP Server Pod (:8001)"]
            PG["PostgreSQL 17 + pgvector (:5432)"]
            PVC["Azure Disk PVC (managed-csi, 5Gi)"]
            K8sSec["K8s Secret: campusai-azure-secrets"]
            SA["ServiceAccount: campusai-backend-sa"]
        end
    end

    subgraph Infra["Supporting Azure Infra (RG: campusai-dev-rg, centralindia)"]
        ACR["ACR: campusaidevacrj0n3uv.azurecr.io"]
        KV["Key Vault: campusai-dev-kv-j0n3uv"]
        Blob["Blob Storage: campusaidevstj0n3uv (academic-documents)"]
        MI["Managed Identity: campusai-dev-app-id"]
    end

    subgraph AOAI["Azure OpenAI (RG: campusai-dev-rg, swedencentral)"]
        GPT["Deployment: gpt-4o (2024-11-20, 50K TPM)"]
        Emb["Deployment: text-embedding-3-small (1024-dim)"]
    end

    User --> LB --> FE
    FE -->|"/api/* proxy"| BE
    BE --> PG
    MCP --> PG
    PG --- PVC
    BE --> Blob
    BE --> KV
    BE --> GPT
    BE --> Emb
    SA -.->|"Workload Identity"| MI
    MI -.->|"Storage / Key Vault / OpenAI RBAC"| Blob
    MI -.-> KV
    MI -.-> GPT
    AKS -.->|"AcrPull"| ACR

    Repo --> Pipe
    Pipe --> SC
    SC -->|"docker build & push"| ACR
    SC -->|"Sync secrets"| KV
    KV -.-> K8sSec
    SC -->|"helm upgrade --install"| NS
```

---

## 2. Azure DevOps CI/CD Pipeline Flow

```mermaid
flowchart LR
    Push["Push / Trigger on main"]
    CI["Stage 1: CI (ubuntu-latest)"]
    Tests["Install deps & run pytest (42/42)"]
    CD["Stage 2: CD (AzureCLI@2)"]
    BlobCheck["Ensure Blob container exists"]
    Build["docker build & push (backend, frontend, mcp)"]
    AKSAuth["az aks get-credentials (campusai)"]
    SecretSync["Sync Key Vault -> K8s secret"]
    Helm["helm upgrade --install (values-azure.yaml)"]
    Verify["kubectl get pods, svc -n campusai"]

    Push --> CI --> Tests --> CD --> BlobCheck --> Build --> AKSAuth --> SecretSync --> Helm --> Verify
```

---

## 3. Live Multi-Tool AI Chat Flow

```mermaid
sequenceDiagram
    actor U as User (EN / HI / TE / Hinglish / Tenglish)
    participant FE as Next.js Frontend
    participant BE as FastAPI Backend
    participant AI as Azure OpenAI (gpt-4o)
    participant Tools as Tool Registry & RBAC
    participant DB as PostgreSQL + pgvector

    U->>FE: Ask question (up to 12-turn history)
    FE->>BE: POST /api/v1/chat (JWT)
    BE->>BE: Detect language & build system prompt
    BE->>AI: Chat Completions + academic tool schemas
    AI-->>BE: Tool call(s) (e.g., get_my_attendance, search_academic_documents)
    BE->>Tools: Execute tools scoped to JWT user
    Tools->>DB: SQL query & hybrid RAG (65% vector + 35% keyword)
    DB-->>Tools: Verified records & cited chunks
    Tools-->>BE: Tool outputs (up to 5 rounds)
    BE->>AI: Send tool outputs for synthesis
    AI-->>BE: Grounded Markdown answer with citations
    BE-->>FE: Response + tools_executed + citations
    FE-->>U: Render formatted reply
```

---

## Related Docs
- [System Design](system-design.md)
- [Azure Deployment Guide](../deployment/azure-deployment-guide.md)
- [ADO Pipelines Guide](../deployment/ado-pipelines-guide.md)
