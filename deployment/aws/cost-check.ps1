param(
    [double]$HoursPerMonth = 20,
    [double]$HourlyRateUsd = 0.0416,
    [double]$EbsGiB = 20,
    [double]$EbsRatePerGiBMonth = 0.08
)

$computeCost = [math]::Round($HoursPerMonth * $HourlyRateUsd, 2)
$ebsCost = [math]::Round($EbsGiB * $EbsRatePerGiBMonth, 2)
$totalEstimate = [math]::Round($computeCost + $ebsCost, 2)

Write-Host "=== SurakshaEdge AWS Demo Cost ESTIMATE (Not Actual Billing) ==="
Write-Host "Assumed EC2 t3.medium compute ($HoursPerMonth hrs @ `$$HourlyRateUsd/hr): `$$computeCost"
Write-Host "Assumed EBS gp3 storage ($EbsGiB GiB @ `$$EbsRatePerGiBMonth/GiB-mo)   : `$$ebsCost"
Write-Host "Estimated Monthly Total (excl. IPv4/egress/taxes)                : `$$totalEstimate"
Write-Host "Note: Always verify actual credit burn in AWS Billing & Cost Management."
