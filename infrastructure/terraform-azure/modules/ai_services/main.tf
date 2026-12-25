variable "name_prefix" { type = string }
variable "suffix" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "tags" { type = map(string) }

resource "azurerm_cognitive_account" "translator" {
  name                  = "${var.name_prefix}-translator-${var.suffix}"
  location              = var.location
  resource_group_name   = var.resource_group_name
  kind                  = "TextTranslation"
  sku_name              = "F0"
  custom_subdomain_name = "${var.name_prefix}-translator-${var.suffix}"
  tags                  = var.tags
}

resource "azurerm_cognitive_account" "speech" {
  name                  = "${var.name_prefix}-speech-${var.suffix}"
  location              = var.location
  resource_group_name   = var.resource_group_name
  kind                  = "SpeechServices"
  sku_name              = "F0"
  custom_subdomain_name = "${var.name_prefix}-speech-${var.suffix}"
  tags                  = var.tags
}

output "translator_endpoint" { value = azurerm_cognitive_account.translator.endpoint }
output "speech_endpoint" { value = azurerm_cognitive_account.speech.endpoint }
