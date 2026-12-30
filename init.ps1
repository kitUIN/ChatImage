$file = Get-ChildItem -Path "tool" -Filter "ModMultiVersionTool*.jar" | Select-Object -First 1

if ($file) {
    # The old NeoForge generator wrote a lowercase name. On Windows a rewrite
    # keeps that spelling, but the mod descriptor needs an exact JAR entry.
    foreach ($target in Get-ChildItem -LiteralPath neoforge -Directory -Filter 'neoforge-26.*') {
        $old = Join-Path $target.FullName 'src/main/resources/chatimage.mixins.json'
        if ((Get-Item -LiteralPath $old -ErrorAction SilentlyContinue).Name -ceq 'chatimage.mixins.json') {
            Remove-Item -LiteralPath $old
        }
    }
    java -jar $file.FullName
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    # The generator does not expire outputs of deleted templates.
    $legacy = @(
        'BChannelPacket.java'
        'DownloadFileChannel.java'
        'DownloadFileChannelHandler.java'
        'DownloadFileChannelPacket.java'
        'FileBackChannel.java'
        'FileChannel.java'
        'FileChannelHandler.java'
        'FileChannelPacket.java'
        'FileInfoChannel.java'
        'FileInfoChannelHandler.java'
        'FileInfoChannelPacket.java'
    )
    foreach ($loader in 'fabric', 'forge', 'neoforge') {
        foreach ($target in Get-ChildItem -LiteralPath $loader -Directory -Filter "$loader-*") {
            foreach ($fileName in 'integration/ActionLibIntegration.java', 'mixin/HoverEventActionMixin.java') {
                $path = Join-Path $target.FullName "src/main/java/io/github/kituin/chatimage/$fileName"
                if (Test-Path -LiteralPath $path -PathType Leaf) {
                    Remove-Item -LiteralPath $path
                }
            }
            $widgets = Join-Path $target.FullName 'src/main/java/io/github/kituin/chatimage/widget'
            foreach ($name in 'GifSlider.java', 'LimitSlider.java', 'PaddingSlider.java', 'TimeOutSlider.java') {
                $path = Join-Path $widgets $name
                if (Test-Path -LiteralPath $path -PathType Leaf) {
                    Remove-Item -LiteralPath $path
                }
            }
            $network = Join-Path $target.FullName 'src/main/java/io/github/kituin/chatimage/network'
            foreach ($name in $legacy) {
                $path = Join-Path $network $name
                if (Test-Path -LiteralPath $path -PathType Leaf) {
                    Remove-Item -LiteralPath $path
                }
            }
        }
    }
} else {
    Write-Output "can't find ModMultiVersionTool.jar"
}
