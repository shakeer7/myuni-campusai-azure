variable "subscription_id" {
  type        = string
  description = "Azure Subscription ID for CampusAI deployment (defaults to current az login subscription)"
  default     = ""
}

variable "project_prefix" {
  type        = string
  description = "Short lowercase prefix for Azure resource names"
  default     = "campusai"
}

variable "environment" {
  type        = string
  description = "Environment name (dev, staging, prod)"
  default     = "dev"
}

variable "location" {
  type        = string
  description = "Primary Azure region (e.g., centralindia, southindia, eastus)"
  default     = "centralindia"
}

variable "db_sku_name" {
  type        = string
  description = "Azure Database for PostgreSQL Flexible Server SKU (e.g., B_Standard_B1ms for dev, GP_Standard_D2s_v3 for prod)"
  default     = "B_Standard_B1ms"
}

variable "db_storage_mb" {
  type        = number
  description = "PostgreSQL Flexible Server storage size in MB"
  default     = 32768
}

variable "db_name" {
  type        = string
  description = "Initial PostgreSQL database name"
  default     = "campusai_db"
}

variable "db_admin_username" {
  type        = string
  description = "PostgreSQL Flexible Server administrator username"
  default     = "campusai_admin"
}

variable "enable_azure_openai" {
  type        = bool
  description = "Provision Azure OpenAI Service account and chat/embedding deployments (requires subscription approval)"
  default     = false
}

variable "azure_openai_location" {
  type        = string
  description = "Azure region for Azure OpenAI (often eastus, swedencentral, or southindia depending on quota)"
  default     = "eastus"
}

variable "azure_openai_chat_deployment" {
  type        = string
  description = "Azure OpenAI chat deployment name"
  default     = "gpt-4o"
}

variable "azure_openai_embedding_deployment" {
  type        = string
  description = "Azure OpenAI embedding deployment name"
  default     = "text-embedding-3-small"
}

variable "enable_ai_services" {
  type        = bool
  description = "Provision Azure AI Translator and Azure AI Speech accounts"
  default     = false
}

variable "enable_container_apps" {
  type        = bool
  description = "Provision Azure Container Apps Environment and services (enable after images exist in ACR)"
  default     = false
}

variable "enable_aks" {
  type        = bool
  description = "Provision an AKS cluster with OIDC Issuer and Workload Identity for Helm/ArgoCD deployments"
  default     = false
}

variable "aks_node_count" {
  type        = number
  description = "Default AKS system node pool count"
  default     = 2
}

variable "aks_vm_size" {
  type        = string
  description = "VM size for AKS nodes"
  default     = "Standard_B2s"
}

variable "backend_image" {
  type        = string
  description = "ACR image URI for FastAPI backend"
  default     = ""
}

variable "frontend_image" {
  type        = string
  description = "ACR image URI for Next.js frontend"
  default     = ""
}

variable "mcp_image" {
  type        = string
  description = "ACR image URI for MCP server"
  default     = ""
}

variable "azure_mock_fallback" {
  type        = string
  description = "Enable deterministic local AI fallback when Azure OpenAI is disabled"
  default     = "true"
}
