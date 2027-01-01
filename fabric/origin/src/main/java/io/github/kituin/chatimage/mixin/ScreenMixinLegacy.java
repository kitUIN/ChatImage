// ONLY < fabric-26.1
// RENAME ScreenMixin.java
package io.github.kituin.chatimage.mixin;


import io.github.kituin.chatimage.tool.PreviewClicks;
// IF < fabric-1.20
//import io.github.kituin.ChatImageCode.ChatImageCode;
//import io.github.kituin.chatimage.preview.ImagePreview;
//import io.github.kituin.chatimage.tool.ChatImageStyle;
//import io.github.kituin.chatimage.tool.SimpleUtil;
// END IF
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.AbstractParentElement;
import net.minecraft.client.gui.Drawable;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.render.*;
import net.minecraft.text.*;

import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
// IF < fabric-1.20 && > fabric-1.19.2
//import java.util.List;
//import com.mojang.blaze3d.systems.RenderSystem;
//import #MatrixStack#;
//import org.joml.Matrix4f;
//import net.minecraft.client.gui.DrawableHelper;
//import net.minecraft.client.gui.tooltip.HoveredTooltipPositioner;
//import net.minecraft.client.gui.tooltip.TooltipBackgroundRenderer;
//import org.joml.Vector2ic;
//import net.minecraft.util.Identifier;
//import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
// ELSE IF <= fabric-1.19.2
//import java.util.List;
//import com.mojang.blaze3d.systems.RenderSystem;
//import #MatrixStack#;
//import net.minecraft.util.Identifier;
//import net.minecraft.util.math.Matrix4f;
//import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
// END IF

// IF < fabric-1.20
//import static #kituin$ChatImageConfig#;
// END IF


