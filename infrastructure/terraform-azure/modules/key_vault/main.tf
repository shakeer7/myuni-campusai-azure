variable "name" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "tenant_id" { type = string }
variable "admin_object_id" { type = string }
variable "tags" { type = map(string) }

resource "random_password" "db_password" {
  length           = 24
  special          = true
  override_special = "_-"
}

resource "random_password" "jwt_secret" {
  length  = 48
  special = false
}

resource "random_password" "mcp_api_key" {
  length  = 36
  special = false
}

resource "azurerm_key_vault" "main" {
  name                       = var.name
  location                   = var.location
  resource_group_name        = var.resource_group_name
  tenant_id                  = var.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  soft_delete_retention_days = 7
  purge_protection_enabled   = false
  tags                       = var.tags
}

resource "azurerm_role_assignment" "admin" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = var.admin_object_id
}

resource "azurerm_key_vault_secret" "db_password" {
  name         = "db-password"
  value        = random_password.db_password.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.admin]
}

resource "azurerm_key_vault_secret" "jwt_secret" {
  name         = "jwt-secret"
  value        = random_password.jwt_secret.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.admin]
}

resource "azurerm_key_vault_secret" "mcp_api_key" {
  name         = "mcp-api-key"
  value        = random_password.mcp_api_key.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.admin]
}

output "id" { value = azurerm_key_vault.main.id }
output "name" { value = azurerm_key_vault.main.name }
output "vault_uri" { value = azurerm_key_vault.main.vault_uri }
output "db_password" {
  value     = random_password.db_password.result
  sensitive = true
}
output "jwt_secret" {
  value     = random_password.jwt_secret.result
  sensitive = true
}
output "mcp_api_key" {
  value     = random_password.mcp_api_key.result
  sensitive = true
}
