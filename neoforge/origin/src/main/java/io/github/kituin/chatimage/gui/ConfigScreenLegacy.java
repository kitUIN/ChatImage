// ONLY < neoforge-26.1
// RENAME ConfigScreen.java
package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.message.MinecraftMessages;
import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

import io.github.kituin.ChatImageCode.ChatImageConfig;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import #Component#;
import #MutableComponent#;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.api.distmarker.OnlyIn;

import static #kituin$ChatImageConfig#;
import static net.minecraft.network.chat.CommonComponents.optionNameValue;

@OnlyIn(Dist.CLIENT)
public class ConfigScreen extends ConfigRawScreen {
    public ConfigScreen(Screen screen) {
        super(Component.translatable("config.chatimage.category"), screen);
    }


    protected void init() {
        super.init();
        this.addRenderableWidget(Button.builder(getNsfw(CONFIG.nsfw), (p_96270_) -> {
            CONFIG.nsfw = !CONFIG.nsfw;
            p_96270_.setMessage(getNsfw(CONFIG.nsfw));
            ChatImageConfig.saveConfig(CONFIG);
        }).bounds(this.width / 2 - 154, this.height / 4 + 24 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("nsfw.chatimage.tooltip"))).build());
        this.addRenderableWidget(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 24 - 16, SliderSetting.GIF, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.GIF.tooltip))));
        this.addRenderableWidget(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 48 - 16, SliderSetting.TIMEOUT, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.TIMEOUT.tooltip))));
        this.addRenderableWidget(Button.builder(Component.translatable("padding.chatimage.gui"),
                        (button) -> {
                            if (this.minecraft != null) {
                                this.minecraft.setScreen(new LimitPaddingScreen(this));
                            }
                        }).bounds(this.width / 2 + 4, this.height / 4 + 48 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("padding.chatimage.tooltip"))).build());
        this.addRenderableWidget(Button.builder(getCq(CONFIG.cqCode), (button) -> {
                    CONFIG.cqCode = !CONFIG.cqCode;
                    button.setMessage(getCq(CONFIG.cqCode));
                    ChatImageConfig.saveConfig(CONFIG);
                    MinecraftMessages.refresh();
                }).bounds(this.width / 2 - 154, this.height / 4 + 72 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("cq.chatimage.tooltip"))).build());
        this.addRenderableWidget(Button.builder(getUri(CONFIG.checkImageUri), (button) -> {
                    CONFIG.checkImageUri = !CONFIG.checkImageUri;
                    button.setMessage(getUri(CONFIG.checkImageUri));
                    ChatImageConfig.saveConfig(CONFIG);
                    MinecraftMessages.refresh();
                }).bounds(this.width / 2 + 4, this.height / 4 + 72 - 16, 150, 20)
                .build());
        this.addRenderableWidget(Button.builder(getDragImage(CONFIG.dragImage), (button) -> {
                    CONFIG.dragImage = !CONFIG.dragImage;
                    button.setMessage(getDragImage(CONFIG.dragImage));
                    ChatImageConfig.saveConfig(CONFIG);
                }).bounds(this.width / 2 + 4, this.height / 4 + 96 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("image.drag.chatimage.tooltip"))).build());
        this.addRenderableWidget(Button.builder(getDrag(CONFIG.dragUseCicode), (button) -> {
                    CONFIG.dragUseCicode = !CONFIG.dragUseCicode;
                    button.setMessage(getDrag(CONFIG.dragUseCicode));
                    ChatImageConfig.saveConfig(CONFIG);
                }).bounds(this.width / 2 - 154, this.height / 4 + 96 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("drag.chatimage.tooltip"))).build());
        this.addRenderableWidget(Button.builder(getExperimentalTextComponentCompatibility(CONFIG.experimentalTextComponentCompatibility), (button) -> {
                    CONFIG.experimentalTextComponentCompatibility = !CONFIG.experimentalTextComponentCompatibility;
                    button.setMessage(getExperimentalTextComponentCompatibility(CONFIG.experimentalTextComponentCompatibility));
                    ChatImageConfig.saveConfig(CONFIG);
                    MinecraftMessages.refresh();
                }).bounds(this.width / 2 - 154, this.height / 4 + 120 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("experimental.component.chatimage.tooltip"))).build());
        this.addRenderableWidget(Button.builder(getEnable("filename.chatimage.gui", CONFIG.autoUseFileName), button -> {
                    CONFIG.autoUseFileName = !CONFIG.autoUseFileName;
                    button.setMessage(getEnable("filename.chatimage.gui", CONFIG.autoUseFileName));
                    CONFIG.save();
                }).bounds(this.width / 2 + 4, this.height / 4 + 120 - 16, 150, 20)
                .tooltip(Tooltip.create(Component.translatable("filename.chatimage.tooltip"))).build());
        this.addRenderableWidget(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 144 - 16, SliderSetting.FILE_SIZE, this.width, this.height,
                createSliderTooltip(Component.translatable(SliderSetting.FILE_SIZE.tooltip))));
        this.addRenderableWidget(Button.builder(Component.translatable("gui.back"),
                        (button) -> {
                            if (this.minecraft != null) {
                                this.minecraft.setScreen(this.parent);
                            }
                        }).bounds(this.width / 2 + 4, this.height / 4 + 144 - 16, 150, 20)
                .build());
    }

    private MutableComponent getCq(boolean enable) {
        return getEnable( "cq.chatimage.gui", enable);
    }
    private MutableComponent getNsfw(boolean enable) {
        return getEnable( "nsfw.chatimage.gui", !enable);
    }
    private MutableComponent getDrag(boolean enable) {
        return getEnable("drag.chatimage.gui", enable);
    }
    private MutableComponent getDragImage(boolean enable) {
        return getEnable("image.drag.chatimage.gui", enable);
    }
    private MutableComponent getUri(boolean enable) {
        return getEnable("uri.chatimage.gui", enable);
    }
    private MutableComponent getExperimentalTextComponentCompatibility(boolean enable) {
        return getEnable("experimental.component.chatimage.gui", enable);
    }
    public static MutableComponent getEnable(String key,boolean enable)
    {
        return optionNameValue(Component.translatable(key),Component.translatable((enable ? "open" : "close") + ".chatimage.common"));
    }

}
