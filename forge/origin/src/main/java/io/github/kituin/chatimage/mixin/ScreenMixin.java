package io.github.kituin.chatimage.mixin;


import io.github.kituin.chatimage.tool.PreviewClicks;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
// IF forge-1.16.5
//import java.util.Objects;
// END IF
// IF < forge-1.20
//import io.github.kituin.ChatImageCode.ChatImageCode;
//import io.github.kituin.chatimage.preview.ImagePreview;
//import io.github.kituin.chatimage.tool.ChatImageStyle;
//import io.github.kituin.chatimage.tool.SimpleUtil;
//
//import java.util.List;
//
//import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
//import com.mojang.blaze3d.systems.RenderSystem;
//import static #kituin$ChatImageConfig#;
// END IF

@Mixin(#Screen#.class)
public abstract class ScreenMixin extends #AbstractContainerEventHandler# implements #Renderable# {
// IF < *-1.19
//    @Inject(method = "sendMessage(Ljava/lang/String;Z)V", at = @At("HEAD"), cancellable = true)
//    private void chatimage$direct(String text, boolean explicit, CallbackInfo ci) {
//        if ((Object) this instanceof io.github.kituin.chatimage.paste.ChatDraft
//                && ((io.github.kituin.chatimage.paste.ChatDraft) (Object) this).chatimage$intercept(text, explicit, false)) ci.cancel();
//    }
// END IF



    @Shadow
    protected Minecraft minecraft;

// IF < forge-1.20
//    @Shadow
//    public int width;
//
//    @Shadow
//    public int height;
//
//    @Shadow
//    public abstract void renderTooltip(#GuiGraphics# matrixStack, List<? extends #FormattedCharSequence#> tooltips, int mouseX, int mouseY);
//
//    @Inject(at = @At("HEAD"), method = "renderComponentHoverEffect", cancellable = true)
//    private void chatimage$drawHover(#GuiGraphics# matrices, #Style# style, int x, int y, CallbackInfo ci) {
//        if (style == null) return;
//        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
//        if (code == null) return;
//        ci.cancel();
//
//        ImagePreview preview = ImagePreview.prepare(code, CONFIG, width, height);
//        if (preview.texture == null) {
//            #MutableComponent# text = preview.message(SimpleUtil::createLiteralComponent,
//                    SimpleUtil::createTranslatableComponent, #MutableComponent#::append);
//            renderTooltip(matrices, minecraft.font.split(text, ImagePreview.wrapWidth(width)), x, y);
//            return;
//        }
//
//        int left = preview.boxLeft(x, width, 12);
//        int top = preview.boxTop(y, height, 12);
//        matrices.pushPose();
//        #Tesselator# tessellator = #Tesselator#.getInstance();
//        #BufferBuilder# buffer = tessellator.getBuilder();
// IF forge-1.16.5
//        buffer.begin(7, #DefaultVertexFormat#.POSITION_COLOR);
// ELSE
//        RenderSystem.setShader(net.minecraft.client.renderer.GameRenderer::getPositionColorShader);
//        buffer.begin(com.mojang.blaze3d.vertex.VertexFormat.Mode.QUADS, #DefaultVertexFormat#.POSITION_COLOR);
// END IF
//        #Matrix4f# matrix = matrices.last().pose();
//        preview.drawLegacyBackground(left, top, (x1, y1, x2, y2, start, end) ->
//                fillGradient(matrix, buffer, x1, y1, x2, y2, 400, start, end));
//        RenderSystem.enableDepthTest();
// IF < forge-1.19.4
//        RenderSystem.disableTexture();
// END IF
//        RenderSystem.enableBlend();
//        RenderSystem.defaultBlendFunc();
// IF forge-1.16.5
//        RenderSystem.shadeModel(7425);
//        buffer.end();
//        net.minecraft.client.renderer.WorldVertexBufferUploader.end(buffer);
//        RenderSystem.shadeModel(7424);
// ELSE IF >= forge-1.19
//        com.mojang.blaze3d.vertex.BufferUploader.drawWithShader(buffer.end());
// ELSE
//        buffer.end();
//        com.mojang.blaze3d.vertex.BufferUploader.end(buffer);
// END IF
//        RenderSystem.disableBlend();
// IF < forge-1.19.4
//        RenderSystem.enableTexture();
// END IF
// IF forge-1.16.5
//        matrices.translate(0.0D, 0.0D, 400.0D);
//        RenderSystem.blendColor(1.0F, 1.0F, 1.0F, 1.0F);
//        RenderSystem.bindTexture(Objects.requireNonNull(Minecraft.getInstance().getTextureManager()
//                .getTexture((#ResourceLocation#) preview.texture)).getId());
// ELSE
//        matrices.translate(0.0F, 0.0F, 400.0F);
//        RenderSystem.setShader(net.minecraft.client.renderer.GameRenderer::getPositionColorShader);
//        RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
//        RenderSystem.setShaderTexture(0, (#ResourceLocation#) preview.texture);
// END IF
//        #GuiComponent#.blit(matrices, preview.imageX(left), preview.imageY(top), 0, 0,
//                preview.width, preview.height, preview.width, preview.height);
//        matrices.popPose();
//        preview.drawn();
//    }
// END IF

    @Inject(at = @At("HEAD"), method = "handleComponentClicked", cancellable = true)
    private void chatimage$click(#Style# style, CallbackInfoReturnable<Boolean> cir) {
        // The book checks the same style before forwarding a click to super.
        if ((Object) this instanceof #BookViewScreen#) return;
        if (PreviewClicks.handle(style, (#Screen#) (Object) this)) cir.setReturnValue(true);
    }
}