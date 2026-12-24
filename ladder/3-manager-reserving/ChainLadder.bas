Attribute VB_Name = "ChainLadder"
Option Explicit

' Chain-ladder and Mack (1993) worksheet functions for a square cumulative triangle.
' Accident years run down, development runs across, and cells below the diagonal are ignored.
'   =CL_Reserve(B5:K14)            total reserve
'   =CL_Reserve(B5:K14, 1.02)      with a tail factor
'   =Mack_SE(B5:K14)               standard error of the total reserve, without tail
' No macro runs by itself. No file, network or registry access.

Private Function Factor(t As Variant, n As Long, k As Long) As Double
    Dim i As Long, top As Double, bottom As Double
    For i = 1 To n - k
        top = top + t(i, k + 1)
        bottom = bottom + t(i, k)
    Next i
    If bottom <= 0 Then Err.Raise 5, , "Development column " & k & " does not sum to a positive amount"
    Factor = top / bottom
End Function

Public Function CL_Reserve(triangle As Range, Optional tail As Double = 1) As Double
    Dim t As Variant, n As Long, i As Long, k As Long
    Dim ultimate As Double, total As Double
    t = triangle.Value
    n = triangle.Rows.Count
    If n <> triangle.Columns.Count Then Err.Raise 5, , "The triangle must be square"
    For i = 1 To n
        ultimate = t(i, n + 1 - i)
        For k = n + 1 - i To n - 1
            ultimate = ultimate * Factor(t, n, k)
        Next k
        total = total + ultimate * tail - t(i, n + 1 - i)
    Next i
    CL_Reserve = total
End Function

Public Function Mack_SE(triangle As Range) As Double
    Dim t As Variant, n As Long, i As Long, j As Long, k As Long
    Dim f() As Double, s2() As Double, col() As Double, c() As Double
    Dim mse As Double, later As Double, a As Double
    t = triangle.Value
    n = triangle.Rows.Count
    ReDim f(1 To n - 1): ReDim s2(1 To n - 1): ReDim col(1 To n - 1): ReDim c(1 To n, 1 To n)

    For k = 1 To n - 1
        f(k) = Factor(t, n, k)
        For i = 1 To n - k
            col(k) = col(k) + t(i, k)
            If k < n - 1 Then s2(k) = s2(k) + t(i, k) * (t(i, k + 1) / t(i, k) - f(k)) ^ 2 / (n - k - 1)
        Next i
    Next k
    ' One ratio cannot show variability, so Mack extrapolates the last variance.
    s2(n - 1) = s2(n - 2) ^ 2 / s2(n - 3)
    If s2(n - 3) < s2(n - 1) Then s2(n - 1) = s2(n - 3)
    If s2(n - 2) < s2(n - 1) Then s2(n - 1) = s2(n - 2)

    For i = 1 To n
        For j = 1 To n
            If j <= n + 1 - i Then c(i, j) = t(i, j) Else c(i, j) = c(i, j - 1) * f(j - 1)
        Next j
    Next i
    For i = n To 2 Step -1
        For k = n + 1 - i To n - 1
            a = s2(k) / f(k) ^ 2
            mse = mse + c(i, n) ^ 2 * a * (1 / c(i, k) + 1 / col(k)) + 2 * c(i, n) * later * a / col(k)
        Next k
        later = later + c(i, n)
    Next i
    Mack_SE = Sqr(mse)
End Function
