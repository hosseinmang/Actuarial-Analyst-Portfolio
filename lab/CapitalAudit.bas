Attribute VB_Name = "CapitalAudit"
Option Explicit

Public Sub ReviewCapital()
    Dim s As Worksheet, c As Range, margin As Double
    On Error GoTo Failed
    Set s = ThisWorkbook.Worksheets("Capital")
    s.Calculate
    If s.Range("C15").Value2 <> "Complete" Then GoTo Failed
    For Each c In s.Range("C18:C22")
        If Not c.HasFormula Or Not IsNumeric(c.Value2) Then GoTo Failed
    Next c
    margin = s.Range("C7").Value2 * (1 - s.Range("C13").Value2) _
           - s.Range("C9").Value2 * s.Range("C8").Value2 * (1 + s.Range("C14").Value2)
    If Abs(margin - s.Range("C21").Value2) > 0.000001 Then GoTo Failed
    If Abs(Application.Max(0, -margin) - s.Range("C22").Value2) > 0.000001 Then GoTo Failed
    MsgBox "Capital margin and restoration reconcile to the inputs."
    Exit Sub
Failed:
    MsgBox "Review capital inputs and formulas before use.", vbExclamation
End Sub
