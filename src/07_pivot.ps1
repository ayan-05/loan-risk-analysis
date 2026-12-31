# Step 5b. Opens the workbook in Excel itself, adds a real PivotTable, recalculates and saves.
# Needs Windows + Excel. Without Excel, build the PivotTable by hand: see docs/EXCEL_GUIDE.md.
$ErrorActionPreference = "Stop"
$path = (Resolve-Path (Join-Path $PSScriptRoot "..\excel\emi_calculator.xlsx")).Path
# Excel cannot open very long paths, so work on a copy in the temp folder
$tmp = Join-Path $env:TEMP ("emi_" + [guid]::NewGuid().ToString("N") + ".xlsx")
Copy-Item -LiteralPath $path $tmp
$xl = New-Object -ComObject Excel.Application
try {
    $xl.Visible = $false; $xl.DisplayAlerts = $false
    $wb = $xl.Workbooks.Open($tmp)
    $data = $wb.Worksheets.Item("LoanSummary")
    $sheet = $wb.Worksheets.Add([Type]::Missing, $data); $sheet.Name = "Pivot"
    $src = "LoanSummary!" + $data.UsedRange.Address($true, $true, -4150)      # -4150 = R1C1 style
    $cache = $wb.PivotCaches().Create(1, $src)
    $pt = $cache.CreatePivotTable("Pivot!R6C1", "GradePivot")
    $pt.PivotFields("grade").Orientation = 1                                   # 1 = rows
    foreach ($f in "term", "issue_year") { $pt.PivotFields($f).Orientation = 3 }   # 3 = filter
    [void]$pt.CalculatedFields().Add("default_rate", "=defaults/loans", $true)
    [void]$pt.CalculatedFields().Add("lost_share", "=principal_lost/amount_lent", $true)
    foreach ($v in @(@("loans","Number of loans","#,##0"), @("defaults","Number of defaults","#,##0"), @("default_rate","Default rate","0.0%"),
                     @("amount_lent","Amount lent ($)","#,##0"), @("lost_share","Principal lost / lent","0.0%"))) {
        $d = $pt.AddDataField($pt.PivotFields($v[0]), $v[1], -4157); $d.NumberFormat = $v[2]     # -4157 = Sum
    }
    $sheet.Range("A1").Value2 = "Loan summary by grade (use the filters for term and year)"
    $sheet.Range("A1").Font.Bold = $true; $sheet.Range("A1").Font.Size = 14
    $sheet.Range("A2").Value2 = "Default rate is a calculated field: total defaults / total loans. Averaging the row rates would be wrong."
    $sheet.Cells.Font.Name = "Arial"; [void]$sheet.Columns("A:F").AutoFit()
    $sheet.Columns("A").ColumnWidth = 16
    $xl.CalculateFull()
    $wb.Worksheets.Item("Calculator").Activate()
    $wb.RemovePersonalInformation = $true                                      # do not store the user name in the file
    $wb.Save(); $wb.Close($false)
    Copy-Item $tmp -Destination $path -Force
    Write-Output "PivotTable added and workbook recalculated in Excel"
} finally {
    $xl.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($xl)
    if (Test-Path $tmp) { Remove-Item $tmp }
}
