#!/usr/bin/env bash
# Build, push, and deploy the Sainapsis Orders Lambda to AWS.
#
# Two-stage workflow because Lambda can't be created without the image
# already in ECR:
#   1. Apply only the ECR repository.
#   2. Build + tag + push the image.
#   3. Apply everything else.
#
# Usage:
#   ./deploy.sh                  # uses tag 'latest'
#   ./deploy.sh v0.4.0           # custom tag

set -euo pipefail

cd "$(dirname "$0")"

TAG="${1:-latest}"

echo "==> Step 1/4: terraform init"
terraform init -upgrade

echo "==> Step 2/4: create ECR repository"
terraform apply -auto-approve -target=aws_ecr_repository.lambda -var="image_tag=${TAG}"

# Get account ID and region from AWS CLI (Terraform outputs aren't all set after a targeted apply)
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region || echo "us-east-1")
ECR_URL=$(terraform output -raw ecr_repository_url)
IMAGE_URI="${ECR_URL}:${TAG}"
ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"

echo "==> Step 3/4: build and push image"
echo "    Image: ${IMAGE_URI}"

cd ..  # project root for docker build
aws ecr get-login-password --region "${REGION}" \
  | docker login --username AWS --password-stdin "${ECR_REGISTRY}"

# --provenance=false and --sbom=false disable BuildKit's attestation
# manifests, which AWS Lambda's container runtime does not support and
# would otherwise fail with "image manifest ... media type ... is not
# supported". --push uploads to ECR in the same step.
docker buildx build \
  --platform linux/amd64 \
  --provenance=false \
  --sbom=false \
  -f Dockerfile.lambda \
  -t "${IMAGE_URI}" \
  --push \
  .

echo "==> Step 4/5: full terraform apply"
cd infra
terraform apply -auto-approve -var="image_tag=${TAG}"

# Terraform tracks image_uri (the tag string), not the digest behind it.
# When the tag is reused (e.g. :latest), Terraform sees no diff and Lambda
# never reloads the new image. This step forces Lambda to pull the digest
# currently pointed to by the tag, so a fresh push is always picked up.
echo "==> Step 5/5: refresh Lambda image"
LAMBDA_NAME=$(terraform output -raw lambda_function_name)
aws lambda update-function-code \
  --function-name "${LAMBDA_NAME}" \
  --image-uri "${IMAGE_URI}" \
  --region "${REGION}" \
  --no-cli-pager \
  --output text > /dev/null

# Wait until Lambda finishes pulling the new image so the deploy is
# observable from the API immediately after the script returns.
aws lambda wait function-updated \
  --function-name "${LAMBDA_NAME}" \
  --region "${REGION}"

echo ""
echo "✅ Deployed."
echo ""
echo "API URL: $(terraform output -raw api_url)"
echo ""
echo "Test it:"
echo "  curl \$(terraform output -raw api_url)/health"