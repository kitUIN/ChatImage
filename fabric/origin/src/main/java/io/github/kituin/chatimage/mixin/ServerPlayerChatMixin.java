// ONLY >= fabric-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.tool.ChatImageClientPresence;
import io.github.kituin.chatimage.tool.ChatImageVanillaHint;
import net.minecraft.network.chat.ChatType;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.OutgoingChatMessage;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.ChatVisiblity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * 服务端侧: 玩家聊天按收件人分别投递。
 * <p>
 * {@code PlayerList#broadcastChatMessage} 是对每个玩家各调一次
 * {@link ServerPlayer#sendChatMessage}, 所以这里是天然的「逐收件人」落点:
 * <ul>
 *   <li>收件人客户端装了 ChatImage -&gt; 原样下发, 由客户端自己渲染图片;</li>
 *   <li>收件人客户端是原版 -&gt; 把 CICode 换成「安装提示」以系统消息下发, 不让它看到原始代码。</li>
 * </ul>
 * 判定「装没装」用的是 {@link ChatImageClientPresence#hasMod}, 详细依据见其注释。
 *
 * @author MinCiallo
 */
@Mixin(ServerPlayer.class)
public class ServerPlayerChatMixin {

    @Inject(
            method = "sendChatMessage(Lnet/minecraft/network/chat/OutgoingChatMessage;ZLnet/minecraft/network/chat/ChatType$Bound;)V",
            at = @At("HEAD"),
            cancellable = true)
    private void chatimage$hintForVanillaClient(OutgoingChatMessage content, boolean filtered,
                                                ChatType.Bound bound, CallbackInfo ci) {
        ServerPlayer self = (ServerPlayer) (Object) this;
        try {
            // 功能被服务端配置关闭 -> 完全走原版逻辑
            if (!ChatImageVanillaHint.isEnabled()) {
                return;
            }

            // 收件人客户端装了模组 -> 完全走原版逻辑
            if (ChatImageClientPresence.hasMod(self)) {
                return;
            }

            // 玩家把聊天关掉了 -> 交回原版处理(原版会因此不下发任何内容)
            if (self.clientInformation().chatVisibility() == ChatVisiblity.HIDDEN) {
                return;
            }

            Component replaced = ChatImageVanillaHint.replace(content.content(),
                    ChatImageVanillaHint.language(self));
            if (replaced == null) {
                // 这条消息里没有 CICode, 无需特殊处理
                return;
            }

            // 先投递提示再取消原消息: 万一投递抛异常, 也只是没取消成功,
            // 原版消息照常下发, 不会出现「两边都没有」的消息丢失。
            self.sendSystemMessage(bound.decorate(replaced));
            ci.cancel();
        } catch (Throwable e) {
            // 本方法在聊天广播路径上, 任何异常都会波及整条消息的下发;
            // 这里兜底为「按原版投递」, 并保持 ci 未被 cancel。
            ChatImage.LOGGER.warn("处理聊天消息失败, 按原版投递: {}", e.toString());
        }
    }
}
