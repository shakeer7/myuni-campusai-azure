# ==============================================================================
# CampusAI: Automated Azure Infrastructure Provisioner (Terraform)
# ==============================================================================
param(
    [string]$SubscriptionId = $env:AZURE_SUBSCRIPTION_ID,
    [string]$Location = "centralindia",
    [string]$Environment = "dev"
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CampusAI: Azure Infrastructure Provisioning (Terraform)" -ForegroundColor Cyan
Write-Host "Services: ACR, Storage Blob, Key Vault, PostgreSQL (pgvector), Identity, Container Apps / AKS" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan

if (-not (Get-Command az -ErrorAction SilentlyContinue)) {
    Write-Error "Azure CLI (az) is not installed or not in PATH."
    exit 1
}

if (-not (Get-Command terraform -ErrorAction SilentlyContinue)) {
    Write-Error "Terraform is not installed or not in PATH."
    exit 1
}

if (-not $SubscriptionId) {
    $SubscriptionId = (az account show --query id -o tsv).Trim()
}

Write-Host "Target Subscription : $SubscriptionId" -ForegroundColor Yellow
Write-Host "Target Location     : $Location" -ForegroundColor Yellow
Write-Host "Target Environment  : $Environment" -ForegroundColor Yellow

$TerraformDir = Join-Path $PSScriptRoot "..\infrastructure\terraform-azure"
Push-Location $TerraformDir
try {
    Write-Host "`nStep 1: Initializing Terraform..." -ForegroundColor Yellow
    terraform init

    Write-Host "`nStep 2: Planning Azure base infrastructure..." -ForegroundColor Yellow
    terraform plan `
        -var "subscription_id=$SubscriptionId" `
        -var "location=$Location" `
        -var "environment=$Environment" `
        -out "campusai_azure.tfplan"

    $confirm = Read-Host "`nApply this Terraform plan to Azure subscription '$SubscriptionId'? (y/n)"
    if ($confirm -eq "y" -or $confirm -eq "Y") {
        terraform apply "campusai_azure.tfplan"

        $rg = terraform output -raw resource_group_name
        $acr = terraform output -raw acr_login_server
        $pg = terraform output -raw postgres_fqdn
        $st = terraform output -raw storage_account_name
        $kv = terraform output -raw key_vault_uri

        Write-Host "`nAzure Base Infrastructure Provisioned!" -ForegroundColor Green
        Write-Host "  Resource Group  : $rg"
        Write-Host "  ACR Login Server: $acr"
        Write-Host "  PostgreSQL FQDN : $pg"
        Write-Host "  Storage Account : $st"
        Write-Host "  Key Vault URI   : $kv"
        Write-Host "`nNext: configure ADO pipeline variables (acrName, resourceGroupName) and run azure-pipelines.yml." -ForegroundColor Cyan
    } else {
        Write-Host "Cancelled. No Azure resources were modified." -ForegroundColor Yellow
    }
} finally {
    Pop-Location
}