/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
// IF fabric-1.21.11
//@Mixin(#ChatScreen#.class)
// ELSE
//@Mixin(Screen.class)
// END IF
public abstract class ScreenMixin extends AbstractParentElement implements Drawable {
// IF < *-1.19
//    @Inject(method = "sendMessage(Ljava/lang/String;Z)V", at = @At("HEAD"), cancellable = true)
//    private void chatimage$direct(String text, boolean explicit, CallbackInfo ci) {
//        if ((Object) this instanceof io.github.kituin.chatimage.paste.ChatDraft
//                && ((io.github.kituin.chatimage.paste.ChatDraft) (Object) this).chatimage$intercept(text, explicit, false)) ci.cancel();
//    }
// END IF


// IF < fabric-1.20
//    @Shadow
//    public int width;
//
//    @Shadow
//    @Nullable
//    protected MinecraftClient client;
//
//    @Shadow
//    public int height;
//
//    @Shadow
//    public abstract void renderOrderedTooltip(MatrixStack matrices, List<? extends OrderedText> lines, int x, int y);
//
//    @Inject(at = @At("HEAD"), method = "renderTextHoverEffect", cancellable = true)
//    private void chatimage$drawHover(MatrixStack matrices, Style style, int x, int y, CallbackInfo ci) {
//        if (style == null) return;
//        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
//        if (code == null) return;
//        ci.cancel();
//
//        ImagePreview preview = ImagePreview.prepare(code, CONFIG, width, height);
//        if (preview.texture == null) {
//            MutableText text = preview.message(SimpleUtil::createLiteralComponent,
//                    SimpleUtil::createTranslatableComponent, MutableText::append);
//            renderOrderedTooltip(matrices, client.textRenderer.wrapLines(text, ImagePreview.wrapWidth(width)), x, y);
//            return;
//        }
//
// IF <= fabric-1.19.2
//        int left = preview.boxLeft(x, width, 12);
//        int top = preview.boxTop(y, height, 12);
//        matrices.push();
//        Tessellator tessellator = Tessellator.getInstance();
//        BufferBuilder buffer = tessellator.getBuffer();
// IF fabric-1.16.5
//        buffer.begin(7, VertexFormats.POSITION_COLOR);
//        Matrix4f matrix = matrices.peek().getModel();
// ELSE
//        RenderSystem.setShader(GameRenderer::getPositionColorShader);
//        buffer.begin(VertexFormat.DrawMode.QUADS, VertexFormats.POSITION_COLOR);
//        Matrix4f matrix = matrices.peek().getPositionMatrix();
// END IF
//        preview.drawLegacyBackground(left, top, (x1, y1, x2, y2, start, end) ->
//                fillGradient(matrix, buffer, x1, y1, x2, y2, 400, start, end));
//        RenderSystem.enableDepthTest();
//        RenderSystem.disableTexture();
//        RenderSystem.enableBlend();
//        RenderSystem.defaultBlendFunc();
// IF <= fabric-1.18.2
//        buffer.end();
//        BufferRenderer.draw(buffer);
// ELSE
//        BufferRenderer.drawWithShader(buffer.end());
// END IF
//        RenderSystem.disableBlend();
//        RenderSystem.enableTexture();
//        matrices.translate(0.0F, 0.0F, 400.0F);
// IF fabric-1.16.5
//        RenderSystem.blendColor(1.0F, 1.0F, 1.0F, 1.0F);
//        client.getTextureManager().bindTexture((Identifier) preview.texture);
// ELSE
//        RenderSystem.setShader(GameRenderer::getPositionColorShader);
//        RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
//        RenderSystem.setShaderTexture(0, (Identifier) preview.texture);
// END IF
// ELSE
//        Vector2ic position = HoveredTooltipPositioner.INSTANCE.getPosition(
//                (Screen) (Object) this, x, y, preview.boxWidth, preview.boxHeight);
//        int left = position.x();
//        int top = position.y();
//        matrices.push();
//        Tessellator tessellator = Tessellator.getInstance();
//        BufferBuilder buffer = tessellator.getBuffer();
//        RenderSystem.setShader(GameRenderer::getPositionColorProgram);
//        buffer.begin(VertexFormat.DrawMode.QUADS, VertexFormats.POSITION_COLOR);
//        Matrix4f matrix = matrices.peek().getPositionMatrix();
//        TooltipBackgroundRenderer.render(DrawableHelper::fillGradient, matrix, buffer,
//                left, top, preview.boxWidth, preview.boxHeight, 400);
//        RenderSystem.enableDepthTest();
//        RenderSystem.enableBlend();
//        RenderSystem.defaultBlendFunc();
//        BufferRenderer.drawWithGlobalProgram(buffer.end());
//        VertexConsumerProvider.Immediate immediate = VertexConsumerProvider.immediate(Tessellator.getInstance().getBuffer());
//        matrices.translate(0.0F, 0.0F, 400.0F);
//        immediate.draw();
//        RenderSystem.setShader(GameRenderer::getPositionTexProgram);
//        RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
//        RenderSystem.setShaderTexture(0, (Identifier) preview.texture);
// END IF
//        drawTexture(matrices, preview.imageX(left), preview.imageY(top), 0, 0,
//                preview.width, preview.height, preview.width, preview.height);
//        matrices.pop();
//        preview.drawn();
//    }
// END IF

// IF fabric-1.21.11
//    @Inject(at = @At("HEAD"), method = "handleClickEvent(Lnet/minecraft/text/Style;Z)Z", cancellable = true)
//    private void chatimage$click(Style style, boolean insertion, CallbackInfoReturnable<Boolean> cir) {
//        if (insertion) return;
// ELSE
//    @Inject(at = @At("HEAD"), method = "handleTextClick", cancellable = true)
//    private void chatimage$click(Style style, CallbackInfoReturnable<Boolean> cir) {
// END IF
// IF <= fabric-1.21.5
//        // BookScreen checks the same style before forwarding a click to super.
//        if ((Object) this instanceof net.minecraft.client.gui.screen.ingame.BookScreen) return;
// END IF
        if (PreviewClicks.handle(style, (Screen) (Object) this)) cir.setReturnValue(true);
    }
}
