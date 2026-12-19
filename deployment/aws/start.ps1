param(
    [Parameter(Mandatory = $true)]
    [string]$InstanceId,
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    Write-Error "AWS CLI not found. Install AWS CLI v2 before running this script."
}

$identity = aws sts get-caller-identity --output json | ConvertFrom-Json
$instance = aws ec2 describe-instances --instance-ids $InstanceId --region $Region --query "Reservations[0].Instances[0]" --output json | ConvertFrom-Json

if (-not $instance) {
    Write-Error "Instance $InstanceId not found in $Region. Review deployment/aws/README.md to launch manually; this script never creates instances."
}

Write-Host "Account : $($identity.Account)"
Write-Host "Region  : $Region"
Write-Host "Instance: $($instance.InstanceId) ($($instance.InstanceType))"
Write-Host "State   : $($instance.State.Name)"

if ($instance.InstanceType -ne "t3.medium") {
    Write-Warning "Expected t3.medium (CPU demo-only). Current type is $($instance.InstanceType). GPU/upgrades require separate approval."
}

$confirm = Read-Host "Type START to start $InstanceId"
if ($confirm -ne "START") {
    Write-Host "Aborted. No AWS resources changed."
    exit 0
}

aws ec2 start-instances --instance-ids $InstanceId --region $Region | Out-Null
Write-Host "Waiting for $InstanceId to enter running state..."
aws ec2 wait instance-running --instance-ids $InstanceId --region $Region
Write-Host "Instance $InstanceId is running. Remember to run stop.ps1 immediately after your demo."
