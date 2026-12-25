# CampusAI: Architecture & System Design Specification

CampusAI is a high-availability, agentic college management assistant built for Chaitanya Bharathi Institute of Technology (CBIT) and deployed on **Microsoft Azure** with **Azure DevOps (ADO)**.

---

## 1. Multi-Tier System Topology

```mermaid
graph TB
    subgraph Client ["Client Presentation Tier (Next.js 14)"]
        UI["Tailwind CSS + Lucide Interface"]
        VoiceSTT["Speech-to-Text Input (Azure AI Speech / Web Speech)"]
        VoiceTTS["Text-to-Speech Playback (Azure AI Speech / Web Speech)"]
        ChatDrawer["Streaming Chat Drawer"]
    end

    subgraph Backend ["Application Tier (FastAPI & Python 3.12 on Container Apps / AKS)"]
        Auth["JWT Auth & RBAC Middleware"]
        Router["API Gateway (/students, /faculty, /admin, /chat, /rag)"]
        LangGraph["LangGraph Workflow Engine (Correction Lifecycle)"]
        Tools["Academic Tool Registry (Function Calling)"]
    end

    subgraph AI ["AI & Knowledge Tier (Azure AI)"]
        AzureOpenAI["Azure OpenAI (gpt-4o / gpt-4o-mini failover)"]
        AzureEmbed["Azure OpenAI Embeddings (text-embedding-3-small, 1024-dim)"]
        Multilingual["Multilingual Engine (EN, TE, HI, Tenglish + Azure AI Translator)"]
        Guardrails["Prompt Injection Neutralization"]
    end

    subgraph Data ["Persistence & Security Tier"]
        AzurePG["Azure Database for PostgreSQL Flexible Server + pgvector"]
        Blob["Azure Blob Storage (Academic PDFs)"]
        KeyVault["Azure Key Vault (Managed Identity)"]
        MCP["Model Context Protocol (MCP) FastMCP Server"]
    end

    UI --> Router
    ChatDrawer --> Router
    VoiceSTT --> Router
    VoiceTTS --> Router
    Router --> Auth
    Auth --> LangGraph
    Auth --> Tools
    Tools --> AzurePG
    LangGraph --> AzureOpenAI
    LangGraph --> MCP
    Router --> AzureEmbed
    AzureEmbed --> AzurePG
    Router --> Blob
    Backend --> KeyVault
```

---

## 2. Key Architecture Pillars

### A. Academic Identity & Zero-Trust Session Resolution
All tool handlers resolve the target student or faculty profile directly from the validated JWT token session (`current_user.id`).
- Student A cannot view Student B's grades, fee accounts, or timetable.
- Students cannot invoke faculty approval or rejection tools (HTTP 403 Forbidden).
- Cloud service access uses **User-Assigned Managed Identity** / **AKS Workload Identity** (`DefaultAzureCredential`).

### B. 75% Attendance Mathematical Logic
$$\text{Current Attended } A, \quad \text{Current Total } T, \quad \text{Target } P = 75\%$$

1. **Shortage ($A/T < P/100$):** $x = \left\lceil \frac{P \cdot T - 100 \cdot A}{100 - P} \right\rceil$
2. **Compliant ($A/T \ge P/100$):** $y = \left\lfloor \frac{100 \cdot A - P \cdot T}{P} \right\rfloor$

### C. LangGraph Attendance Correction Workflow
12-step stateful approval flow with human-in-the-loop confirmation, faculty review, official attendance record update, and immutable audit trail in PostgreSQL.

### D. Multilingual Detection & Prompt Routing
Supports English, Telugu (`\u0C00-\u0C7F`), Hindi (`\u0900-\u097F`), Romanized Telugu (Tenglish), and Hinglish via Azure OpenAI, Azure AI Translator, and Azure AI Speech with deterministic local fallbacks.
