output "resource_group_name" {
  description = "Azure Resource Group name"
  value       = azurerm_resource_group.main.name
}

output "location" {
  description = "Primary Azure region"
  value       = azurerm_resource_group.main.location
}

output "acr_name" {
  description = "Azure Container Registry name"
  value       = module.acr.name
}

output "acr_login_server" {
  description = "Azure Container Registry login server"
  value       = module.acr.login_server
}

output "storage_account_name" {
  description = "Azure Storage Account name for academic PDFs"
  value       = module.storage.storage_account_name
}

output "storage_container_name" {
  description = "Azure Blob container name for academic PDFs"
  value       = module.storage.container_name
}

output "key_vault_name" {
  description = "Azure Key Vault name"
  value       = module.key_vault.name
}

output "key_vault_uri" {
  description = "Azure Key Vault URI"
  value       = module.key_vault.vault_uri
}

output "postgres_fqdn" {
  description = "Azure Database for PostgreSQL Flexible Server FQDN"
  value       = module.postgresql_pgvector.fqdn
}

output "app_identity_client_id" {
  description = "User-Assigned Managed Identity client ID for Workload Identity"
  value       = module.identity.client_id
}

output "azure_openai_endpoint" {
  description = "Azure OpenAI endpoint (when enable_azure_openai = true)"
  value       = var.enable_azure_openai ? module.azure_openai[0].endpoint : null
}

output "container_app_backend_url" {
  description = "Azure Container Apps backend FQDN URL (when enable_container_apps = true)"
  value       = var.enable_container_apps ? module.container_apps[0].backend_url : null
}

output "container_app_frontend_url" {
  description = "Azure Container Apps frontend FQDN URL (when enable_container_apps = true)"
  value       = var.enable_container_apps ? module.container_apps[0].frontend_url : null
}

output "aks_cluster_name" {
  description = "AKS cluster name (when enable_aks = true)"
  value       = var.enable_aks ? module.aks[0].cluster_name : null
}
