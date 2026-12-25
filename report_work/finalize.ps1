$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$path = Join-Path $root 'output/SSAMS_Project_Report.docx'
$pdf = Join-Path $root 'output/SSAMS_Project_Report.pdf'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $document = $word.Documents.Open($path)
    foreach ($entry in @(
        @{Token='[[TOC]]'; Code='TOC \o "1-3" \h \z \u'},
        @{Token='[[FIGLIST]]'; Code='TOC \t "Figure Caption,1" \h \z'},
        @{Token='[[TABLIST]]'; Code='TOC \t "Table Caption,1" \h \z'}
    )) {
        $range = $document.Content
        $find = $range.Find
        $find.ClearFormatting()
        if (-not $find.Execute($entry.Token)) { throw "Missing field placeholder $($entry.Token)" }
        $range.Text = ''
        $null = $document.Fields.Add($range, -1, $entry.Code, $true)
    }
    foreach ($name in @('TOC 1','TOC 2','TOC 3')) {
        $style = $document.Styles.Item($name)
        $style.ParagraphFormat.SpaceAfter = 2
        $style.ParagraphFormat.LineSpacingRule = 0
    }
    for ($i=0; $i -lt 3; $i++) {
        $null = $document.Fields.Update()
        $document.Repaginate()
    }
    $document.Save()
    $document.ExportAsFixedFormat($pdf, 17)
    Write-Output "Pages: $($document.ComputeStatistics(2))"
    Write-Output "Fields: $($document.Fields.Count)"
    $document.Close()
} finally {
    $word.Quit()
}
