$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$projectPython = Join-Path (Get-Location) '.venv-build\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    py -3.12 -m venv .venv-build
    if ($LASTEXITCODE -ne 0) { throw 'Instale Python 3.12 com o launcher py.' }
}
& $projectPython -m pip install 'flet[all]==1.1.2'
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependências.' }
& $projectPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Testes falharam.' }
New-Item -ItemType Directory -Force '.toolchain' | Out-Null
$nativeArchive = Join-Path (Get-Location) '.toolchain\llama-b12244-android.tar.gz'
if (-not (Test-Path -LiteralPath $nativeArchive)) {
    $nativeUrl = 'https://github.com/ggml-org/llama.cpp/releases/download/b12244/llama-b12244-bin-android-arm64.tar.gz'
    $partialArchive = "$nativeArchive.part"
    curl.exe --fail --location --silent --show-error --retry 2 -o $partialArchive $nativeUrl
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao baixar o motor Android.' }
    Move-Item -LiteralPath $partialArchive -Destination $nativeArchive
}
$localFlutter = Join-Path (Get-Location) '.toolchain\flutter\bin'
if (Test-Path -LiteralPath (Join-Path $localFlutter 'flutter.bat')) {
    $env:PATH = "$localFlutter;$env:PATH"
}
& $projectPython scripts\build-embedded.py --yes --log-format plain -o build\apk-simple
if ($LASTEXITCODE -ne 0) { throw 'Build falhou. Veja requisitos e diagnóstico em README.md.' }
Write-Host 'APK em build\apk-simple. Teste no celular antes de distribuir.'
