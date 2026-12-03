# 도화엔지니어링 Claude 입문 세팅 점검
# 읽기만 한다. 아무것도 설치하거나 고치지 않는다. 키 · 토큰 값은 읽지도 출력하지도 않는다(있는지만 본다).
# 실행 : powershell -ExecutionPolicy Bypass -File .\scripts\check_setup.ps1

$ErrorActionPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$rows = New-Object System.Collections.ArrayList

function Add-Row($grade, $name, $ok, $note) {
    $mark = '없음'
    if ($ok) { $mark = '있음' }
    [void]$rows.Add([pscustomobject]@{ 구분 = $grade; 항목 = $name; 상태 = $mark; 비고 = $note })
}

function Get-Ver($cmd, $arg) {
    $c = Get-Command $cmd
    if (-not $c) { return $null }
    $out = & $cmd $arg 2>$null | Select-Object -First 1
    if (-not $out) { return '설치됨' }
    return "$out".Trim()
}

# --- 1. 바탕 프로그램
$node = Get-Ver 'node' '-v'
$nodeNote = '설치 : winget install OpenJS.NodeJS.LTS'
$nodeOk = $false
if ($node) {
    $nodeOk = $true
    $nodeNote = $node
    $m = [regex]::Match($node, 'v(\d+)\.(\d+)')
    if ($m.Success) {
        $maj = [int]$m.Groups[1].Value; $min = [int]$m.Groups[2].Value
        if ($maj -lt 20 -or ($maj -eq 20 -and $min -lt 19)) { $nodeNote = "$node (v20.19 이상으로 올릴 것)" }
    }
}
Add-Row '꼭 필요' 'Node.js' $nodeOk $nodeNote

$git = Get-Ver 'git' '--version'
$gitNote = '설치 : winget install Git.Git'
if ($git) { $gitNote = $git }
Add-Row '꼭 필요' 'Git' ([bool]$git) $gitNote

$gh = Get-Ver 'gh' '--version'
$ghNote = '설치 : winget install GitHub.cli'
if ($gh) {
    $ghNote = $gh
    & gh auth status *> $null
    if ($LASTEXITCODE -ne 0) { $ghNote = "$gh (로그인 안 됨 : gh auth login)" }
}
Add-Row '꼭 필요' 'GitHub CLI (gh)' ([bool]$gh) $ghNote

# --- 2. Claude Desktop · 설정 파일
$deskCfg = Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
$codeCfg = Join-Path $env:USERPROFILE '.claude.json'
$appDir = Test-Path (Join-Path $env:APPDATA 'Claude')
$appNote = '설치 : claude.com/download'
if ($appDir) { $appNote = '설정 폴더 확인됨' }
Add-Row '꼭 필요' 'Claude Desktop' $appDir $appNote

# --- 3. 연결 도구(MCP) : 이름만 읽는다
$names = @{}
foreach ($f in @($deskCfg, $codeCfg)) {
    if (Test-Path $f) {
        try {
            $j = Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($j.mcpServers) {
                foreach ($p in $j.mcpServers.PSObject.Properties) {
                    $src = '앱 설정'
                    if ($f -eq $codeCfg) { $src = 'Claude Code 설정' }
                    if ($names.ContainsKey($p.Name)) { $names[$p.Name] = $names[$p.Name] + ' + ' + $src }
                    else { $names[$p.Name] = $src }
                }
            }
        } catch {
            Add-Row '꼭 필요' "설정 파일 읽기 ($([IO.Path]::GetFileName($f)))" $false 'JSON 형식 오류 가능 : 쉼표 · 따옴표 확인'
        }
    }
}

function Find-Mcp($patterns) {
    foreach ($n in $names.Keys) {
        foreach ($p in $patterns) { if ($n -like $p) { return $n } }
    }
    return $null
}

$wanted = @(
    @('꼭 필요',     '한글 문서 읽기 (kordoc)',           @('kordoc*')),
    @('꼭 필요',     'HWPX 만들기 · 고치기 (hwp-file)',   @('hwp-file*', 'hwp-mcp*')),
    @('꼭 필요',     '법령 조회 (korean-law-mcp)',        @('korean-law*')),
    @('있으면 좋음', '토지 조회 (korean-land-mcp)',       @('korean-land*')),
    @('고급',        'QGIS 연결 (qgis)',                  @('qgis*')),
    @('고급',        '한글 COM 연결 (hwp)',               @('hwp')),
    @('고급',        'Chrome DevTools',                   @('chrome-devtools*'))
)
foreach ($w in $wanted) {
    $hit = Find-Mcp $w[2]
    $note = 'references/install.md 참고'
    if ($hit) {
        $note = "$hit ← $($names[$hit])"
        if ($names[$hit] -like '* + *') { $note = "$note (두 곳에 등록됨 : 한 곳만 남길 것)" }
    }
    Add-Row $w[0] $w[1] ([bool]$hit) $note
}

# --- 4. 사무 프로그램(있으면 결과 확인이 쉬움)
function Test-App($progId) {
    return [bool](Get-Item "Registry::HKEY_CLASSES_ROOT\$progId")
}
$hwpOk = (Test-App 'HWPFrame.HwpObject')
$hwpNote = 'HWPX 결과를 눈으로 확인하려면 필요'
if ($hwpOk) { $hwpNote = '설치됨' }
Add-Row '있으면 좋음' '한글 프로그램' $hwpOk $hwpNote

$pptOk = (Test-App 'PowerPoint.Application')
$pptNote = 'PPT 결과 확인 · PDF 내보내기에 필요'
if ($pptOk) { $pptNote = '설치됨' }
Add-Row '있으면 좋음' 'PowerPoint' $pptOk $pptNote

