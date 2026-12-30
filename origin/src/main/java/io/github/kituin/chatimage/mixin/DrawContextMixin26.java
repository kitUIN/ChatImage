// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME DrawContextMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.preview.ImagePreview;
import io.github.kituin.chatimage.tool.ChatImageStyle;
// IF >= fabric-26.3
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.tooltip.DefaultTooltipPositioner;
import net.minecraft.client.gui.screens.inventory.tooltip.TooltipRenderUtil;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;
import org.joml.Matrix3x2fStack;
import org.joml.Vector2ic;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
// IF >= fabric-26.3
//@Environment(EnvType.CLIENT)
// END IF
@Mixin(GuiGraphicsExtractor.class)
public abstract class DrawContextMixin {

    @Shadow
    @Final
// IF >= *-26.3 && < *-26.4
//    public Matrix3x2fStack pose;
// ELSE
//    private Matrix3x2fStack pose;
// END IF

    @Shadow
    public abstract int guiWidth();

    @Shadow
    public abstract int guiHeight();

    @Shadow
    public abstract void setTooltipForNextFrame(Font textRenderer, List<? extends FormattedCharSequence> text, int x, int y);

    @Shadow
    public abstract void blit(
            #GuiRenderPipeline# pipeline,
            Identifier texture, int x, int y, float u, float v, int width, int height, int textureWidth, int textureHeight);

    @Inject(at = @At("HEAD"), method = "componentHoverEffect", cancellable = true)
    public void drawHoverEvent(Font font, Style style, int x, int y, CallbackInfo ci) {
        if (style == null) return;
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
        if (code == null) return;
        ci.cancel();

        ImagePreview preview = ImagePreview.prepare(code, CONFIG, guiWidth(), guiHeight());
        if (preview.texture == null) {
            MutableComponent text = preview.message(Component::literal, Component::translatable, MutableComponent::append);
            setTooltipForNextFrame(font, font.split(text, ImagePreview.wrapWidth(guiWidth())), x, y);
            return;
        }

        Vector2ic position = DefaultTooltipPositioner.INSTANCE.positionTooltip(
                guiWidth(), guiHeight(), x, y, preview.boxWidth, preview.boxHeight);
        int left = preview.boxLeft(position.x(), guiWidth(), 0);
        int top = preview.boxTop(position.y(), guiHeight(), 0);
        pose.pushMatrix();
        TooltipRenderUtil.extractTooltipBackground((GuiGraphicsExtractor) (Object) this,
                left, top, preview.boxWidth, preview.boxHeight, null);
// IF >= *-26.4
//        blit(net.minecraft.client.gui.GuiPipeline.TEXTURED, (Identifier) preview.texture,
// ELSE
//        blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, (Identifier) preview.texture,
// END IF
                preview.imageX(left), preview.imageY(top), 0, 0, preview.width, preview.height, preview.width, preview.height);
        pose.popMatrix();
        preview.drawn();
    }
}
