param([Parameter(Mandatory = $true)][string]$Image, [string]$Language = "en-US")
# Windows built-in OCR (Windows.Media.Ocr) on one or more PNGs (paths separated by |). Prints a JSON array, one object per image: image
# size and lines with word boxes. Called by backend/ocr.py with files it rendered itself; it reads nothing else and
# writes nothing.
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq "AsTask" -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language($Language)))
if ($null -eq $engine) { throw "OCR language $Language is not installed" }
$results = @()
foreach ($path in ($Image -split '\|')) {
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $lines = @()
        foreach ($line in $result.Lines) {
            $words = @()
            foreach ($w in $line.Words) {
                $r = $w.BoundingRect
                $words += @{ text = $w.Text; x = [math]::Round($r.X, 1); y = [math]::Round($r.Y, 1);
                             w = [math]::Round($r.Width, 1); h = [math]::Round($r.Height, 1) }
            }
            $lines += @{ text = $line.Text; words = $words }
        }
        $results += @{ width = $bitmap.PixelWidth; height = $bitmap.PixelHeight; lines = $lines }
    }
    finally { $stream.Dispose() }
}
ConvertTo-Json -InputObject @($results) -Depth 7 -Compress
