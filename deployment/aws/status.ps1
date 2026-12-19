param(
    [Parameter(Mandatory = $true)]
    [string]$InstanceId,
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    Write-Error "AWS CLI not found."
}

aws ec2 describe-instances --instance-ids $InstanceId --region $Region --query "Reservations[0].Instances[0].{InstanceId:InstanceId,Type:InstanceType,State:State.Name,PublicIP:PublicIpAddress,LaunchTime:LaunchTime}" --output table
aws ec2 describe-volumes --filters "Name=attachment.instance-id,Values=$InstanceId" --region $Region --query "Volumes[*].{VolumeId:VolumeId,SizeGiB:Size,Type:VolumeType,State:State}" --output table
