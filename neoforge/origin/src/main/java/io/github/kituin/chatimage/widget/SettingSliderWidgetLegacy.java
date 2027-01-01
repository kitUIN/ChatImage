// ONLY < neoforge-26.1
// RENAME SettingSliderWidget.java
package io.github.kituin.chatimage.widget;

import io.github.kituin.chatimage.settings.SliderSetting;
import static #kituin$ChatImageConfig#;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.network.chat.CommonComponents;
import #Component#;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.api.distmarker.OnlyIn;

import java.util.function.Consumer;

@OnlyIn(Dist.CLIENT)
public final class SettingSliderWidget extends AbstractSliderButton {
    protected final OnTooltip onTooltip;
    private final SliderSetting setting;
    private final int guiWidth;
    private final int guiHeight;
    protected boolean canTooltip = true;

    public SettingSliderWidget(int x, int y, SliderSetting setting, int guiWidth, int guiHeight, OnTooltip tooltip) {
        super(x, y, 150, 20, CommonComponents.EMPTY, 0.0);
        this.setting = setting;
        this.guiWidth = guiWidth;
        this.guiHeight = guiHeight;
        this.value = setting.initialValue(CONFIG, guiWidth, guiHeight);
        this.onTooltip = tooltip;
        updateMessage();
    }

    @Override
    public void applyValue() {
        setting.apply(CONFIG, this.value, guiWidth, guiHeight);
    }

    public void renderToolTip(GuiGraphics p_283427_, int p_281447_, int p_282852_) {
        if(this.canTooltip){
            this.onTooltip.onTooltip(this, p_283427_, p_281447_, p_282852_);
        }
    }
    public void renderWidget(GuiGraphics p_283427_, int p_281447_, int p_282852_, float p_282409_) {
        super.renderWidget(p_283427_, p_281447_, p_282852_, p_282409_);
        if (this.isHoveredOrFocused()) {
            this.renderToolTip(p_283427_, p_281447_, p_282852_);
        }
    }

    @Override
// IF >= neoforge-1.21.9
//    public void onClick(net.minecraft.client.input.MouseButtonEvent event, boolean doubleClick) {
//        super.onClick(event, doubleClick);
// ELSE
//    public void onClick(double x, double y) {
//        super.onClick(x, y);
// END IF
        this.canTooltip = false;
    }

    @Override
// IF >= neoforge-1.21.9
//    public void onRelease(net.minecraft.client.input.MouseButtonEvent event) {
//        super.onRelease(event);
// ELSE
//    public void onRelease(double x, double y) {
//        super.onRelease(x, y);
// END IF
        this.canTooltip = true;
    }
    @OnlyIn(Dist.CLIENT)
    public interface OnTooltip {
        void onTooltip(SettingSliderWidget p_93753_, GuiGraphics p_283427_, int p_281447_, int p_282852_);

        default void narrateTooltip(Consumer<Component> p_168842_) {
        }
    }

    @Override
    protected void updateMessage() {
        #MutableComponent# label = CommonComponents.optionNameValue(Component.translatable(setting.title),
                Component.literal(setting.displayValue(CONFIG)));
        if (setting == SliderSetting.TIMEOUT) label.append(" ").append(Component.translatable("seconds.chatimage.gui"));
        setMessage(label);
    }
}
