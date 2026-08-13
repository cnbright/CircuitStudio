$ErrorActionPreference = 'Stop'
$inputDoc = (Get-ChildItem -LiteralPath 'C:\sorce\document_now\circuit_project\exp' -Recurse -File -Filter '*GD25Q40C.docx' | Select-Object -First 1).FullName
$outputPdf = 'C:\sorce\document_now\circuit_project\.codex_flash_report\render_word\flash_report.pdf'
$word = $null
$opened = $null
try {
    Write-Output 'STEP create'
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    Write-Output 'STEP open'
    $opened = $word.Documents.Open($inputDoc, $false, $true)
    Write-Output ("STEP opened pages=" + $opened.ComputeStatistics(2))
    Write-Output 'STEP export'
    $opened.ExportAsFixedFormat($outputPdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    Write-Output 'STEP done'
}
catch {
    Write-Output ("ERROR " + $_.Exception.ToString())
    throw
}
finally {
    Write-Output 'STEP cleanup'
    if ($opened -ne $null) { $opened.Close(0) }
    if ($word -ne $null) { $word.Quit() }
    if ($opened -ne $null) { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($opened) | Out-Null }
    if ($word -ne $null) { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null }
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}
