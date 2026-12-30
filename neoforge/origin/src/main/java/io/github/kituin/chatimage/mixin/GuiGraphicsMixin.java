// ONLY < neoforge-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.preview.ImagePreview;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.tooltip.TooltipRenderUtil;
import #Component#;
import #MutableComponent#;
import #Style#;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

// IF >= neoforge-1.21.2
//
//import net.minecraft.client.renderer.RenderType;
// END IF
import static #kituin$ChatImageConfig#;


/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
@Mixin(GuiGraphics.class)
public abstract class GuiGraphicsMixin implements net.neoforged.neoforge.client.extensions.IGuiGraphicsExtension {


    @Shadow
    @Final
    private Minecraft minecraft;

// IF < neoforge-1.21.2
//     @Shadow
//     public abstract void drawManaged(Runnable p_286277_);
// END IF
// IF >= neoforge-1.21.6
//    @Shadow
//    public abstract void setTooltipForNextFrame(Font p_282192_, List<? extends FormattedCharSequence> p_282297_, int p_281680_, int p_283325_);
//    private void renderTooltip(Font p_282192_, List<? extends FormattedCharSequence> p_282297_, int p_281680_, int p_283325_){
//        this.setTooltipForNextFrame(p_282192_, p_282297_, p_281680_, p_283325_);
//    }
//
// ELSE
//     @Shadow
//     public abstract void renderTooltip(Font p_282192_, List<? extends FormattedCharSequence> p_282297_, int p_281680_, int p_283325_);
// END IF
    @Shadow
    public abstract void blit(
// IF >= neoforge-1.21.6
//            com.mojang.blaze3d.pipeline.RenderPipeline p_416301_,
// ELSE IF >= neoforge-1.21.2
//             java.util.function.Function<ResourceLocation, RenderType> p_363559_,
// END IF
            ResourceLocation p_283272_, int p_283605_, int p_281879_, float p_282809_, float p_282942_, int p_281922_, int p_282385_, int p_282596_, int p_281699_);

    @Shadow
    public abstract int guiWidth();

    @Shadow
    public abstract int guiHeight();

    @Shadow
    @Final
    private #MatrixStack# pose;

    @Inject(at = @At("HEAD"), method = "renderComponentHoverEffect", cancellable = true)
    private void chatimage$drawHover(Font font, @Nullable Style style, int x, int y, CallbackInfo ci) {
        if (style == null) return;
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
        if (code == null) return;
        ci.cancel();

        ImagePreview preview = ImagePreview.prepare(code, CONFIG, guiWidth(), guiHeight());
        if (preview.texture == null) {
            MutableComponent text = preview.message(Component::literal, Component::translatable, MutableComponent::append);
            renderTooltip(font, minecraft.font.split(text, ImagePreview.wrapWidth(guiWidth())), x, y);
            return;
        }

        int left = preview.boxLeft(x, guiWidth(), 6);
        int top = preview.boxTop(y, guiHeight(), 6);
// IF >= neoforge-1.21.6
//        pose.pushMatrix();
// ELSE
//        pose.pushPose();
// END IF
// IF >= neoforge-1.21.2
//        TooltipRenderUtil.renderTooltipBackground((GuiGraphics) (Object) this,
//                left, top, preview.boxWidth, preview.boxHeight,
// IF < neoforge-1.21.6
//                400,
// END IF
//                null);
// ELSE
//        drawManaged(() -> TooltipRenderUtil.renderTooltipBackground((GuiGraphics) (Object) this,
//                left, top, preview.boxWidth, preview.boxHeight, 400));
// END IF
// IF < neoforge-1.21.6
//        pose.translate(0.0F, 0.0F, 400.0F);
// END IF
        blit(
// IF >= neoforge-1.21.6
//                net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED,
// ELSE IF >= neoforge-1.21.2
//                RenderType::guiTextured,
// END IF
                (ResourceLocation) preview.texture, preview.imageX(left), preview.imageY(top), 0, 0,
                preview.width, preview.height, preview.width, preview.height);
// IF >= neoforge-1.21.6
//        pose.popMatrix();
// ELSE
//        pose.popPose();
// END IF
        preview.drawn();
    }
}
