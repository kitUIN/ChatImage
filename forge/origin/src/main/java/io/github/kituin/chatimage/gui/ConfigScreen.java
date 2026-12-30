package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.message.MinecraftMessages;
import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

import io.github.kituin.ChatImageCode.ChatImageConfig;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;

import static #kituin$ChatImageConfig#;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.composeGenericOptionComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.createButton;
@OnlyIn(Dist.CLIENT)
public class ConfigScreen extends ConfigRawScreen {
    public ConfigScreen(#Screen# screen) {
        super(createTranslatableComponent("config.chatimage.category"), screen);
    }
    
    protected void init() {
        super.init();
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 - 154, this.height / 4 + 24 - 16, 150, 20, getNsfw(CONFIG.nsfw), (p_96270_) -> {
            CONFIG.nsfw = !CONFIG.nsfw;
            p_96270_.setMessage(getNsfw(CONFIG.nsfw));
            ChatImageConfig.saveConfig(CONFIG);
        }, #kituin$createButtonTooltip#(createTranslatableComponent("nsfw.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 24 - 16, SliderSetting.GIF, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.GIF.tooltip))));
        this.#kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 48 - 16, SliderSetting.TIMEOUT, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.TIMEOUT.tooltip))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 + 4, this.height / 4 + 48 - 16, 150, 20,
                createTranslatableComponent("padding.chatimage.gui"),
                (button) -> {
                    if (this.minecraft != null) {
                        this.minecraft.setScreen(new LimitPaddingScreen(this));
                    }
                },
                #kituin$createButtonTooltip#(createTranslatableComponent("padding.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 - 154, this.height / 4 + 72 - 16, 150, 20, getCq(CONFIG.cqCode), (button) -> {
            CONFIG.cqCode = !CONFIG.cqCode;
            button.setMessage(getCq(CONFIG.cqCode));
            ChatImageConfig.saveConfig(CONFIG);
            MinecraftMessages.refresh();
        }, #kituin$createButtonTooltip#(createTranslatableComponent("cq.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 + 4, this.height / 4 + 72 - 16, 150, 20,
                getUri(CONFIG.checkImageUri), (button) -> {
                    CONFIG.checkImageUri = !CONFIG.checkImageUri;
                    button.setMessage(getUri(CONFIG.checkImageUri));
                    ChatImageConfig.saveConfig(CONFIG);
                    MinecraftMessages.refresh();
                }));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 - 154, this.height / 4 + 96 - 16, 150, 20,
                getDrag(CONFIG.dragUseCicode), (button) -> {
            CONFIG.dragUseCicode = !CONFIG.dragUseCicode;
            button.setMessage(getDrag(CONFIG.dragUseCicode));
            ChatImageConfig.saveConfig(CONFIG);
        },#kituin$createButtonTooltip#(createTranslatableComponent("drag.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 + 4, this.height / 4 + 96 - 16, 150, 20,
                getDragImage(CONFIG.dragImage), (button) -> {
                    CONFIG.dragImage = !CONFIG.dragImage;
                    button.setMessage(getDragImage(CONFIG.dragImage));
                    ChatImageConfig.saveConfig(CONFIG);
                },#kituin$createButtonTooltip#(createTranslatableComponent("image.drag.chatimage.tooltip"))));

        this.#kituin$addRenderableWidget#(createButton(this.width / 2 - 154, this.height / 4 + 120 - 16, 150, 20,
                getExperimentalTextComponentCompatibility(CONFIG.experimentalTextComponentCompatibility), (button) -> {
                    CONFIG.experimentalTextComponentCompatibility = !CONFIG.experimentalTextComponentCompatibility;
                    button.setMessage(getExperimentalTextComponentCompatibility(CONFIG.experimentalTextComponentCompatibility));
                    ChatImageConfig.saveConfig(CONFIG);
                    MinecraftMessages.refresh();
                },#kituin$createButtonTooltip#(createTranslatableComponent("experimental.component.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 + 4, this.height / 4 + 120 - 16, 150, 20,
                getEnable("filename.chatimage.gui", CONFIG.autoUseFileName), button -> {
                    CONFIG.autoUseFileName = !CONFIG.autoUseFileName;
                    button.setMessage(getEnable("filename.chatimage.gui", CONFIG.autoUseFileName));
                    CONFIG.save();
                }, #kituin$createButtonTooltip#(createTranslatableComponent("filename.chatimage.tooltip"))));
        this.#kituin$addRenderableWidget#(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 144 - 16, SliderSetting.FILE_SIZE, this.width, this.height,
                createSliderTooltip(createTranslatableComponent(SliderSetting.FILE_SIZE.tooltip))));
        this.#kituin$addRenderableWidget#(createButton(this.width / 2 + 4, this.height / 4 + 144 - 16, 150, 20,
                createTranslatableComponent("gui.back"),
                (button) -> {
                    if (this.minecraft != null) {
                        this.minecraft.setScreen(this.parent);
                    }
                }));
    }

    private #MutableComponent# getCq(boolean enable) {
        return getEnable("cq.chatimage.gui", enable);
    }
    private #MutableComponent# getNsfw(boolean enable) {
        return getEnable("nsfw.chatimage.gui", !enable);
    }
    private #MutableComponent# getDrag(boolean enable) {
        return getEnable("drag.chatimage.gui", enable);
    }
    private #MutableComponent# getDragImage(boolean enable) {
        return getEnable("image.drag.chatimage.gui", enable);
    }
    private #MutableComponent# getUri(boolean enable) {
        return getEnable("uri.chatimage.gui", enable);
    }
    private #MutableComponent# getExperimentalTextComponentCompatibility(boolean enable) {
        return getEnable("experimental.component.chatimage.gui", enable);
    }
    public static #MutableComponent# getEnable(String key, boolean enable)
    {
        return composeGenericOptionComponent(createTranslatableComponent(key), createTranslatableComponent((enable ? "open" : "close") + ".chatimage.common"));
    }

}