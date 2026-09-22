// ONLY >= fabric-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ClientStorage;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.tooltip.ClientTooltipPositioner;
import net.minecraft.client.gui.screens.inventory.tooltip.DefaultTooltipPositioner;
import net.minecraft.client.gui.screens.inventory.tooltip.TooltipRenderUtil;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;
import org.joml.Vector2ic;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.ChatImageStyle.ShowImage;
import static io.github.kituin.chatimage.tool.SimpleUtil.createLiteralComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

/**
 * 注入修改悬浮显示图片.
 * <p>
 * 26.1+ (Mojmap) 中绘制入口由 {@code DrawContext} 换成 {@code GuiGraphicsExtractor},
 * hover 分发点落在私有的 {@code GuiGraphicsExtractor#componentHoverEffect(Font, Style, int, int)},
 * 本 mixin 在该方法返回后接管渲染.
 *
 * @author kitUIN
 */
@Mixin(GuiGraphicsExtractor.class)
public abstract class GuiGraphicsExtractorMixin {

    @Inject(at = @At("RETURN"), method = "componentHoverEffect")
    private void componentHoverEffect(Font font, Style style, int x, int y, CallbackInfo ci) {
        if (style == null || style.getHoverEvent() == null) return;
        if (!(style.getHoverEvent() instanceof ShowImage(ChatImageCode code))) return;
        if (code == null) return;
        GuiGraphicsExtractor extractor = (GuiGraphicsExtractor) (Object) this;
        if (CONFIG.nsfw || !code.isNsfw() || ClientStorage.ContainNsfw(code.getUrl())) {
            ChatImageFrame frame = code.getFrame();
            if (frame.loadImage(CONFIG.limitWidth, CONFIG.limitHeight)) {
                int viewWidth = frame.getWidth();
                int viewHeight = frame.getHeight();
                int allWidth = viewWidth + CONFIG.paddingLeft + CONFIG.paddingRight;
                int allHeight = viewHeight + CONFIG.paddingTop + CONFIG.paddingBottom;
                ClientTooltipPositioner positioner = DefaultTooltipPositioner.INSTANCE;
                Vector2ic vector2ic = positioner.positionTooltip(
                        extractor.guiWidth(), extractor.guiHeight(), x, y, allWidth, allHeight);
                int l = vector2ic.x();
                int m = vector2ic.y();
                // 背景
                extractor.pose().pushMatrix();
                TooltipRenderUtil.extractTooltipBackground(extractor, l, m, allWidth, allHeight, null);
                // 图片
                extractor.blit(RenderPipelines.GUI_TEXTURED, (Identifier) frame.getId(),
                        l + CONFIG.paddingLeft, m + CONFIG.paddingTop,
                        0, 0, viewWidth, viewHeight, viewWidth, viewHeight);
                extractor.pose().popMatrix();
                frame.gifLoop(CONFIG.gifSpeed);
            } else {
                MutableComponent text = (MutableComponent) frame.getErrorMessage(
                        (str) -> createLiteralComponent((String) str),
                        (str) -> createTranslatableComponent((String) str),
                        (obj, s) -> ((MutableComponent) obj).append((Component) s), code);
                extractor.setTooltipForNextFrame(font,
                        font.split(text, Math.max(extractor.guiWidth() / 2, 200)), x, y);
            }
        } else {
            extractor.setTooltipForNextFrame(font,
                    font.split(createTranslatableComponent("nsfw.chatimage.message"),
                            Math.max(extractor.guiWidth() / 2, 200)), x, y);
        }
    }
}
