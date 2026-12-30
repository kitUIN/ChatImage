// ONLY < neoforge-26.1
// RENAME LimitPaddingScreen.java
package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import #Component#;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.api.distmarker.OnlyIn;


@OnlyIn(Dist.CLIENT)
public class LimitPaddingScreen extends ConfigRawScreen {


    public LimitPaddingScreen(Screen screen) {
        super(Component.translatable("padding.chatimage.gui"), screen);
    }

    protected void init() {
        super.init();

        addRenderableWidget(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 24 - 16, SliderSetting.LEFT, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.LEFT.tooltip))));
        addRenderableWidget(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 24 - 16, SliderSetting.RIGHT, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.RIGHT.tooltip))));
        addRenderableWidget(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 48 - 16, SliderSetting.TOP, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.TOP.tooltip))));
        addRenderableWidget(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 48 - 16, SliderSetting.BOTTOM, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.BOTTOM.tooltip))));
        addRenderableWidget(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 72 - 16, SliderSetting.WIDTH, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.WIDTH.tooltip))));
        addRenderableWidget(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 72 - 16, SliderSetting.HEIGHT, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.HEIGHT.tooltip))));
        addRenderableWidget( Button.builder(
                Component.translatable("gui.back"),
                (button) -> {
                    if (this.minecraft != null) {
                        this.minecraft.setScreen(this.parent);
                    }
                }).bounds(this.width / 2 - 77, this.height / 4 + 96 - 16, 150, 20).build());
    }
}
