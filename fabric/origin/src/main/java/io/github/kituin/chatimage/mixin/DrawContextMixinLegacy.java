// ONLY >= fabric-1.20 && < fabric-26.1
// RENAME DrawContextMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.preview.ImagePreview;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.tooltip.HoveredTooltipPositioner;
import net.minecraft.client.gui.tooltip.TooltipBackgroundRenderer;
import net.minecraft.text.*;
import net.minecraft.util.Identifier;
import org.joml.Vector2ic;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

// IF >= fabric-1.21.2 && <= fabric-1.21.5
//import java.util.function.Function;
//import net.minecraft.client.render.RenderLayer;
// END IF
import static #kituin$ChatImageConfig#;

/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
@Mixin(DrawContext.class)
public abstract class DrawContextMixin {
    @Shadow
    @Final
    private #MatrixStack# matrices;

    @Shadow
    public abstract int getScaledWindowWidth();

    @Shadow
    public abstract int getScaledWindowHeight();

    @Shadow
    public abstract void drawOrderedTooltip(TextRenderer textRenderer, List<? extends OrderedText> text, int x, int y);

    @Shadow
    public abstract void drawTexture(
// IF >= fabric-1.21.6
//            com.mojang.blaze3d.pipeline.RenderPipeline pipeline,
// ELSE IF >= fabric-1.21.2
//          Function<Identifier, RenderLayer> renderLayers,
// END IF
            Identifier texture, int x, int y,  float u, float v, int width, int height, int textureWidth, int textureHeight);
// IF < fabric-1.21.2
//     @Shadow
//     public abstract void draw(Runnable drawCallback);
// END IF

    @Inject(at = @At("HEAD"), method = "drawHoverEvent", cancellable = true)
    private void chatimage$drawHover(TextRenderer textRenderer, Style style, int x, int y, CallbackInfo ci) {
        if (style == null) return;
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
        if (code == null) return;
        ci.cancel();

        ImagePreview preview = ImagePreview.prepare(code, CONFIG, getScaledWindowWidth(), getScaledWindowHeight());
        if (preview.texture == null) {
            MutableText text = preview.message(Text::literal, Text::translatable, MutableText::append);
            drawOrderedTooltip(textRenderer, textRenderer.wrapLines(text, ImagePreview.wrapWidth(getScaledWindowWidth())), x, y);
            return;
        }

        Vector2ic position = HoveredTooltipPositioner.INSTANCE.getPosition(
                getScaledWindowWidth(), getScaledWindowHeight(), x, y, preview.boxWidth, preview.boxHeight);
        int left = preview.boxLeft(position.x(), getScaledWindowWidth(), 0);
        int top = preview.boxTop(position.y(), getScaledWindowHeight(), 0);
// IF >= fabric-1.21.6
//        matrices.pushMatrix();
// ELSE
//        matrices.push();
// END IF
// IF >= fabric-1.21.2
//        TooltipBackgroundRenderer.render((DrawContext) (Object) this, left, top, preview.boxWidth, preview.boxHeight,
// IF <= fabric-1.21.5
//                400,
// END IF
//                null);
// ELSE
//        draw(() -> TooltipBackgroundRenderer.render((DrawContext) (Object) this,
//                left, top, preview.boxWidth, preview.boxHeight, 400));
// END IF
// IF < fabric-1.21.6
//        matrices.translate(0.0F, 0.0F, 400.0F);
// END IF
        drawTexture(
// IF >= fabric-1.21.6
//                net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED,
// ELSE IF >= fabric-1.21.2
//                RenderLayer::getGuiTextured,
// END IF
                (Identifier) preview.texture, preview.imageX(left), preview.imageY(top), 0, 0,
                preview.width, preview.height, preview.width, preview.height);
// IF >= fabric-1.21.6
//        matrices.popMatrix();
// ELSE
//        matrices.pop();
// END IF
        preview.drawn();
    }
}
