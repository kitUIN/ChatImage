param (
    [string[]]$paths
)

$allFolderObjects = @()

foreach ($path in $paths) {
    $folders = Get-ChildItem -Path $path -Directory
    $filteredFolders = $folders | Where-Object { $_.Name -ne "origin" }

    $folderObjects = $filteredFolders | ForEach-Object {
        $mcVersion = $_.Name.Replace("$path-", "")
        $mcLoader = $path
        $supportVersionFile = Join-Path (Join-Path $mcLoader "$mcLoader-$mcVersion") "support_version.txt"

        # 读取 support_version.txt 文件内容
        if (Test-Path $supportVersionFile) {
            $supportVersion = Get-Content -Path $supportVersionFile -Raw
            if ($null -eq $supportVersion) {
                $supportVersion = ""
            }
            $supportVersion = $supportVersion.Trim()
        } else {
            $supportVersion = $mcVersion
        }
        if ([string]::IsNullOrEmpty($supportVersion)) {
            $supportVersion = $mcVersion
        }

        # 根据 mcLoader 和 mcVersion 设置 publishLoaders
        if ($mcLoader -eq "fabric") {
            if ($mcVersion -like "26.*") {
                $publishLoaders = "fabric"
            } else {
                $publishLoaders = "fabric quilt"
            }
        } else {
            $publishLoaders = $mcLoader
        }

        [PSCustomObject]@{
            "mc-version" = $mcVersion
            "mc-loader"  = $mcLoader
            "publish-loaders" = $publishLoaders
            "publish-version" = $supportVersion
        }
    }

    $allFolderObjects += $folderObjects
}

$json = [PSCustomObject]@{
    "config" = $allFolderObjects
} | ConvertTo-Json -Compress

Write-Output "::set-output name=matrix::$json"
