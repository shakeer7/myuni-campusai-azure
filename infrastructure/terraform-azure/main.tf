# Master Azure Terraform Entrypoint for CampusAI
# Provisions: Resource Group, VNet, ACR, Storage (Blob), Key Vault, PostgreSQL Flexible Server (pgvector),
# Managed Identity, optional Azure OpenAI / AI Services, Container Apps, and optional AKS with Workload Identity.

data "azurerm_client_config" "current" {}

resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

locals {
  name_prefix = "${var.project_prefix}-${var.environment}"
  tags = {
    project     = "CampusAI"
    environment = var.environment
    managed_by  = "terraform"
    vcs         = "azure-devops"
  }
}

resource "azurerm_resource_group" "main" {
  name     = "${local.name_prefix}-rg"
  location = var.location
  tags     = local.tags
}

module "networking" {
  source              = "./modules/networking"
  name_prefix         = local.name_prefix
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

module "acr" {
  source              = "./modules/acr"
  name                = "${var.project_prefix}${var.environment}acr${random_string.suffix.result}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

module "storage" {
  source               = "./modules/storage"
  storage_account_name = "${var.project_prefix}${var.environment}st${random_string.suffix.result}"
  container_name       = "academic-documents"
  location             = azurerm_resource_group.main.location
  resource_group_name  = azurerm_resource_group.main.name
  tags                 = local.tags
}

module "key_vault" {
  source              = "./modules/key_vault"
  name                = "${var.project_prefix}-${var.environment}-kv-${random_string.suffix.result}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tenant_id           = data.azurerm_client_config.current.tenant_id
  admin_object_id     = data.azurerm_client_config.current.object_id
  tags                = local.tags
}

module "postgresql_pgvector" {
  source              = "./modules/postgresql_pgvector"
  name                = "${local.name_prefix}-pg-${random_string.suffix.result}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku_name            = var.db_sku_name
  storage_mb          = var.db_storage_mb
  db_name             = var.db_name
  admin_username      = var.db_admin_username
  admin_password      = module.key_vault.db_password
  tags                = local.tags
}

module "identity" {
  source              = "./modules/identity"
  name                = "${local.name_prefix}-app-id"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  acr_id              = module.acr.id
  storage_account_id  = module.storage.storage_account_id
  key_vault_id        = module.key_vault.id
  tags                = local.tags
}

module "azure_openai" {
  count               = var.enable_azure_openai ? 1 : 0
  source              = "./modules/azure_openai"
  name                = "${local.name_prefix}-aoai-${random_string.suffix.result}"
  location            = var.azure_openai_location
  resource_group_name = azurerm_resource_group.main.name
  chat_deployment     = var.azure_openai_chat_deployment
  embedding_deployment = var.azure_openai_embedding_deployment
  principal_id        = module.identity.principal_id
  tags                = local.tags
}

module "ai_services" {
  count               = var.enable_ai_services ? 1 : 0
  source              = "./modules/ai_services"
  name_prefix         = local.name_prefix
  suffix              = random_string.suffix.result
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

module "container_apps" {
  count                     = var.enable_container_apps ? 1 : 0
  source                    = "./modules/container_apps"
  name_prefix               = local.name_prefix
  location                  = azurerm_resource_group.main.location
  resource_group_name       = azurerm_resource_group.main.name
  environment               = var.environment
  subnet_id                 = module.networking.container_apps_subnet_id
  acr_login_server          = module.acr.login_server
  identity_id               = module.identity.id
  identity_client_id        = module.identity.client_id
  storage_account_name      = module.storage.storage_account_name
  storage_container_name    = module.storage.container_name
  key_vault_uri             = module.key_vault.vault_uri
  postgres_fqdn             = module.postgresql_pgvector.fqdn
  db_name                   = var.db_name
  db_username               = var.db_admin_username
  db_password               = module.key_vault.db_password
  jwt_secret                = module.key_vault.jwt_secret
  mcp_api_key               = module.key_vault.mcp_api_key
  azure_openai_endpoint     = var.enable_azure_openai ? module.azure_openai[0].endpoint : ""
  azure_openai_chat_model   = var.azure_openai_chat_deployment
  azure_openai_embed_model  = var.azure_openai_embedding_deployment
  azure_mock_fallback       = var.azure_mock_fallback
  backend_image             = var.backend_image != "" ? var.backend_image : "${module.acr.login_server}/campusai-backend:latest"
  frontend_image            = var.frontend_image != "" ? var.frontend_image : "${module.acr.login_server}/campusai-frontend:latest"
  mcp_image                 = var.mcp_image != "" ? var.mcp_image : "${module.acr.login_server}/campusai-mcp:latest"
  tags                      = local.tags
  depends_on                = [module.identity, module.postgresql_pgvector, module.storage, module.key_vault]
}

module "aks" {
  count               = var.enable_aks ? 1 : 0
  source              = "./modules/aks"
  cluster_name        = "${local.name_prefix}-aks"
  dns_prefix          = "${local.name_prefix}-aks"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  subnet_id           = module.networking.aks_subnet_id
  node_count          = var.aks_node_count
  vm_size             = var.aks_vm_size
  acr_id              = module.acr.id
  app_identity_id     = module.identity.id
  tags                = local.tags
}
