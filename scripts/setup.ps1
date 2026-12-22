$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (!(Test-Path .venv\Scripts\python.exe)) {
    python -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install uv==0.14.0
if ($LASTEXITCODE) { throw 'uv setup failed' }
.\.venv\Scripts\uv.exe sync --locked --inexact
if ($LASTEXITCODE) { throw 'Dependency sync failed' }

function Get-FencedArtifact($Url, $Target, $Digest) {
    if (!(Test-Path -LiteralPath $Target)) {
        curl.exe -fSL --retry 2 -o "$Target.part" $Url
        if ($LASTEXITCODE) { throw "Download failed for $Target" }
        if ((Get-FileHash -LiteralPath "$Target.part").Hash -ne $Digest) { throw "Invalid checksum for $Target" }
        Move-Item -LiteralPath "$Target.part" -Destination $Target
    } elseif ((Get-FileHash -LiteralPath $Target).Hash -ne $Digest) {
        throw "Unexpected local file $Target"
    }
}

New-Item -ItemType Directory -Force -Path models,.tools | Out-Null
Get-FencedArtifact 'https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf' 'models/Qwen3-4B-Q4_K_M.gguf' '7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
$files = @{
    'cudart-llama-bin-win-cuda-13.5-x64.zip' = 'c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba'
    'llama-b13534-bin-win-cuda-13.5-x64.zip' = '0b8e07ecd13ea16965eed28c49157b12471da048ca92e5aff4c82456acfb2c9a'
}
foreach ($file in $files.Keys) {
    Get-FencedArtifact "https://github.com/ggml-org/llama.cpp/releases/download/b13534/$file" ".tools/$file" $files[$file]
    tar.exe -xf ".tools/$file" -C .tools
    if ($LASTEXITCODE) { throw "Extraction failed for $file" }
}
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.pilot
