variable "name_prefix" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "environment" { type = string }
variable "subnet_id" { type = string }
variable "acr_login_server" { type = string }
variable "identity_id" { type = string }
variable "identity_client_id" { type = string }
variable "storage_account_name" { type = string }
variable "storage_container_name" { type = string }
variable "key_vault_uri" { type = string }
variable "postgres_fqdn" { type = string }
variable "db_name" { type = string }
variable "db_username" { type = string }
variable "db_password" {
  type      = string
  sensitive = true
}
variable "jwt_secret" {
  type      = string
  sensitive = true
}
variable "mcp_api_key" {
  type      = string
  sensitive = true
}
variable "azure_openai_endpoint" { type = string }
variable "azure_openai_chat_model" { type = string }
variable "azure_openai_embed_model" { type = string }
variable "azure_mock_fallback" { type = string }
variable "backend_image" { type = string }
variable "frontend_image" { type = string }
variable "mcp_image" { type = string }
variable "tags" { type = map(string) }

locals {
  database_url = "postgresql+psycopg://${var.db_username}:${urlencode(var.db_password)}@${var.postgres_fqdn}:5432/${var.db_name}?sslmode=require"
}

resource "azurerm_log_analytics_workspace" "main" {
  name                = "${var.name_prefix}-law"
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = var.tags
}

resource "azurerm_container_app_environment" "main" {
  name                       = "${var.name_prefix}-cae"
  location                   = var.location
  resource_group_name        = var.resource_group_name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  infrastructure_subnet_id   = var.subnet_id
  tags                       = var.tags
}

resource "azurerm_container_app" "backend" {
  name                         = "${var.name_prefix}-backend"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"
  tags                         = var.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [var.identity_id]
  }

  registry {
    server   = var.acr_login_server
    identity = var.identity_id
  }

  secret {
    name  = "database-url"
    value = local.database_url
  }

  secret {
    name  = "jwt-secret"
    value = var.jwt_secret
  }

  secret {
    name  = "mcp-api-key"
    value = var.mcp_api_key
  }

  template {
    min_replicas = 1
    max_replicas = 4

    container {
      name   = "backend"
      image  = var.backend_image
      cpu    = 0.5
      memory = "1Gi"

      env {
        name  = "ENVIRONMENT"
        value = var.environment
      }
      env {
        name  = "CLOUD_PROVIDER"
        value = "azure"
      }
      env {
        name  = "LLM_PROVIDER"
        value = "azure_openai"
      }
      env {
        name  = "AZURE_LOCATION"
        value = var.location
      }
      env {
        name  = "AZURE_CLIENT_ID"
        value = var.identity_client_id
      }
      env {
        name  = "AZURE_OPENAI_ENDPOINT"
        value = var.azure_openai_endpoint
      }
      env {
        name  = "AZURE_OPENAI_CHAT_DEPLOYMENT"
        value = var.azure_openai_chat_model
      }
      env {
        name  = "AZURE_OPENAI_EMBEDDING_DEPLOYMENT"
        value = var.azure_openai_embed_model
      }
      env {
        name  = "AZURE_MOCK_FALLBACK"
        value = var.azure_mock_fallback
      }
      env {
        name  = "AZURE_STORAGE_ACCOUNT_NAME"
        value = var.storage_account_name
      }
      env {
        name  = "AZURE_STORAGE_CONTAINER_DOCUMENTS"
        value = var.storage_container_name
      }
      env {
        name  = "AZURE_KEY_VAULT_ENABLED"
        value = "true"
      }
      env {
        name  = "AZURE_KEY_VAULT_URL"
        value = var.key_vault_uri
      }
      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "JWT_SECRET_KEY"
        secret_name = "jwt-secret"
      }
      env {
        name        = "MCP_API_KEY"
        secret_name = "mcp-api-key"
      }
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

resource "azurerm_container_app" "mcp" {
  name                         = "${var.name_prefix}-mcp"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"
  tags                         = var.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [var.identity_id]
  }

  registry {
    server   = var.acr_login_server
    identity = var.identity_id
  }

  secret {
    name  = "database-url"
    value = local.database_url
  }

  secret {
    name  = "mcp-api-key"
    value = var.mcp_api_key
  }

  template {
    min_replicas = 1
    max_replicas = 2

    container {
      name   = "mcp"
      image  = var.mcp_image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "MCP_API_KEY"
        secret_name = "mcp-api-key"
      }
    }
  }

  ingress {
    external_enabled = false
    target_port      = 8001
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

resource "azurerm_container_app" "frontend" {
  name                         = "${var.name_prefix}-frontend"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"
  tags                         = var.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [var.identity_id]
  }

  registry {
    server   = var.acr_login_server
    identity = var.identity_id
  }

  template {
    min_replicas = 1
    max_replicas = 3

    container {
      name   = "frontend"
      image  = var.frontend_image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "BACKEND_INTERNAL_URL"
        value = "https://${azurerm_container_app.backend.ingress[0].fqdn}"
      }
      env {
        name  = "NEXT_PUBLIC_API_URL"
        value = "https://${azurerm_container_app.backend.ingress[0].fqdn}"
      }
    }
  }

  ingress {
    external_enabled = true
    target_port      = 3000
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

output "backend_url" { value = "https://${azurerm_container_app.backend.ingress[0].fqdn}" }
output "frontend_url" { value = "https://${azurerm_container_app.frontend.ingress[0].fqdn}" }
