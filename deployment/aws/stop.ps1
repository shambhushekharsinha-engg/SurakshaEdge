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

Write-Host "Account : $($identity.Account)"
Write-Host "Region  : $Region"
Write-Host "Instance: $($instance.InstanceId) ($($instance.InstanceType))"
Write-Host "State   : $($instance.State.Name)"

$confirm = Read-Host "Type STOP to stop $InstanceId"
if ($confirm -ne "STOP") {
    Write-Host "Aborted. No AWS resources changed."
    exit 0
}

aws ec2 stop-instances --instance-ids $InstanceId --region $Region | Out-Null
Write-Host "Waiting for $InstanceId to stop..."
aws ec2 wait instance-stopped --instance-ids $InstanceId --region $Region
Write-Host "Instance $InstanceId is STOPPED."
Write-Host "Note: Attached EBS volumes and allocated Elastic/Public IPv4 addresses may continue incurring small charges until released."
aws ec2 describe-volumes --filters "Name=attachment.instance-id,Values=$InstanceId" --region $Region --query "Volumes[*].{VolumeId:VolumeId,SizeGiB:Size,Type:VolumeType}" --output table
