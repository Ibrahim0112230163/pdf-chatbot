$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot '.env'
$secureKey = Read-Host 'Paste your Groq API key (input is hidden)' -AsSecureString
$keyPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try {
    $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($keyPointer).Trim()
    if ($apiKey -notmatch '^gsk_[A-Za-z0-9_-]+$') {
        throw 'That does not look like a Groq API key. No settings were changed.'
    }
    $settings = [ordered]@{
        ANSWER_MODE = 'openai'
        LLM_BASE_URL = 'https://api.groq.com/openai/v1'
        LLM_MODEL = 'openai/gpt-oss-120b'
        LLM_API_KEY = $apiKey
        LLM_TIMEOUT_SECONDS = '60'
        LLM_JSON_MODE = 'true'
        RETRIEVAL_MODE = 'hybrid'
    }
    $lines = @()
    if (Test-Path -LiteralPath $envPath) {
        $lines = @(Get-Content -LiteralPath $envPath -Encoding UTF8 | Where-Object {
            $settingName = ($_ -split '=', 2)[0].Trim()
            -not $settings.Contains($settingName)
        })
    }
    foreach ($entry in $settings.GetEnumerator()) { $lines += "$($entry.Key)=$($entry.Value)" }
    [IO.File]::WriteAllLines($envPath, $lines, [Text.UTF8Encoding]::new($false))
    Write-Host 'Saved your key locally in .env. The key was not printed and is ignored by Git.'
    Write-Host 'Next: .\.venv\Scripts\python.exe -m scripts.check_model'
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($keyPointer)
    $apiKey = $null
    $secureKey.Dispose()
}
