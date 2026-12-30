#!/bin/bash

file=$(find tool -name "ModMultiVersionTool*.jar" | head -n 1)

if [ -n "$file" ]; then
    # Expire the old lowercase resource before generating ChatImage.mixins.json.
    rm -f -- neoforge/neoforge-26.*/src/main/resources/chatimage.mixins.json
    java -jar "$file" || exit $?

    # The generator does not expire outputs of deleted templates.
    for loader in fabric forge neoforge; do
        rm -f -- "$loader"/"$loader"-*/src/main/java/io/github/kituin/chatimage/{integration/ActionLibIntegration,mixin/HoverEventActionMixin}.java
        for dir in "$loader"/"$loader"-*/src/main/java/io/github/kituin/chatimage/widget; do
            [ -d "$dir" ] || continue
            rm -f -- "$dir"/{GifSlider,LimitSlider,PaddingSlider,TimeOutSlider}.java
        done
        for dir in "$loader"/"$loader"-*/src/main/java/io/github/kituin/chatimage/network; do
            [ -d "$dir" ] || continue
            rm -f -- "$dir"/{BChannelPacket,DownloadFileChannel,DownloadFileChannelHandler,DownloadFileChannelPacket,FileBackChannel,FileChannel,FileChannelHandler,FileChannelPacket,FileInfoChannel,FileInfoChannelHandler,FileInfoChannelPacket}.java
        done
    done
else
    echo "can't find ModMultiVersionTool.jar"
fi
