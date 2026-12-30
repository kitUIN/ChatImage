// ONLY >= forge-1.20
package io.github.kituin.chatimage.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.preview.ImagePreview;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import io.github.kituin.chatimage.tool.SimpleUtil;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import #GuiGraphics#;
import net.minecraft.client.gui.screens.inventory.tooltip.TooltipRenderUtil;
import #FormattedCharSequence#;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

import static #kituin$ChatImageConfig#;


/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
@Mixin(GuiGraphics.class)
public abstract class GuiGraphicsMixin implements net.minecraftforge.client.extensions.IForgeGuiGraphics {


    @Shadow
    @Final
    private Minecraft minecraft;

    @Shadow
    private boolean managed;

    @Unique
    public void chatimage$drawManaged(Runnable p_286277_)
    {
        this.flush();
        this.managed = true;
        p_286277_.run();
        this.managed = false;
        this.flush();
    }
    @Shadow
    public abstract void flush();
    @Shadow
    public abstract void renderTooltip(Font p_282192_, List<? extends FormattedCharSequence> p_282297_, int p_281680_, int p_283325_);
    @Shadow
    public abstract void blit(#ResourceLocation# p_283272_, int p_283605_, int p_281879_, float p_282809_, float p_282942_, int p_281922_, int p_282385_, int p_282596_, int p_281699_);
    @Shadow
    public abstract int guiWidth() ;
    @Shadow
    public abstract int guiHeight();
    @Shadow
    @Final
    private PoseStack pose;

    @Inject(at = @At("HEAD"), method = "renderComponentHoverEffect", cancellable = true)
    private void chatimage$drawHover(Font font, @Nullable #Style# style, int x, int y, CallbackInfo ci) {
        if (style == null) return;
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
        if (code == null) return;
        ci.cancel();

        ImagePreview preview = ImagePreview.prepare(code, CONFIG, guiWidth(), guiHeight());
        if (preview.texture == null) {
            #MutableComponent# text = preview.message(SimpleUtil::createLiteralComponent,
                    SimpleUtil::createTranslatableComponent, #MutableComponent#::append);
            renderTooltip(font, minecraft.font.split(text, ImagePreview.wrapWidth(guiWidth())), x, y);
            return;
        }

        int left = preview.boxLeft(x, guiWidth(), 6);
        int top = preview.boxTop(y, guiHeight(), 6);
        pose.pushPose();
        chatimage$drawManaged(() -> TooltipRenderUtil.renderTooltipBackground((GuiGraphics) (Object) this,
                left, top, preview.boxWidth, preview.boxHeight, 400));
        pose.translate(0.0F, 0.0F, 400.0F);
        blit((#ResourceLocation#) preview.texture, preview.imageX(left), preview.imageY(top), 0, 0,
                preview.width, preview.height, preview.width, preview.height);
        pose.popPose();
        preview.drawn();
    }
}