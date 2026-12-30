// ONLY < fabric-26.1
// RENAME SettingSliderWidget.java
package io.github.kituin.chatimage.widget;

import io.github.kituin.chatimage.settings.SliderSetting;
import static #kituin$ChatImageConfig#;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gui.widget.SliderWidget;

// IF < fabric-1.19.3
//import net.minecraft.client.MinecraftClient;
//import #MatrixStack#;
//import #Component#;
//import java.util.function.Consumer;
// ELSE
//import net.minecraft.client.gui.tooltip.Tooltip;
// END IF
import static io.github.kituin.chatimage.tool.SimpleUtil.*;

@Environment(EnvType.CLIENT)
public final class SettingSliderWidget extends SliderWidget {
    private final SliderSetting setting;
    private final int guiWidth;
    private final int guiHeight;

// IF < fabric-1.19.3
//    public static final TooltipSupplier EMPTY = (button, matrices, mouseX, mouseY) -> {
//    };
//    protected final TooltipSupplier tooltipSupplier;
//    protected boolean isClick = false;
//    public void renderTooltip(MatrixStack matrices, int mouseX, int mouseY) {
//        this.tooltipSupplier.onTooltip(this, matrices, mouseX, mouseY);
//    }
// ELSE
//    protected Tooltip tip;
// END IF

// IF < fabric-1.19.3
//    public SettingSliderWidget(int x, int y, SliderSetting setting, int guiWidth, int guiHeight, TooltipSupplier supplier) {
//        super(x, y, 150, 20, createLiteralComponent(""), 0.0);
//        this.tooltipSupplier = supplier;
// ELSE
//    public SettingSliderWidget(SliderSetting setting, int guiWidth, int guiHeight) {
//        super(100, 100, 150, 20, createLiteralComponent(""), 0.0);
//        this.tip = Tooltip.of(createTranslatableComponent(setting.tooltip));
//        this.setTooltip(tip);
// END IF
        this.setting = setting;
        this.guiWidth = guiWidth;
        this.guiHeight = guiHeight;
        this.value = setting.initialValue(CONFIG, guiWidth, guiHeight);
        updateMessage();
    }

    @Override
    public void applyValue() {
        setting.apply(CONFIG, this.value, guiWidth, guiHeight);
    }

// IF < fabric-1.19.3
//    @Override
//    protected void renderBackground(MatrixStack matrices, MinecraftClient client, int mouseX, int mouseY) {
//        super.renderBackground(matrices, client, mouseX, mouseY);
//        if (this.isHovered() && !this.isClick) {
//            this.renderTooltip(matrices, mouseX, mouseY);
//        }
//    }
//    @Environment(EnvType.CLIENT)
//    public interface TooltipSupplier {
//        void onTooltip(SettingSliderWidget button, MatrixStack matrices, int mouseX, int mouseY);
//
//        default void supply(Consumer<Text> consumer) {
//        }
//    }
// END IF

// IF >= fabric-1.21.9
//    @Override
//    public void onClick(net.minecraft.client.gui.Click click, boolean doubled) {
//        super.onClick(click, doubled);
//        this.setTooltip(null);
//    }
//    @Override
//    public void onRelease(net.minecraft.client.gui.Click click) {
//        super.onRelease(click);
//        this.setTooltip(tip);
//    }
// ELSE
//     @Override
//     public void onClick(double mouseX, double mouseY) {
//         super.onClick(mouseX, mouseY);
// IF < fabric-1.19.3
//        this.isClick = false;
// ELSE
//        this.setTooltip(null);
// END IF
//     }
//
//     @Override
//     public void onRelease(double mouseX, double mouseY) {
//         super.onRelease(mouseX, mouseY);
// IF < fabric-1.19.3
//        this.isClick = true;
// ELSE
//         this.setTooltip(tip);
// END IF
//     }
// END IF

    @Override
    protected void updateMessage() {
        #MutableComponent# label = composeGenericOptionText(createTranslatableComponent(setting.title),
                createLiteralComponent(setting.displayValue(CONFIG)));
        if (setting == SliderSetting.TIMEOUT) label.append(" ").append(createTranslatableComponent("seconds.chatimage.gui"));
        setMessage(label);
    }
}
