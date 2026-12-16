# Atualiza os dados de despesas e publica o site. Rodar uma vez por mês, no Windows (PowerShell):
#   .\atualizar.ps1
# Roda aqui, e não no GitHub Actions, porque o portal dados.df.gov.br não responde aos servidores
# do GitHub. O push dispara o workflow que testa e publica a pasta docs/.

Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$mensagem = Join-Path $env:TEMP "gastos-df-mensagem.txt"

& $python src\cli.py atualizar --mensagem $mensagem
if ($LASTEXITCODE -ne 0) {
    Write-Host "A atualização falhou; nada foi gravado em docs/dados." -ForegroundColor Red
    exit 1
}

git add docs/dados
git diff --staged --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "Sem mudanças na fonte; nada para enviar."
    exit 0
}

git commit -F $mensagem
git push origin main
