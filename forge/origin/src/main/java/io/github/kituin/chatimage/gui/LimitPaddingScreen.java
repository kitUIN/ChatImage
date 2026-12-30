package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;

import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.createButton;

@OnlyIn(Dist.CLIENT)
public class LimitPaddingScreen extends ConfigRawScreen {


    public LimitPaddingScreen(#Screen# screen) {
        super(createTranslatableComponent("padding.chatimage.gui"), screen);
    }

    protected void init() {
        super.init();

        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 24 - 16, SliderSetting.LEFT, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.LEFT.tooltip))));
        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 24 - 16, SliderSetting.RIGHT, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.RIGHT.tooltip))));
        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 48 - 16, SliderSetting.TOP, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.TOP.tooltip))));
        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 48 - 16, SliderSetting.BOTTOM, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.BOTTOM.tooltip))));
        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 72 - 16, SliderSetting.WIDTH, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.WIDTH.tooltip))));
        #kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 72 - 16, SliderSetting.HEIGHT, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.HEIGHT.tooltip))));
        #kituin$addRenderableWidget#(createButton(this.width / 2 - 77, this.height / 4 + 96 - 16, 150, 20,
                createTranslatableComponent("gui.back"),
                (button) -> {
                    if (this.minecraft != null) {
                        this.minecraft.setScreen(this.parent);
                    }
                }));
    }
}