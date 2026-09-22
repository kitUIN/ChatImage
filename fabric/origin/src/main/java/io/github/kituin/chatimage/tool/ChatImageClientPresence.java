// ONLY >= fabric-26.1
package io.github.kituin.chatimage.tool;

import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.network.DownloadFileChannelPacket;
import io.github.kituin.chatimage.network.FileInfoChannelPacket;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.level.ServerPlayer;

/**
 * 判断某个玩家的客户端是否安装了 ChatImage。
 * <p>
 * 判据来自 Fabric 的频道声明机制: 客户端每注册一个 clientbound 接收器
 * (见 {@code ChatImageClient#onInitializeClient}), 就会在 {@code minecraft:register}
 * 里带上该频道; 服务端把它记进 addon 的 {@code sendableChannels},
 * {@code canSend} 正是查这个集合。因此:
 * <ul>
 *   <li>装了 ChatImage 的客户端 -&gt; 已声明 {@code chatimage:download_file_channel} / {@code chatimage:file_info} -&gt; {@code true}</li>
 *   <li>原版客户端 -&gt; 什么都没声明 -&gt; {@code false}</li>
 * </ul>
 * 该过程不依赖客户端的额外配合, 服务端单方面即可判定。
 *
 * @author MinCiallo
 */
public final class ChatImageClientPresence {

    private ChatImageClientPresence() {
    }

    /**
     * 该玩家的客户端是否安装了 ChatImage。
     * <p>
     * 判据不可用时(异常)返回 {@code true}, 即按「已安装」处理: 宁可不出提示,
     * 也不能误伤装了模组的玩家, 让他们本该显示的图片被替换成文字。
     *
     * @param player 收件人
     * @return 客户端是否安装了 ChatImage
     */
    public static boolean hasMod(ServerPlayer player) {
        try {
            return ServerPlayNetworking.canSend(player, DownloadFileChannelPacket.ID)
                    || ServerPlayNetworking.canSend(player, FileInfoChannelPacket.ID);
        } catch (Exception e) {
            ChatImage.LOGGER.warn("检测客户端 ChatImage 安装状态失败, 按已安装处理: {}", e.getMessage());
            return true;
        }
    }
}
