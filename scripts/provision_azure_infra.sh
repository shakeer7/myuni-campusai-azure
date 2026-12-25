#!/usr/bin/env bash
set -euo pipefail

SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-$(az account show --query id -o tsv)}"
LOCATION="${AZURE_LOCATION:-centralindia}"
ENVIRONMENT="${ENVIRONMENT:-dev}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="${SCRIPT_DIR}/../infrastructure/terraform-azure"

echo "=========================================================="
echo "CampusAI: Azure Infrastructure Provisioning (Terraform)"
echo "Subscription : ${SUBSCRIPTION_ID}"
echo "Location     : ${LOCATION}"
echo "Environment  : ${ENVIRONMENT}"
echo "=========================================================="

cd "${TERRAFORM_DIR}"
terraform init
terraform plan \
  -var="subscription_id=${SUBSCRIPTION_ID}" \
  -var="location=${LOCATION}" \
  -var="environment=${ENVIRONMENT}" \
  -out="campusai_azure.tfplan"

read -rp "Apply this Terraform plan to Azure? (y/n): " CONFIRM
if [[ "${CONFIRM}" == "y" || "${CONFIRM}" == "Y" ]]; then
  terraform apply "campusai_azure.tfplan"
  echo "Azure Base Infrastructure Provisioned!"
  terraform output
else
  echo "Cancelled. No Azure resources were modified."
fi
