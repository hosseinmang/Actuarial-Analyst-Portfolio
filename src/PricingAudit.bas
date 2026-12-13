Attribute VB_Name = "PricingAudit"
Option Explicit
Public Function PricingChecksPass() As Boolean
    'Read-only checks. No saved changes or external calls.
    Dim s As Worksheet, i As Long, j As Long, expected As Double
    On Error GoTo Failed
    Set s = ThisWorkbook.Worksheets("Pricing")
    s.Calculate
    If s.Range("C27").Value2 <> "Complete" Then Err.Raise 5
    If Abs(s.Range("C17").Value2) > 0.000001 Then Err.Raise 5
    For i = 21 To 23
        For j = 3 To 4
            expected = 12 * s.Cells(i, j).Value2 * s.Range("C26").Value2 / s.Cells(i, 2).Value2
            If Not s.Cells(i + 8, j).HasFormula Then Err.Raise 5
            If Abs(s.Cells(i + 8, j).Value2 - expected) > 0.0000001 Then Err.Raise 5
        Next j
    Next i
    PricingChecksPass = True
    Exit Function
Failed:
    PricingChecksPass = False
End Function

Public Sub CheckPricing()
    If PricingChecksPass() Then
        MsgBox "Benefit bridge and six premium ceilings reconcile.", vbInformation
    Else
        MsgBox "Check the Pricing sheet, bridge, collection rate and ceiling formulas.", vbExclamation
    End If
End Sub
