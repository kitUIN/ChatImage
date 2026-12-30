package io.github.kituin.chatimage.widget;

import io.github.kituin.chatimage.settings.SliderSetting;
import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Tooltip;

import static io.github.kituin.chatimage.tool.SimpleUtil.*;

@Environment(EnvType.CLIENT)
public final class SettingSliderWidget extends AbstractSliderButton {
    private final SliderSetting setting;
    private final int guiWidth;
    private final int guiHeight;

    protected Tooltip tip;
    public SettingSliderWidget(SliderSetting setting, int guiWidth, int guiHeight) {
        super(100, 100, 150, 20, createLiteralComponent(""), 0.0);
        this.tip = Tooltip.create(createTranslatableComponent(setting.tooltip));
        this.setTooltip(tip);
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

    @Override
    public void onClick(net.minecraft.client.input.MouseButtonEvent click, boolean doubled) {
        super.onClick(click, doubled);
        this.setTooltip(null);
    }
    @Override
    public void onRelease(net.minecraft.client.input.MouseButtonEvent click) {
        super.onRelease(click);
        this.setTooltip(tip);
    }

    @Override
    protected void updateMessage() {
        net.minecraft.network.chat.MutableComponent label = composeGenericOptionText(createTranslatableComponent(setting.title),
                createLiteralComponent(setting.displayValue(CONFIG)));
        if (setting == SliderSetting.TIMEOUT) label.append(" ").append(createTranslatableComponent("seconds.chatimage.gui"));
        setMessage(label);
    }
}