$xlOk = (Test-App 'Excel.Application')
$xlNote = '엑셀 결과 확인에 필요'
if ($xlOk) { $xlNote = '설치됨' }
Add-Row '있으면 좋음' 'Excel' $xlOk $xlNote

$ff = Get-Ver 'ffmpeg' '-version'
$ffNote = '영상 편집을 할 때만 : winget install Gyan.FFmpeg'
if ($ff) { $ffNote = ($ff -replace ' Copyright.*$', '') }
Add-Row '있으면 좋음' 'ffmpeg (영상 편집)' ([bool]$ff) $ffNote

# --- 4-2. 다른 AI 도구 (Codex · Antigravity) : 쓰는 사람만 해당
function Get-OtherMcp($tool) {
    $found = @()
    if ($tool -eq 'codex') {
        $f = Join-Path $env:USERPROFILE '.codex\config.toml'
        if (Test-Path $f) {
            foreach ($line in (Get-Content $f -Encoding UTF8)) {
                $m = [regex]::Match($line, '^\s*\[mcp_servers\.([^\.\]]+)\]\s*$')
                if ($m.Success) { $found += $m.Groups[1].Value.Trim('"', "'") }
            }
        }
    } else {
        foreach ($f in @((Join-Path $env:USERPROFILE '.gemini\config\mcp_config.json'), (Join-Path $env:USERPROFILE '.gemini\antigravity\mcp_config.json'))) {
            if (Test-Path $f) {
                try {
                    $j = Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json
                    if ($j.mcpServers) { $found += @($j.mcpServers.PSObject.Properties.Name) }
                } catch {}
            }
        }
    }
    return @($found | Select-Object -Unique)
}

function Add-OtherTool($label, $installed, $skillDirs, $ruleFiles, $mcpNames) {
    if (-not $installed) {
        Add-Row '다른 도구' $label $false '안 쓰면 넘어가도 됨'
        return
    }
    Add-Row '다른 도구' $label $true '설치됨'
    $sk = $false
    foreach ($d in $skillDirs) { if (Test-Path (Join-Path $d 'dohwa-starter\SKILL.md')) { $sk = $true } }
    $skNote = "복사할 곳 : $($skillDirs[0])"
    if ($sk) { $skNote = '들어 있음' }
    Add-Row '다른 도구' "  $label 스킬" $sk $skNote
    $rl = $false
    foreach ($r in $ruleFiles) { if ((Test-Path $r) -and ((Get-Item $r).Length -gt 0)) { $rl = $true } }
    $rlNote = "assets\AGENTS.md 를 복사 : $($ruleFiles[0])"
    if ($rl) { $rlNote = '내용 있음' }
    Add-Row '다른 도구' "  $label 늘 적용 규칙" $rl $rlNote
    $need = @('kordoc', 'hwp-file', 'korean-law-mcp')
    $lack = @($need | Where-Object { $mcpNames -notcontains $_ })
    $mcNote = '세 가지 모두 등록됨'
    if ($lack.Count -gt 0) { $mcNote = "없음 : $($lack -join ', ') (references/other-tools.md)" }
    Add-Row '다른 도구' "  $label 연결 도구" ($lack.Count -eq 0) $mcNote
}

$codexOk = [bool](Get-Command codex) -or (Test-Path (Join-Path $env:USERPROFILE '.codex\config.toml'))
Add-OtherTool 'Codex (GPT)' $codexOk `
    @((Join-Path $env:USERPROFILE '.agents\skills'), (Join-Path $env:USERPROFILE '.codex\skills')) `
    @((Join-Path $env:USERPROFILE '.codex\AGENTS.md')) `
    (Get-OtherMcp 'codex')

$agyOk = (Test-Path (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity\Antigravity.exe')) -or (Test-Path (Join-Path $env:USERPROFILE '.gemini\config'))
Add-OtherTool 'Antigravity (Gemini)' $agyOk `
    @((Join-Path $env:USERPROFILE '.gemini\config\skills'), (Join-Path $env:USERPROFILE '.gemini\antigravity\skills')) `
    @((Join-Path $env:USERPROFILE '.gemini\GEMINI.md'), (Join-Path $env:USERPROFILE '.gemini\AGENTS.md')) `
    (Get-OtherMcp 'antigravity')

# --- 5. 디스크 여유
$sys = Get-PSDrive -Name ($env:SystemDrive.TrimEnd(':'))
if ($sys) {
    $freeGb = [math]::Round($sys.Free / 1GB, 1)
    $diskNote = "여유 ${freeGb}GB"
    if ($freeGb -lt 10) { $diskNote = "$diskNote (적음 : 큰 자료는 다른 드라이브에)" }
    Add-Row '참고' "$($env:SystemDrive) 드라이브" ($freeGb -ge 10) $diskNote
}

# --- 출력
''
'도화엔지니어링 Claude 입문 세팅 점검 결과'
'(읽기만 했고 아무것도 바꾸지 않았음)'
$rows | Format-Table -AutoSize -Wrap | Out-String -Width 200

$miss = @($rows | Where-Object { $_.구분 -eq '꼭 필요' -and $_.상태 -eq '없음' })
if ($miss.Count -eq 0) {
    '꼭 필요한 것은 모두 있음. references/first-prompts.md 의 예시로 시작하면 됨.'
} else {
    "꼭 필요한 것 가운데 $($miss.Count)개가 없음 :"
    foreach ($m in $miss) { "  - $($m.항목) → $($m.비고)" }
}
'※ PPT · 엑셀 · 워드 · PDF 스킬은 Claude Desktop에 들어 있어 이 점검에 나오지 않음.'
'※ Higgsfield 같은 커넥터는 Claude Desktop 설정의 커넥터 목록에서 확인.'
