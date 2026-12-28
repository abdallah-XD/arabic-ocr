# Reads every PNG of a folder with the OCR that comes with Windows, and writes windows.json next to them. Run it with Windows PowerShell 5.1.
param([Parameter(Mandatory)][string]$Folder)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
[void][Windows.Globalization.Language, Windows.Foundation, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Result($operation, [type]$type) { $task = $asTask.MakeGenericMethod($type).Invoke($null, @($operation)); [void]$task.Wait(); $task.Result }
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('ar-SA'))
if ($null -eq $engine) { throw 'Arabic is not installed for the OCR of Windows.' }
$result = [ordered]@{}
foreach ($picture in Get-ChildItem -LiteralPath $Folder -Filter *.png | Sort-Object Name) {
    $file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($picture.FullName)) ([Windows.Storage.StorageFile])
    $stream = Wait-Result ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Wait-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Wait-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $read = Wait-Result ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $result[$picture.BaseName] = @($read.Lines | ForEach-Object { $_.Text })
    $stream.Dispose()
}
[System.IO.File]::WriteAllText((Join-Path $Folder 'windows.json'), ($result | ConvertTo-Json -Depth 3), [System.Text.UTF8Encoding]::new($false))
"$($result.Count) pictures"
